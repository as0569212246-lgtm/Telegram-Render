import os
import re
import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/sendMessage"

# بيانات تجريبية لحالة الطلبات
SAMPLE_ORDERS = {
    "1001": {
        "en": "Shipped - expected delivery tomorrow.",
        "ar": "تم شحن الطلب، ومن المتوقع وصوله غداً.",
    },
    "1002": {
        "en": "Processing in our warehouse.",
        "ar": "الطلب قيد التجهيز في المستودع.",
    },
    "1003": {
        "en": "Delivered on December 20, 2026.",
        "ar": "تم تسليم الطلب بتاريخ 20 ديسمبر 2026.",
    },
}

STATUS_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Telegram-Render Bot Status</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 600px; margin: 40px auto; padding: 20px; }
    .card { border: 1px solid #ddd; border-radius: 8px; padding: 20px; background: #f9f9f9; }
    .ok { color: #16794f; font-weight: bold; }
  </style>
</head>
<body>
  <div class="card">
    <h2>Telegram-Render Customer Service Bot</h2>
    <p>Status: <span class="ok">Running</span></p>
    <p>Sample reply: {{ reply }}</p>
  </div>
</body>
</html>
"""


def is_arabic(text):
    return bool(re.search(r"[\u0600-\u06FF]", text))


def extract_message(update):
    message = update.get("message") or update.get("edited_message")
    if not message:
        return None, ""
    chat_id = message.get("chat", {}).get("id")
    text = message.get("text", "")
    return chat_id, text


def send_telegram_reply(token, chat_id, text):
    url = TELEGRAM_API_URL.format(token=token)
    payload = {"chat_id": chat_id, "text": text}
    return requests.post(url, json=payload, timeout=10)


def respond(message):
    if not message or not message.strip():
        return "Hello! How can I help you today? / مرحباً! كيف يمكنني مساعدتك اليوم؟"

    ar = is_arabic(message)
    msg = message.lower().strip()

    # 1. الشكاوى (نختبرها أولاً لتفادي تداخل كلمات مثل "تأخير التوصيل")
    ar_complaints = (
        "شكوى", "شكوي", "مشكلة", "مشكله", "تأخير", "تاخير",
        "متأخر", "تالف", "سيئ", "سيء", "استرجاع", "إرجاع", "عطل"
    )
    if any(k in msg for k in ar_complaints) or re.search(
        r"\b(complaint|complain|problem|issue|late|delay|delayed|damaged|broken|bad|refund|missing)\b",
        msg,
    ):
        return (
            "نأسف جداً لأي إزعاج! أرسل رقم الطلب وتفاصيل المشكلة وسيتابع معك فريق الدعم خلال 24 ساعة."
            if ar
            else "We're sorry for the inconvenience! Please share your order number and issue details, and our support team will follow up within 24 hours."
        )

    # 2. حالة الطلب
    ar_orders = ("طلب", "تتبع", "شحن", "توصيل", "اوردر", "أوردر")
    order_match = re.search(r"(\d{3,})", msg)
    if (
        any(k in msg for k in ar_orders)
        or re.search(r"\b(order|status|track|tracking|shipping|shipment|delivery|package)\b", msg)
        or (order_match and order_match.group(1) in SAMPLE_ORDERS)
    ):
        if order_match:
            order_id = order_match.group(1)
            info = SAMPLE_ORDERS.get(order_id)
            if info:
                return (
                    f"حالة الطلب #{order_id}: {info['ar']}"
                    if ar
                    else f"Order #{order_id} status: {info['en']}"
                )
            return (
                f"لم نجد طلباً برقم #{order_id}. تأكد من الرقم أو جرّب أرقاماً تجريبية: 1001، 1002، 1003."
                if ar
                else f"Order #{order_id} was not found. Please check the number (sample IDs: 1001, 1002, 1003)."
            )
        return (
            "أكيد! أرسل لي رقم الطلب (مثال: طلب 1001) حتى أتحقق من حالته لك."
            if ar
            else "Sure! Please send your order number (e.g., order 1001) so I can check its status."
        )

    # 3. ساعات العمل
    ar_hours = (
        "ساعات", "ساعة", "العمل", "دوام", "الدوام",
        "مواعيد", "مفتوح", "تفتح", "تغلق", "بتفتح", "بتسكر"
    )
    if any(k in msg for k in ar_hours) or re.search(
        r"\b(hours|hour|open|opening|close|closing|schedule|working)\b",
        msg,
    ):
        return (
            "ساعات العمل لدينا من الأحد إلى الخميس، من 9:00 صباحاً حتى 6:00 مساءً."
            if ar
            else "Our business hours are Sunday to Thursday, 9:00 AM to 6:00 PM."
        )

    # 4. التحية والشكر
    ar_greetings = ("مرحبا", "أهلا", "اهلا", "السلام", "هلا", "هاي")
    if (
        msg.startswith("/start")
        or any(k in msg for k in ar_greetings)
        or re.search(r"\b(hello|hi|hey|good morning|good evening)\b", msg)
    ):
        return (
            "أهلاً بك في خدمة العملاء! يمكنك سؤالي عن: حالة الطلب، تقديم شكوى، أو ساعات العمل."
            if ar
            else "Hello! Welcome to customer service. You can ask me about order status, complaints, or business hours."
        )

    ar_thanks = ("شكرا", "شكراً", "مشكور", "يسلمو")
    if any(k in msg for k in ar_thanks) or re.search(r"\b(thanks|thank you|thx)\b", msg):
        return (
            "عفواً! يسعدني مساعدتك في أي وقت."
            if ar
            else "You're welcome! Happy to help anytime."
        )

    # 5. الرد الاحتياطي
    return (
        "عذراً، لم أفهم طلبك. يمكنك السؤال عن: حالة الطلب، الشكاوى، أو ساعات العمل."
        if ar
        else "Sorry, I didn't understand that. You can ask about order status, complaints, or business hours."
    )


@app.route("/")
@app.route("/status")
def status_page():
    reply = respond("hello")
    return render_template_string(STATUS_PAGE, reply=reply)


@app.route("/webhook", methods=["POST"])
def telegram_webhook():
    update = request.get_json(silent=True) or {}
    chat_id, text = extract_message(update)

    if chat_id is None:
        return jsonify({"ok": True})

    reply = respond(text)

    if BOT_TOKEN:
        try:
            send_telegram_reply(BOT_TOKEN, chat_id, reply)
        except requests.exceptions.RequestException as e:
            print(f"Error sending Telegram reply: {e}")
    else:
        print(f"BOT_TOKEN not set. Would send to {chat_id}: {reply}")

    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
