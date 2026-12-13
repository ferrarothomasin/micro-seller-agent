"""规则引擎：纯逻辑、可测，不依赖任何渠道。

输入买家消息，输出回复文本 + 动作（reply / escalate / delivered）。
议价状态机：守底线、单次让步到地板价、最多 2 轮，超限转人工并生成卖家摘要。
"""
import re
from dataclasses import dataclass, field

from catalog import BY_ID, MAX_NEGOTIATION_ROUNDS, PRODUCTS, find_product

_CURRENCY_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:块钱|块|元|rmb|RMB)")
_BARE_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
# A bare number followed by one of these is a quantity ("2个", "3份"),
# not a price offer.
_QUANTITY_UNITS = "个份件页张套次天本只双对分秒年月日"
_BARGAIN_HINTS = ("卖不卖", "便宜", "优惠", "少点", "能少", "打折", "降价")
_DOWNLOAD_HINTS = ("下载", "怎么拿", "怎么发", "发货", "交付", "链接")
_PAY_HINTS = ("已付款", "付款了", "付了", "拍了", "下单了")


@dataclass
class Conversation:
    buyer_id: str
    product_id: str = None
    rounds: int = 0
    agreed_price: float = None
    escalated: bool = False
    paid: bool = False
    log: list = field(default_factory=list)


@dataclass
class Reply:
    text: str
    action: str = "reply"
    seller_summary: str = None


class Store:
    """会话与事件存储（内存版；生产可换 DB）。"""

    def __init__(self):
        self.conversations = {}
        self.events = []

    def get(self, buyer_id: str) -> Conversation:
        if buyer_id not in self.conversations:
            self.conversations[buyer_id] = Conversation(buyer_id)
        return self.conversations[buyer_id]


def _fmt(price: float) -> str:
    return f"{price:.2f}".rstrip("0").rstrip(".")


def _catalog_text() -> str:
    lines = ["你好！在售商品："]
    for p in PRODUCTS:
        lines.append(f"· {p.title} {_fmt(p.price)} 元")
    lines.append("想了解哪个，直接发名字就行。")
    return "\n".join(lines)


def _escalate(conv: Conversation, product, reason: str) -> Reply:
    conv.escalated = True
    history = "；".join(f"{w}:{t}" for w, t in conv.log[-4:])
    summary = (f"【转人工】买家 {conv.buyer_id} 咨询「{product.title}」"
               f"（标价 {_fmt(product.price)} 元，底线 {_fmt(product.floor)} 元），"
               f"原因：{reason}。最近对话：{history}")
    return Reply("这个价格我做不了主，已经帮你转给卖家本人，他看到会回复你。",
                 action="escalate", seller_summary=summary)


def _extract_offer(text: str):
    """Extract a price offer from a buyer message, or return None.

    A number counts as an offer when it carries a currency unit
    ("8块", "15元"), uses the "X块Y" shorthand ("7块5" -> 7.5), or is
    a bare number that is not a quantity ("照片预设包 15 可以吗").
    Bare numbers followed by a quantity unit ("2个图标包多少钱")
    are quantities, not offers.
    """
    m = re.search(r"(\d+)\s*块\s*(\d)(?!\d)", text)  # "7块5" -> 7.5
    if m:
        return float(f"{m.group(1)}.{m.group(2)}")
    m = _CURRENCY_RE.search(text)
    if m:
        return float(m.group(1))
    for m in _BARE_NUMBER_RE.finditer(text):
        rest = text[m.end():].lstrip()
        if rest and rest[0] in _QUANTITY_UNITS:
            continue  # quantity, e.g. "2个" / "3份" — keep scanning
        return float(m.group(0))
    return None


def handle_message(store: Store, buyer_id: str, text: str) -> Reply:
    conv = store.get(buyer_id)
    conv.log.append(("买家", text))
    store.events.append((buyer_id, "inquiry", text))

    product = find_product(text)
    if product:
        conv.product_id = product.id
    elif conv.product_id:
        product = BY_ID[conv.product_id]

    # Simulated payment confirmation for the demo. In production this
    # should be triggered by a verified payment callback, not buyer text.
    if any(h in text for h in _PAY_HINTS):
        if not product:
            return Reply("收到！请告诉我是哪个商品，我马上发交付说明。")
        conv.paid = True
        price = conv.agreed_price or product.price
        store.events.append((buyer_id, "paid", product.id))
        return Reply(
            f"收到付款 {_fmt(price)} 元，谢谢！「{product.title}」交付说明："
            f"{product.delivery}有问题随时找我。",
            action="delivered")

    if not product:
        return Reply(_catalog_text())

    offer = _extract_offer(text)
    wants_bargain = offer is not None or any(h in text for h in _BARGAIN_HINTS)

    if wants_bargain and not conv.escalated:
        if offer is not None and offer >= product.floor:
            conv.agreed_price = min(offer, product.price)
            store.events.append((buyer_id, "agreed", product.id))
            return Reply(f"可以，{_fmt(conv.agreed_price)} 元成交！"
                         f"付款后我马上发「{product.title}」的交付说明。")
        conv.rounds += 1
        if conv.rounds > MAX_NEGOTIATION_ROUNDS or (
                conv.rounds == MAX_NEGOTIATION_ROUNDS and offer is not None
                and offer < product.floor):
            store.events.append((buyer_id, "escalated", product.id))
            reason = (f"买家出价 {_fmt(offer)} 元低于底线且已议价 {conv.rounds} 轮"
                      if offer is not None else f"已议价 {conv.rounds} 轮未成交")
            return _escalate(conv, product, reason)
        if product.floor < product.price:
            return Reply(f"最低 {_fmt(product.floor)} 元，这是底线价了，"
                         f"付款后立即交付，可以吗？")
        return Reply(f"这款是 {_fmt(product.price)} 元，不议价哦，"
                     f"付款后{product.delivery}")

    if any(h in text for h in _DOWNLOAD_HINTS):
        return Reply(f"「{product.title}」{_fmt(product.price)} 元，"
                     f"{product.delivery}无需邮寄。")

    return Reply(f"「{product.title}」{_fmt(product.price)} 元，"
                 f"{product.delivery}想下单直接付款就行，有问题随时问。")


def daily_report(store: Store) -> str:
    """卖家日报：咨询数、成交意向、转人工清单。"""
    inquiries = [e for e in store.events if e[1] == "inquiry"]
    buyers = {e[0] for e in inquiries}
    agreed = [e for e in store.events if e[1] == "agreed"]
    paid = [e for e in store.events if e[1] == "paid"]
    escalated = [c for c in store.conversations.values() if c.escalated]
    lines = ["【卖家日报】",
             f"今日咨询 {len(inquiries)} 条，来自 {len(buyers)} 位买家；"
             f"达成意向 {len(agreed)} 单，已付款交付 {len(paid)} 单。"]
    if escalated:
        lines.append("待你处理（转人工）：")
        for c in escalated:
            p = BY_ID.get(c.product_id)
            lines.append(f"· {c.buyer_id}「{p.title if p else '未知商品'}」"
                         f"议价 {c.rounds} 轮未成交")
    else:
        lines.append("无转人工待处理。")
    return "\n".join(lines)
