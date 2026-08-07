from __future__ import annotations

import hashlib

from function_app.agent.models import AgentOutcome, InboundMessage


def parse_chat(body: dict) -> InboundMessage:
    conversation_id = body.get("conversation_id") or "anon"
    text = body.get("message", "")
    msg_id = hashlib.md5(f"{conversation_id}:{text}".encode()).hexdigest()
    return InboundMessage(
        channel="web", identifier=conversation_id, text=text,
        provider_message_id=msg_id,
        customer_name=body.get("customer_name"),
        email=body.get("email"),
        customer_tier=body.get("customer_tier", "Standard"),
    )


def render_chat(outcome: AgentOutcome) -> dict:
    return {"reply": outcome.reply, "action": outcome.action}
