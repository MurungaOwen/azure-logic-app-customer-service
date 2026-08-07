from function_app.channels.web import parse_chat, render_chat
from function_app.agent.models import AgentOutcome


def test_parse_chat():
    msg = parse_chat({"conversation_id": "sess-1", "message": "hello", "customer_name": "Ann"})
    assert msg.channel == "web"
    assert msg.identifier == "sess-1"
    assert msg.text == "hello"
    assert msg.customer_name == "Ann"


def test_render_chat():
    out = AgentOutcome(reply="hi", action="auto_resolve")
    assert render_chat(out) == {"reply": "hi", "action": "auto_resolve"}
