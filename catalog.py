"""Example product catalog — replace these entries with your own products.

The prices below are illustrative examples only. Each product has a list
price and a floor price: the agent never agrees to sell below the floor.
Set ``floor == price`` for products that are not open to negotiation.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    id: str
    title: str
    keywords: tuple
    price: float          # list price (CNY)
    floor: float          # lowest acceptable price (CNY)
    kind: str             # e.g. digital_download | service
    delivery: str         # delivery instructions sent after payment


PRODUCTS = [
    Product("weekly-planner", "可打印周计划模板",
            ("计划模板", "planner"), 12.0, 9.0, "digital_download",
            "付款后立即发下载链接，PDF 可直接打印或导入平板笔记应用。"),
    Product("photo-presets", "照片预设包",
            ("预设", "滤镜"), 18.0, 15.0, "digital_download",
            "付款后立即发下载链接，内含导入说明。"),
    Product("icon-pack", "图标素材包",
            ("图标", "icon"), 9.0, 9.0, "digital_download",
            "付款后立即发下载链接，含 PNG 与 SVG 两种格式。"),
    Product("resume-template", "简历模板",
            ("简历", "resume"), 15.0, 12.0, "digital_download",
            "付款后立即发下载链接，Word 与 PDF 版式各一份。"),
    Product("visual-consulting", "店铺视觉咨询（30 分钟）",
            ("咨询", "视觉"), 80.0, 80.0, "service",
            "付款后发预约表，选好时间即可开始。"),
    Product("custom-illustration", "定制插画·基础版",
            ("插画", "定制"), 120.0, 120.0, "service",
            "付款后发需求表，填好主题和尺寸即可开工。"),
]

BY_ID = {p.id: p for p in PRODUCTS}

# Negotiation rule: at most this many bargaining rounds, then escalate
# to the seller with a summary instead of continuing to haggle.
MAX_NEGOTIATION_ROUNDS = 2


def find_product(text: str):
    """Match a product by keyword; longest keyword match wins.

    Returns None when nothing matches.
    """
    t = text.lower()
    best, best_score = None, 0
    for p in PRODUCTS:
        score = sum(len(kw) for kw in p.keywords if kw.lower() in t)
        if score > best_score:
            best, best_score = p, score
    return best
