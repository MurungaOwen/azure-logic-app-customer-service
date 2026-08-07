import logging
import os

from function_app.agent.agent import Agent
from function_app.agent.store import ConversationStore
from function_app.agent.tools.zendesk import ZendeskClient, load_group_map
from function_app.channels.common import process_inbound
from function_app.channels.sms import parse_acs_sms_event, send_sms

log = logging.getLogger("sms")


def _components():
    store = ConversationStore(os.environ["TABLE_STORAGE_CONNECTION_STRING"], os.environ.get("CONVERSATIONS_TABLE_NAME", "conversations"))
    zendesk = ZendeskClient(os.environ["ZENDESK_SUBDOMAIN"], os.environ["ZENDESK_API_TOKEN"])
    group_map = load_group_map(os.path.join(os.path.dirname(__file__), "..", "zendesk_groups.json"))
    agent = Agent(endpoint=os.environ["AZURE_OPENAI_ENDPOINT"], api_key=os.environ["AZURE_OPENAI_API_KEY"],
                  deployment=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"], store=store,
                  zendesk_client=zendesk, group_map=group_map)
    return store, agent, zendesk


def main(event: dict) -> None:
    try:
        msg = parse_acs_sms_event(event)
        if msg is None:
            return
        store, agent, zendesk = _components()
        outcome = process_inbound(store, agent, zendesk, msg)
        if outcome and outcome.action == "auto_resolve" and outcome.reply:
            send_sms(os.environ["ACS_CONNECTION_STRING"], os.environ["ACS_SMS_NUMBER"],
                     msg.identifier, outcome.reply)
    except Exception:
        log.exception("sms event processing failed")
