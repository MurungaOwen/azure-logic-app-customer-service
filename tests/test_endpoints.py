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


def test_sms_event_grid_processes(monkeypatch):
    from function_app.agent.models import AgentOutcome, InboundMessage
    import function_app.webhook_sms as sms_mod

    def fake_parse(event):
        return InboundMessage(channel="sms", identifier="+2547", text="hi", provider_message_id="evt1")

    def fake_process(store, agent, zendesk, msg):
        return AgentOutcome(reply="ok", action="auto_resolve")

    sent = []

    def fake_send(*a, **k):
        sent.append(k)

    monkeypatch.setattr("function_app.webhook_sms.parse_acs_sms_event", fake_parse)
    monkeypatch.setattr("function_app.webhook_sms.process_inbound", fake_process)
    monkeypatch.setattr("function_app.webhook_sms.send_sms", fake_send)
    sms_mod.main({"id": "evt1", "data": {"from": "+2547", "message": "hi"}})
    assert len(sent) == 1


def test_chat_endpoint(monkeypatch):
    from function_app.agent.models import AgentOutcome
    import function_app.chat as chat_mod

    def fake_process(store, agent, zendesk, msg):
        return AgentOutcome(reply="hello", action="auto_resolve")

    monkeypatch.setattr("function_app.chat.process_inbound", fake_process)
    resp = chat_mod.main(func.HttpRequest(method="POST", url="https://x/chat",
                                          body=json.dumps({"conversation_id": "s1", "message": "hi"}).encode()))
    assert resp.status_code == 200
    assert json.loads(resp.get_body())["reply"] == "hello"
