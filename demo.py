"""Three-scene local demo. Run: python3 demo.py

Scene 1: a buyer asks how to download a product (FAQ auto-reply).
Scene 2: bargaining — the agent holds its floor price, then escalates
         to the seller when the buyer keeps pushing below it.
Scene 3: a second buyer agrees at the floor price, pays (simulated),
         receives delivery instructions, and the seller gets a daily report.

Everything runs locally against the rule engine with a mock sender;
no real messages are sent.
"""
from engine import Store, daily_report, handle_message
from linq_client import LinqClient

BUYER = "+15550001111"   # fictional demo number
client = LinqClient(api_key="")  # force mock mode


def turn(store, buyer_text):
    print(f"\n买家：{buyer_text}")
    reply = handle_message(store, BUYER, buyer_text)
    client.send_text(BUYER, reply.text)
    if reply.seller_summary:
        print(f"[卖家收到] {reply.seller_summary}")
    return reply


def main():
    store = Store()
    print("=== 场景 1：咨询下载 ===")
    turn(store, "这个计划模板怎么下载？")

    print("\n=== 场景 2：议价守底线 → 转人工 ===")
    turn(store, "8块卖不卖")
    turn(store, "7块5吧，便宜点")

    print("\n=== 场景 3：模拟付款交付 + 卖家日报 ===")
    print("\n买家2：照片预设包 15 可以吗")
    r = handle_message(store, "+15550002222", "照片预设包 15 可以吗")
    client.send_text("+15550002222", r.text)
    print("\n买家2：已付款")
    r = handle_message(store, "+15550002222", "已付款")
    client.send_text("+15550002222", r.text)

    print(f"\n[卖家收到日报]\n{daily_report(store)}")


if __name__ == "__main__":
    main()
