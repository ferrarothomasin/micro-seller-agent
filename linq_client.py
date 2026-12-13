"""Linq Partner API 客户端（iMessage/RCS/SMS）。

API fields follow the Linq documentation
(https://docs.linqapp.com/channel/imessage/):
- Base: https://api.linqapp.com/api/partner/v3，Authorization: Bearer <key>
- 发新会话：POST /v3/messages {"to": ["+1..."], "message": {"parts":
  [{"type": "text", "value": "..."}], "idempotency_key": "..."}}
  （Linq 自动选发送号码；响应含 from / chat_id / created_new_chat）
- 回已有会话：POST /v3/chats/{chatId}/messages {"message": {"parts": [...]}}
- 号码须 E.164 格式。

环境变量：LINQ_API_KEY（无则本地模拟模式，只打印不发送）、
LINQ_FROM_NUMBER（可选，指定发送号码时改走 POST /v3/chats）。
绝不硬编码真实密钥。
"""
import json
import os
import urllib.request
import uuid

BASE = "https://api.linqapp.com/api/partner/v3"


class LinqClient:
    def __init__(self, api_key=None, from_number=None):
        self.api_key = api_key if api_key is not None else os.environ.get("LINQ_API_KEY")
        self.from_number = from_number or os.environ.get("LINQ_FROM_NUMBER")

    @property
    def mock(self) -> bool:
        return not self.api_key

    def _post(self, path: str, payload: dict) -> dict:
        req = urllib.request.Request(
            BASE + path,
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {self.api_key}",
                     "Content-Type": "application/json"},
            method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())

    def send_text(self, to: str, text: str, chat_id: str = None) -> dict:
        """给买家发文本。无 key 时模拟模式打印并返回 {'mock': True}。"""
        message = {"parts": [{"type": "text", "value": text}],
                   "idempotency_key": str(uuid.uuid4())}
        if self.mock:
            print(f"[模拟发送→{to}] {text}")
            return {"mock": True, "to": to, "text": text}
        if chat_id:
            return self._post(f"/chats/{chat_id}/messages", {"message": message})
        if self.from_number:
            return self._post("/chats", {"from": self.from_number,
                                         "to": [to], "message": message})
        return self._post("/messages", {"to": [to], "message": message})
