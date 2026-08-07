from function_app.channels.common import process_inbound, HANDED_OFF_REPLY
from function_app.channels.whatsapp import parse_twilio_webhook, verify_twilio_signature
from function_app.agent.models import InboundMessage, Conversation, AgentOutcome


class FakeStore:
    def __init__(self, conv=None):
        self.conv = conv
        self.saved = None

    def get(self, channel, identifier):
        return self.conv

    def save(self, conv):
        self.saved = conv


class FakeAgent:
    def run(self, msg, conv):
        conv.history.append({"role": "assistant", "content": "hi"})
        return AgentOutcome(reply="hi", action="auto_resolve")


def test_process_inbound_new_conversation():
    store = FakeStore()
    out = process_inbound(store, FakeAgent(), None, InboundMessage(channel="whatsapp", identifier="+1", text="hello", provider_message_id="m1"))
    assert out.action == "auto_resolve"
    assert store.saved is not None


def test_process_inbound_dedupe():
    conv = Conversation(channel="whatsapp", identifier="+1", last_message_id="m1")
    store = FakeStore(conv)
    out = process_inbound(store, FakeAgent(), None, InboundMessage(channel="whatsapp", identifier="+1", text="dup", provider_message_id="m1"))
    assert out is None


def test_process_inbound_handed_off():
    conv = Conversation(channel="whatsapp", identifier="+1", status="handed_off", zendesk_ticket_id="42")
    store = FakeStore(conv)
    comments = []

    class Z:
        def add_comment(self, ticket_id, body, public=True):
            comments.append((ticket_id, body, public))

    out = process_inbound(store, FakeAgent(), Z(), InboundMessage(channel="whatsapp", identifier="+1", text="still broken", provider_message_id="m2"))
    assert out.action == "handed_off"
    assert out.reply == HANDED_OFF_REPLY
    assert comments == [("42", "still broken", True)]


def test_parse_twilio_form():
    msg = parse_twilio_webhook({"From": "whatsapp:+254712345678", "Body": "hello", "MessageSid": "SM1"})
    assert msg.channel == "whatsapp"
    assert msg.identifier == "whatsapp:+254712345678"
    assert msg.text == "hello"
    assert msg.provider_message_id == "SM1"


def test_parse_twilio_missing_fields():
    assert parse_twilio_webhook({}) is None


def test_verify_twilio_signature():
    auth = "testauthtoken123"
    url = "https://example.com/webhook/whatsapp"
    params = {"From": "whatsapp:+1", "Body": "hi", "MessageSid": "SM1"}
    from twilio.request_validator import RequestValidator
    sig = RequestValidator(auth).compute_signature(url, params)
    assert verify_twilio_signature(auth, url, params, sig) is True
    assert verify_twilio_signature(auth, url, params, "bad") is False
