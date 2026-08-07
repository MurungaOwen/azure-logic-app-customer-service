import json
from function_app.agent.models import Conversation, InboundMessage, AgentOutcome


def test_conversation_history_json_roundtrip():
    conv = Conversation(channel="whatsapp", identifier="+123", history=[{"role": "user", "content": "hi", "ts": "t"}])
    loaded = Conversation.load_history(conv.history_json(), channel="whatsapp", identifier="+123")
    assert loaded.history == conv.history
    assert loaded.channel == "whatsapp"


def test_inbound_message_defaults():
    msg = InboundMessage(channel="sms", identifier="+123", text="hello", provider_message_id="m1")
    assert msg.customer_tier == "Standard"
    assert msg.meta == {}


def test_agent_outcome_actions_enum():
    for action in ("auto_resolve", "handoff", "handed_off", "error"):
        assert AgentOutcome(reply="r", action=action).action == action
