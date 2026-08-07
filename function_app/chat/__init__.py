import json
import logging
import os

import azure.functions as func

from function_app.agent.agent import Agent
from function_app.agent.models import AgentOutcome
from function_app.agent.store import ConversationStore
from function_app.agent.tools.zendesk import ZendeskClient, load_group_map
from function_app.channels.common import process_inbound
from function_app.channels.web import parse_chat, render_chat

log = logging.getLogger("chat")


def _components():
    store = ConversationStore(os.environ["TABLE_STORAGE_CONNECTION_STRING"], os.environ.get("CONVERSATIONS_TABLE_NAME", "conversations"))
    zendesk = ZendeskClient(os.environ["ZENDESK_SUBDOMAIN"], os.environ["ZENDESK_API_TOKEN"])
    group_map = load_group_map(os.path.join(os.path.dirname(__file__), "..", "zendesk_groups.json"))
    agent = Agent(endpoint=os.environ["AZURE_OPENAI_ENDPOINT"], api_key=os.environ["AZURE_OPENAI_API_KEY"],
                  deployment=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"], store=store,
                  zendesk_client=zendesk, group_map=group_map)
    return store, agent, zendesk


def main(req: func.HttpRequest) -> func.HttpResponse:
    try:
        body = req.get_json()
    except Exception:
        return func.HttpResponse("Bad Request", status_code=400)

    msg = parse_chat(body)
    try:
        store, agent, zendesk = _components()
        outcome = process_inbound(store, agent, zendesk, msg)
        if outcome is None:
            outcome = AgentOutcome(reply="", action="duplicate")
    except Exception as e:
        log.exception("chat processing failed")
        return func.HttpResponse(f'{{"error": "{e}"}}', status_code=500)

    return func.HttpResponse(json.dumps(render_chat(outcome)), status_code=200, mimetype="application/json")
