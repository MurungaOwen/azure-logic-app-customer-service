from __future__ import annotations

from twilio.request_validator import RequestValidator
from twilio.rest import Client

from function_app.agent.models import InboundMessage

PREFIX = "whatsapp:"


def parse_twilio_webhook(form) -> InboundMessage | None:
    from_num = form.get("From") or form.get("WaId")
    body = form.get("Body")
    sid = form.get("MessageSid")
    if not (from_num and body and sid):
        return None
    identifier = from_num if from_num.startswith(PREFIX) else f"{PREFIX}{from_num}"
    return InboundMessage(channel="whatsapp", identifier=identifier, text=body, provider_message_id=sid)


def verify_twilio_signature(auth_token: str, url: str, params: dict, signature: str) -> bool:
    if not signature:
        return False
    return RequestValidator(auth_token).validate(url, params, signature)


def send_whatsapp(account_sid: str, auth_token: str, from_number: str, to: str, body: str) -> None:
    client = Client(account_sid, auth_token)
    client.messages.create(to=to, from_=from_number, body=body)
