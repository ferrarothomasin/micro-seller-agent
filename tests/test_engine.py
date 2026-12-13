import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from catalog import PRODUCTS, find_product
from engine import Store, daily_report, handle_message
from server import extract_inbound, process_payload, report_authorized


class TestCatalog(unittest.TestCase):
    def test_example_products(self):
        self.assertEqual(len(PRODUCTS), 6)
        for p in PRODUCTS:
            self.assertLessEqual(p.floor, p.price)
        by_id = {p.id: p for p in PRODUCTS}
        self.assertEqual((by_id["weekly-planner"].price,
                          by_id["weekly-planner"].floor), (12.0, 9.0))
        self.assertEqual((by_id["photo-presets"].price,
                          by_id["photo-presets"].floor), (18.0, 15.0))

    def test_find_product(self):
        self.assertEqual(find_product("计划模板怎么下载").id, "weekly-planner")
        self.assertIsNone(find_product("你好"))


class TestEngine(unittest.TestCase):
    def setUp(self):
        self.store = Store()

    def test_faq_download(self):
        r = handle_message(self.store, "b1", "这个计划模板怎么下载？")
        self.assertIn("12", r.text)
        self.assertEqual(r.action, "reply")

    def test_bargain_holds_floor_then_escalates(self):
        handle_message(self.store, "b1", "计划模板怎么下载？")
        r = handle_message(self.store, "b1", "8块卖不卖")
        self.assertIn("9", r.text)
        self.assertEqual(r.action, "reply")
        r = handle_message(self.store, "b1", "7块5吧")
        self.assertEqual(r.action, "escalate")
        self.assertIn("转人工", r.seller_summary)
        self.assertIn("9", r.seller_summary)

    def test_offer_at_floor_accepted(self):
        r = handle_message(self.store, "b2", "照片预设包 15 可以吗")
        self.assertIn("成交", r.text)

    def test_quantity_question_is_not_an_offer(self):
        # "2个" is a quantity, not a 2-yuan offer; asking the price
        # must not start a negotiation round.
        r = handle_message(self.store, "b1", "2个图标包多少钱")
        self.assertEqual(r.action, "reply")
        self.assertIn("9", r.text)
        self.assertNotIn("不议价", r.text)
        self.assertNotIn("成交", r.text)
        self.assertEqual(self.store.get("b1").rounds, 0)

    def test_price_question_does_not_start_negotiation(self):
        r = handle_message(self.store, "b1", "计划模板多少钱")
        self.assertEqual(r.action, "reply")
        self.assertIn("12", r.text)
        self.assertNotIn("最低", r.text)
        self.assertEqual(self.store.get("b1").rounds, 0)

    def test_bare_number_offer_after_quantity_still_accepted(self):
        # Quantity is skipped, the later bare number is the offer.
        r = handle_message(self.store, "b2", "买2份照片预设包，15可以吗")
        self.assertIn("成交", r.text)
        self.assertIn("15", r.text)

    def test_never_below_floor(self):
        for offer in ("1块", "5块", "8块", "8.99块"):
            store = Store()
            r = handle_message(store, "b", f"计划模板 {offer}卖不卖")
            self.assertNotIn("成交", r.text)

    def test_payment_delivery(self):
        handle_message(self.store, "b3", "简历模板")
        r = handle_message(self.store, "b3", "已付款")
        self.assertEqual(r.action, "delivered")
        self.assertIn("交付说明", r.text)

    def test_daily_report(self):
        handle_message(self.store, "b1", "计划模板怎么下载？")
        handle_message(self.store, "b1", "8块卖不卖")
        handle_message(self.store, "b1", "7块5吧")
        report = daily_report(self.store)
        self.assertIn("咨询 3 条", report)
        self.assertIn("转人工", report)


SAMPLE_WEBHOOK = {
    "api_version": "v3", "webhook_version": "2026-02-03",
    "event_type": "message.received", "event_id": "evt-test-1",
    "created_at": "2026-01-01T00:00:00Z", "partner_id": "p1",
    "data": {
        "chat": {"id": "chat-1", "is_group": False,
                 "owner_handle": {"handle": "+12025550100", "is_me": True}},
        "id": "msg-1", "direction": "inbound",
        "sender_handle": {"handle": "+15550001111", "is_me": False},
        "parts": [{"type": "text", "value": "计划模板怎么下载？"}],
        "service": "iMessage",
    },
}


class TestWebhook(unittest.TestCase):
    def test_extract(self):
        self.assertEqual(extract_inbound(SAMPLE_WEBHOOK),
                         ("+15550001111", "计划模板怎么下载？", "chat-1"))

    def test_process_and_dedupe(self):
        self.assertEqual(process_payload(SAMPLE_WEBHOOK)["status"], "replied")
        self.assertEqual(process_payload(SAMPLE_WEBHOOK)["status"], "duplicate")

    def test_ignored_event(self):
        p = dict(SAMPLE_WEBHOOK, event_type="message.delivered",
                 event_id="evt-test-2")
        self.assertEqual(process_payload(p)["status"], "ignored")


class TestReportAuth(unittest.TestCase):
    def test_remote_denied_without_token_configured(self):
        os.environ.pop("REPORT_TOKEN", None)
        self.assertFalse(report_authorized("203.0.113.9"))
        self.assertTrue(report_authorized("127.0.0.1"))

    def test_remote_requires_matching_token(self):
        os.environ["REPORT_TOKEN"] = "test-token"
        try:
            self.assertFalse(report_authorized("203.0.113.9"))
            self.assertFalse(report_authorized("203.0.113.9", "wrong"))
            self.assertTrue(report_authorized("203.0.113.9", "test-token"))
        finally:
            os.environ.pop("REPORT_TOKEN", None)


if __name__ == "__main__":
    unittest.main()
