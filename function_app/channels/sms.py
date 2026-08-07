from __future__ import annotations

from azure.communication.sms import SmsClient

from function_app.agent.models import InboundMessage


def parse_acs_sms_event(event: dict) -> InboundMessage | None:
    data = (event or {}).get("data") or {}
    identifier = data.get("from")
    text = data.get("message")
    evt_id = event.get("id")
    if not (identifier and text and evt_id):
        return None
    return InboundMessage(channel="sms", identifier=identifier, text=text, provider_message_id=evt_id)


def send_sms(conn_str: str, from_number: str, to: str, message: str) -> None:
    client = SmsClient.from_connection_string(conn_str)
    client.send(from_=from_number, to=[to], message=message)
