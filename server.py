"""Webhook 服务骨架（标准库 http.server，零依赖）。

Webhook payload fields follow the Linq documentation
(https://docs.linqapp.com/channel/imessage/guides/webhooks):
- 信封：{api_version, webhook_version, event_type, event_id, created_at,
  trace_id, partner_id, data}
- message.received 的 data：{chat: {id, is_group, owner_handle{handle}},
  id, direction: "inbound", sender_handle: {handle}, parts: [{type, value}],
  service}
- 签名：Standard Webhooks，头 webhook-id / webhook-timestamp /
  webhook-signature（v1,{base64}），secret 为 whsec_ 前缀；
  签名内容 "{webhook-id}.{webhook-timestamp}.{原始body}"，HMAC-SHA256。
  环境变量 LINQ_WEBHOOK_SECRET 设置后强制验签，未设置则跳过（仅本地调试）。
- 去重：按 event_id（文档要求幂等，投递为 at-least-once）。

运行：python3 server.py  （端口 PORT，默认 8787；POST /webhook）
卖家手机号 SELLER_PHONE（E.164）设置后，转人工摘要与日报会经 Linq 发给卖家；
未设置则打印。无 LINQ_API_KEY 时全程模拟模式，不发真实消息。
"""
import base64
import hashlib
import hmac
import json
import os
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from engine import Store, daily_report, handle_message
from linq_client import LinqClient

STORE = Store()
CLIENT = LinqClient()
SEEN_EVENTS = set()


def verify_signature(secret: str, body: bytes, headers) -> bool:
    msg_id = headers.get("webhook-id", "")
    ts = headers.get("webhook-timestamp", "")
    sig = headers.get("webhook-signature", "")
    if not (msg_id and ts and sig):
        return False
    try:
        ts_int = int(ts)
    except (TypeError, ValueError):
        return False
    if abs(time.time() - ts_int) > 300:      # 文档：拒绝 5 分钟前的重放
        return False
    key = base64.b64decode(secret.removeprefix("whsec_"))
    signed = f"{msg_id}.{ts}.".encode() + body
    expected = base64.b64encode(
        hmac.new(key, signed, hashlib.sha256).digest()).decode()
    return any(s.startswith("v1,") and hmac.compare_digest(expected, s[3:])
               for s in sig.split(" "))


def extract_inbound(payload: dict):
    """从 webhook 信封提取 (buyer_handle, text, chat_id)；非入站文本返回 None。"""
    if payload.get("event_type") != "message.received":
        return None
    data = payload.get("data") or {}
    # Older payload versions nest the message under data.message;
    # fall back to that shape when parts is not at the top level.
    if "parts" not in data and isinstance(data.get("message"), dict):
        data = data["message"]
    text = "".join(p.get("value", "") for p in data.get("parts", [])
                   if p.get("type") == "text")
    buyer = (data.get("sender_handle") or {}).get("handle")
    chat_id = (data.get("chat") or {}).get("id")
    if not buyer or not text:
        return None
    return buyer, text, chat_id


def process_payload(payload: dict) -> dict:
    """处理一个 webhook 事件，返回处理结果（便于测试，不依赖 HTTP）。"""
    event_id = payload.get("event_id")
    if event_id in SEEN_EVENTS:
        return {"status": "duplicate"}
    SEEN_EVENTS.add(event_id)
    inbound = extract_inbound(payload)
    if not inbound:
        return {"status": "ignored", "event_type": payload.get("event_type")}
    buyer, text, chat_id = inbound
    reply = handle_message(STORE, buyer, text)
    CLIENT.send_text(buyer, reply.text, chat_id=chat_id)
    if reply.seller_summary:
        seller = os.environ.get("SELLER_PHONE")
        if seller:
            CLIENT.send_text(seller, reply.seller_summary)
        else:
            print(f"[转人工摘要] {reply.seller_summary}")
    return {"status": "replied", "action": reply.action}


def report_authorized(client_ip: str, provided_token: str = None) -> bool:
    """日报含买家号码，公网部署时不能裸奔。

    设置 REPORT_TOKEN 后，远程访问须带对的 token（X-Report-Token 头）；
    未设置时只允许本机访问，远程一律拒绝。
    """
    expected = os.environ.get("REPORT_TOKEN")
    if expected:
        return bool(provided_token) and hmac.compare_digest(
            expected, provided_token)
    return client_ip in ("127.0.0.1", "::1")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        secret = os.environ.get("LINQ_WEBHOOK_SECRET")
        if secret and not verify_signature(secret, body, self.headers):
            self.send_response(401)
            self.end_headers()
            return
        try:
            result = process_payload(json.loads(body.decode()))
        except Exception as exc:  # 快速 2xx 优先，异常只记录不重试风暴
            print(f"[webhook error] {exc}")
            result = {"status": "error"}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())

    def do_GET(self):
        if self.path == "/healthz":   # 部署平台探活/预热用，不含任何数据
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"ok")
        elif self.path == "/report":
            if not report_authorized(self.client_address[0],
                                     self.headers.get("X-Report-Token")):
                self.send_response(403)
                self.end_headers()
                return
            body = daily_report(STORE).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8787"))
    mode = "模拟模式（无 LINQ_API_KEY）" if CLIENT.mock else "Linq API 模式"
    print(f"webhook 服务启动 :{port}，{mode}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
