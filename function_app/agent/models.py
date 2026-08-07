from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class Conversation:
    channel: str
    identifier: str
    history: list[dict] = field(default_factory=list)
    status: str = "active"
    zendesk_ticket_id: str | None = None
    customer_name: str | None = None
    email: str | None = None
    customer_tier: str = "Standard"
    last_message_id: str | None = None
    created_at: str = ""
    updated_at: str = ""

    def history_json(self) -> str:
        return json.dumps(self.history)

    @classmethod
    def load_history(cls, json_str: str, *, channel: str, identifier: str) -> "Conversation":
        return cls(channel=channel, identifier=identifier, history=json.loads(json_str) if json_str else [])


@dataclass
class InboundMessage:
    channel: str
    identifier: str
    text: str
    provider_message_id: str
    customer_name: str | None = None
    email: str | None = None
    customer_tier: str = "Standard"
    meta: dict = field(default_factory=dict)


@dataclass
class AgentOutcome:
    reply: str
    action: str
    hitl_reason: str | None = None
    zendesk_ticket_id: str | None = None
    target_group_name: str | None = None
    severity: str | None = None


@dataclass
class PolicyDecision:
    action: str
    reason: str | None = None
