import json

import azure.functions as func

import function_app.webhook_whatsapp as wh


def _req(params):
    return func.HttpRequest(method="POST", url="https://x/webhook/whatsapp", params=params,
                            body=json.dumps(params).encode())


def test_whatsapp_returns_ok(monkeypatch):
    from function_app.agent.models import AgentOutcome, InboundMessage

    def fake_parse(form):
        return InboundMessage(channel="whatsapp", identifier="+1", text="hi", provider_message_id="SM1")

    def fake_verify(*a, **k):
        return True

    def fake_process(store, agent, zendesk, msg):
        return AgentOutcome(reply="hello", action="auto_resolve")

    def fake_send(*a, **k):
        pass

    monkeypatch.setattr("function_app.webhook_whatsapp.parse_twilio_webhook", fake_parse)
    monkeypatch.setattr("function_app.webhook_whatsapp.verify_twilio_signature", fake_verify)
    monkeypatch.setattr("function_app.webhook_whatsapp.process_inbound", fake_process)
    monkeypatch.setattr("function_app.webhook_whatsapp.send_whatsapp", fake_send)

    resp = wh.main(_req({"From": "whatsapp:+1", "Body": "hi", "MessageSid": "SM1"}))
    assert resp.status_code == 200


def test_whatsapp_rejects_bad_signature(monkeypatch):
    def fake_verify(*a, **k):
        return False

    monkeypatch.setattr("function_app.webhook_whatsapp.verify_twilio_signature", fake_verify)
    resp = wh.main(_req({"From": "whatsapp:+1", "Body": "hi", "MessageSid": "SM1"}))
    assert resp.status_code == 401
