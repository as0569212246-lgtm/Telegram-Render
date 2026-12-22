from unittest.mock import patch
import app as bot_app


def test_status_page():
    client = bot_app.app.test_client()
    res = client.get("/status")
    assert res.status_code == 200
    assert "Running" in res.get_data(as_text=True)
    print("Status page test passed.")


def test_webhook_order_status():
    client = bot_app.app.test_client()
    update = {
        "update_id": 100,
        "message": {
            "message_id": 1,
            "chat": {"id": 987654321, "type": "private"},
            "text": "Where is my order 1001?",
        },
    }
    with patch.object(bot_app, "BOT_TOKEN", "FAKE_TOKEN"), patch("requests.post") as mock_post:
        res = client.post("/webhook", json=update)
        assert res.status_code == 200
        assert res.get_json() == {"ok": True}
        args, kwargs = mock_post.call_args
        assert args[0] == "https://api.telegram.org/botFAKE_TOKEN/sendMessage"
        assert "1001" in kwargs["json"]["text"]
        print("Order status test passed:", kwargs["json"])


def test_webhook_arabic_hours():
    client = bot_app.app.test_client()
    update = {
        "update_id": 101,
        "message": {
            "message_id": 2,
            "chat": {"id": 555, "type": "private"},
            "text": "متى ساعات العمل؟",
        },
    }
    with patch.object(bot_app, "BOT_TOKEN", "FAKE_TOKEN"), patch("requests.post") as mock_post:
        res = client.post("/webhook", json=update)
        assert res.status_code == 200
        _, kwargs = mock_post.call_args
        assert "الأحد" in kwargs["json"]["text"]
        print("Arabic hours test passed:", kwargs["json"])


def test_webhook_complaint():
    client = bot_app.app.test_client()
    update = {
        "update_id": 102,
        "message": {
            "message_id": 3,
            "chat": {"id": 777, "type": "private"},
            "text": "I have a complaint about my late delivery",
        },
    }
    with patch.object(bot_app, "BOT_TOKEN", "FAKE_TOKEN"), patch("requests.post") as mock_post:
        res = client.post("/webhook", json=update)
        assert res.status_code == 200
        _, kwargs = mock_post.call_args
        assert "sorry" in kwargs["json"]["text"].lower()
        print("Complaint test passed:", kwargs["json"])


def test_webhook_arabic_order():
    client = bot_app.app.test_client()
    update = {
        "update_id": 103,
        "message": {
            "message_id": 4,
            "chat": {"id": 888, "type": "private"},
            "text": "بدي اعرف حالة الطلب 1002",
        },
    }
    with patch.object(bot_app, "BOT_TOKEN", "FAKE_TOKEN"), patch("requests.post") as mock_post:
        res = client.post("/webhook", json=update)
        assert res.status_code == 200
        _, kwargs = mock_post.call_args
        assert "1002" in kwargs["json"]["text"]
        print("Arabic order test passed:", kwargs["json"])


def test_webhook_no_message():
    client = bot_app.app.test_client()
    with patch.object(bot_app, "BOT_TOKEN", "FAKE_TOKEN"), patch("requests.post") as mock_post:
        res = client.post("/webhook", json={"update_id": 104})
        assert res.status_code == 200
        assert res.get_json() == {"ok": True}
        assert not mock_post.called
        print("Empty update test passed.")


if __name__ == "__main__":
    test_status_page()
    test_webhook_order_status()
    test_webhook_arabic_hours()
    test_webhook_complaint()
    test_webhook_arabic_order()
    test_webhook_no_message()
    print("All tests passed!")
