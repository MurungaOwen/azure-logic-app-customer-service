from __future__ import annotations

from function_app.agent.models import AgentOutcome, InboundMessage

HANDED_OFF_REPLY = "Your request is already with our team. A human will follow up shortly."


def process_inbound(store, agent, zendesk, msg: InboundMessage) -> AgentOutcome | None:
    conv = store.get(msg.channel, msg.identifier)
    if conv is None:
        from function_app.agent.models import Conversation
        conv = Conversation(channel=msg.channel, identifier=msg.identifier,
                            customer_name=msg.customer_name, email=msg.email, customer_tier=msg.customer_tier)

    if conv.last_message_id == msg.provider_message_id:
        return None
    conv.last_message_id = msg.provider_message_id

    if conv.status == "handed_off":
        if conv.zendesk_ticket_id:
            zendesk.add_comment(int(conv.zendesk_ticket_id), body=msg.text, public=True)
        conv.history.append({"role": "user", "content": msg.text})
        store.save(conv)
        return AgentOutcome(reply=HANDED_OFF_REPLY, action="handed_off", zendesk_ticket_id=conv.zendesk_ticket_id)

    outcome = agent.run(msg, conv)
    store.save(conv)
    return outcome
