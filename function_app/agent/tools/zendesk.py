from __future__ import annotations

import json

import requests


def load_group_map(path: str) -> dict[str, int]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {g["name"]: g["group_id"] for g in data["groups"]}


def group_id_for(group_map: dict[str, int], name: str) -> int | None:
    return group_map.get(name)


class ZendeskClient:
    def __init__(self, subdomain: str, api_token: str):
        self.base = f"https://{subdomain}.zendesk.com/api/v2"
        self.auth = f"Basic {api_token}"

    def _headers(self):
        return {"Authorization": self.auth, "Content-Type": "application/json"}

    def create_ticket(self, subject, description, priority="normal", type="question",
                      group_id=None, requester_name=None, requester_email=None,
                      tags=None, public_comment=None, private_note=None) -> dict:
        ticket = {
            "subject": subject,
            "description": description,
            "priority": priority,
            "type": type,
            "tags": tags or [],
        }
        if group_id:
            ticket["group_id"] = group_id
        if requester_name or requester_email:
            ticket["requester"] = {"name": requester_name, "email": requester_email}
        comment = {}
        if public_comment:
            comment["body"] = public_comment
            comment["public"] = True
        elif private_note:
            comment["body"] = private_note
            comment["public"] = False
        if comment:
            ticket["comment"] = comment
        resp = requests.post(f"{self.base}/tickets.json", headers=self._headers(), json={"ticket": ticket}, timeout=30)
        resp.raise_for_status()
        data = resp.json()["ticket"]
        return {"id": data["id"], "url": data["url"]}

    def update_ticket(self, ticket_id: int, status: str) -> dict:
        resp = requests.put(f"{self.base}/tickets/{ticket_id}.json", headers=self._headers(),
                            json={"ticket": {"status": status}}, timeout=30)
        resp.raise_for_status()
        return {"id": resp.json()["ticket"]["id"]}

    def add_comment(self, ticket_id: int, body: str, public: bool = True) -> dict:
        resp = requests.post(f"{self.base}/tickets/{ticket_id}/comments.json", headers=self._headers(),
                             json={"ticket": {"comment": {"body": body, "public": public}}}, timeout=30)
        resp.raise_for_status()
        return {"id": ticket_id}


ZENDESK_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_ticket",
            "description": "Create a Zendesk support ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subject": {"type": "string"},
                    "description": {"type": "string"},
                    "priority": {"type": "string", "enum": ["urgent", "high", "normal", "low"]},
                    "type": {"type": "string", "enum": ["incident", "question", "task"]},
                    "target_group_name": {"type": "string"},
                },
                "required": ["subject", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_ticket",
            "description": "Change the status of an existing Zendesk ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "status": {"type": "string", "enum": ["open", "pending", "solved"]},
                },
                "required": ["ticket_id", "status"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_comment",
            "description": "Add a comment (public or internal note) to a Zendesk ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "body": {"type": "string"},
                    "public": {"type": "boolean"},
                },
                "required": ["ticket_id", "body"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "handoff_to_human",
            "description": "Escalate this conversation to a human agent.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string"},
                    "target_group_name": {"type": "string"},
                },
                "required": ["reason"],
            },
        },
    },
]
