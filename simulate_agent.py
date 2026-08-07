"""Local interactive simulator for the support agent.

Usage:  python simulate_agent.py
Loads a .env file from the repo root if present (see .env.example).
Uses AZURE_OPENAI_* env vars when available, otherwise prints a canned reply.
"""
import json
import os

from dotenv import load_dotenv

from function_app.agent.agent import Agent
from function_app.agent.models import Conversation, InboundMessage
from function_app.agent.tools.zendesk import load_group_map

load_dotenv()


class MemoryStore:
    def __init__(self):
        self.data = {}

    def get(self, channel, identifier):
        return self.data.get((channel, identifier))

    def save(self, conv):
        self.data[(conv.channel, conv.identifier)] = conv


class CannedLLM:
    def __init__(self):
        self.chat = _Chat()

    def chat_completions(self, **kw):
        raise NotImplementedError


class _Chat:
    def __init__(self):
        self.completions = _Completions()


class _Completions:
    def create(self, **kw):
        envelope = json.dumps({
            "reply": "Thanks for reaching out! Our team has logged your request and will follow up shortly.",
            "severity": "P3_MEDIUM",
            "confidence_score": 0.9,
            "hitl_required": False,
            "hitl_reason": "",
            "category": "General_Bug",
            "target_group_name": "Tier 1 Support Desk",
            "ticket_subject": "General inquiry",
            "summary": "Canned simulator reply.",
        })
        return type("R", (), {"choices": [type("C", (), {"message": type("M", (), {"content": envelope, "tool_calls": None})()})()]})()


def main():
    store = MemoryStore()
    group_map = load_group_map("function_app/zendesk_groups.json")
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    key = os.getenv("AZURE_OPENAI_API_KEY", "")
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o-mini")

    use_canned = not (endpoint and key)
    agent = Agent(endpoint=endpoint, api_key=key, deployment=deployment,
                  store=store, zendesk_client=None, group_map=group_map,
                  _llm=CannedLLM() if use_canned else None)
    if use_canned:
        print("NOTE: AZURE_OPENAI_* env vars not set — using canned replies.")

    channel = input("Channel (whatsapp/sms/web): ").strip() or "web"
    identifier = input("Identifier: ").strip() or "local-user"

    while True:
        text = input("\nYou> ").strip()
        if text in ("quit", "exit"):
            break
        conv = store.get(channel, identifier) or Conversation(channel=channel, identifier=identifier)
        outcome = agent.run(InboundMessage(channel=channel, identifier=identifier,
                                           text=text, provider_message_id=id(text)), conv)
        store.save(conv)
        print(f"Agent [{outcome.action}]: {outcome.reply}")
        if outcome.action == "handoff":
            print(f"  -> handoff: {outcome.hitl_reason}")


if __name__ == "__main__":
    main()
