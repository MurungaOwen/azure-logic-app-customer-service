import logging
import os

import azure.functions as func

from function_app.agent.agent import Agent
from function_app.agent.store import ConversationStore
from function_app.agent.tools.zendesk import ZendeskClient, load_group_map
from function_app.channels.common import process_inbound
from function_app.channels.whatsapp import parse_twilio_webhook, send_whatsapp, verify_twilio_signature

log = logging.getLogger("whatsapp")


def _components():
    store = ConversationStore(os.environ["TABLE_STORAGE_CONNECTION_STRING"], os.environ.get("CONVERSATIONS_TABLE_NAME", "conversations"))
    zendesk = ZendeskClient(os.environ["ZENDESK_SUBDOMAIN"], os.environ["ZENDESK_API_TOKEN"])
    group_map = load_group_map(os.path.join(os.path.dirname(__file__), "..", "zendesk_groups.json"))
    agent = Agent(endpoint=os.environ["AZURE_OPENAI_ENDPOINT"], api_key=os.environ["AZURE_OPENAI_API_KEY"],
                  deployment=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"], store=store,
                  zendesk_client=zendesk, group_map=group_map)
    return store, agent, zendesk


def main(req: func.HttpRequest) -> func.HttpResponse:
    params = dict(req.form)
    signature = req.headers.get("X-Twilio-Signature", "")
    if not verify_twilio_signature(os.environ["TWILIO_AUTH_TOKEN"], req.url, params, signature):
        return func.HttpResponse("Unauthorized", status_code=401)

    msg = parse_twilio_webhook(params)
    if msg is None:
        return func.HttpResponse("Bad Request", status_code=400)

    try:
        store, agent, zendesk = _components()
        outcome = process_inbound(store, agent, zendesk, msg)
        if outcome and outcome.action == "auto_resolve" and outcome.reply:
            send_whatsapp(os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"],
                          os.environ["TWILIO_WHATSAPP_NUMBER"], msg.identifier, outcome.reply)
    except Exception as e:
        log.exception("whatsapp processing failed")
        return func.HttpResponse(f'{{"ok": false, "error": "{e}"}}', status_code=500)

    return func.HttpResponse('{"ok": true}', status_code=200, mimetype="application/json")
