import json

from function_app.agent.agent import Agent
from function_app.agent.models import InboundMessage, Conversation


class FakeOpenAI:
    def __init__(self, responses):
        self._responses = responses
        self.calls = 0
        self.chat = _FakeChat(self)

    def next(self):
        return self._responses.pop(0)


class _FakeChat:
    def __init__(self, owner):
        self.completions = _FakeCompletions(owner)


class _FakeCompletions:
    def __init__(self, owner):
        self._owner = owner

    def create(self, **kw):
        self._owner.calls += 1
        return self._owner.next()


def make_agent(fake, zendesk=None):
    return Agent(
        endpoint="https://x.openai.azure.com",
        api_key="k",
        deployment="gpt-4o-mini",
        store=None,
        zendesk_client=zendesk,
        group_map={"Billing Escalations": 360002222222},
        _llm=fake,
    )


def test_simple_auto_resolve():
    env = {"reply": "Hi! Docs are at docs.example.com.", "severity": "P4_LOW", "confidence_score": 0.99,
           "hitl_required": False, "hitl_reason": "", "category": "General_Bug", "target_group_name": "Tier 1 Support Desk"}
    agent = make_agent(FakeOpenAI([_FakeResp(json.dumps(env))]))
    conv = Conversation(channel="whatsapp", identifier="+1")
    out = agent.run(InboundMessage(channel="whatsapp", identifier="+1", text="where docs", provider_message_id="m1"), conv)
    assert out.action == "auto_resolve"
    assert "docs" in out.reply
    assert conv.history[0]["role"] == "user"
    assert conv.history[-1]["role"] == "assistant"


def test_handoff_policy():
    env = {"reply": "let me route you", "severity": "P2_HIGH", "confidence_score": 0.9, "hitl_required": False,
           "hitl_reason": "billing", "category": "Billing", "target_group_name": "Billing Escalations"}
    agent = make_agent(FakeOpenAI([_FakeResp(json.dumps(env))]))
    conv = Conversation(channel="sms", identifier="+1")
    out = agent.run(InboundMessage(channel="sms", identifier="+1", text="billed twice", provider_message_id="m1"), conv)
    assert out.action == "handoff"
    assert out.target_group_name == "Billing Escalations"


def test_tool_call_then_answer():
    env = {"reply": "Ticket 42 created.", "severity": "P4_LOW", "confidence_score": 0.99, "hitl_required": False,
           "hitl_reason": "", "category": "General_Bug", "target_group_name": "Tier 1 Support Desk"}
    tool_msg = _FakeResp(None, tool_calls=[_FakeToolCall("call_1", "create_ticket", json.dumps({"subject": "S", "description": "D"}))])
    fake = FakeOpenAI([tool_msg, _FakeResp(json.dumps(env))])

    class Z:
        def __init__(self):
            self.calls = []

        def create_ticket(self, subject, description, priority="normal", type="question", group_id=None, **kw):
            self.calls.append((subject, description))
            return {"id": 42, "url": "https://z/42"}

    z = Z()
    agent = make_agent(fake, zendesk=z)
    conv = Conversation(channel="whatsapp", identifier="+1")
    out = agent.run(InboundMessage(channel="whatsapp", identifier="+1", text="open a ticket", provider_message_id="m1"), conv)
    assert z.calls == [("S", "D")]
    assert out.zendesk_ticket_id == "42"
    assert fake.calls == 2


class _FakeResp:
    def __init__(self, content, tool_calls=None):
        self.choices = [type("C", (), {"message": type("M", (), {"content": content, "tool_calls": tool_calls})()})()]


class _FakeToolCall:
    def __init__(self, call_id, name, args_json):
        self.id = call_id
        self.function = type("F", (), {"name": name, "arguments": args_json})()
