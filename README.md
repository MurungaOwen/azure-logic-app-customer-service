# Support Agent — Customer-Facing AI Support (Azure Functions)

A multi-turn, customer-facing AI support agent built with **Azure Functions (Python)**, **Azure OpenAI (gpt-4o-mini)**, and **Zendesk**. Holds real conversations across WhatsApp, SMS, and web chat — answers questions, triages issues, creates/updates Zendesk tickets, auto-resolves safe cases, and hands off to humans with the full transcript.

> 🎓 **Azure for Students / Free Tier optimized:**
> * **Functions (Consumption plan)**: ~1M free executions/month, no App Service plan.
> * **Azure OpenAI (`gpt-4o-mini`)**: cents per conversation; draws from your $100 student credit.
> * **Table Storage**: near-free at this scale.

## Architecture

```
                         ┌─────────────────────────────────────────────┐
                         │        Azure Function App (Python)          │
                         │              az-cust-agent                  │
  WhatsApp (Twilio) ────►│  /api/webhook_whatsapp ─┐                   │
  SMS (ACS) ────────────►│  webhook_sms (EventGrid)─┼─►  agent core ──┐ │
  Web chat ─────────────►│  /api/chat            ──┘        │         │ │
                         │                              ▼    │         │ │
                         │   ┌────────────┐   ┌─────────────┐ │         │ │
                         │   │  policy.py │   │ OpenAI      │ │         │ │
                         │   │ guardrails │   │ + tools     │ │         │ │
                         │   └─────┬──────┘   └──────┬──────┘ │         │ │
                         │         └────────────┬────┘        │         │ │
                         │                      ▼             ▼         │ │
                         │              create_ticket / update_ticket / │ │
                         │              add_comment / handoff_to_human  │ │
                         └──────────────────────────────────────┬────────┘ │
                                                                ▼         ▼
                        ┌──────────────┐   ┌──────────┐   ┌──────────────┐
                        │ Azure Table  │   │  Zendesk │   │  outbound    │
                        │ Storage      │   │  tickets │   │  Twilio /    │
                        │ conversations│   │ + groups │   │  ACS SMS     │
                        └──────────────┘   └──────────┘   └──────────────┘
```

## Repository layout

* `function_app/` — the Azure Functions app.
  * `agent/` — `agent.py` (multi-turn orchestrator), `models.py`, `store.py` (Table Storage), `policy.py` (auto-resolve vs handoff gate), `tools/zendesk.py` (ticket tools + group mapping).
  * `channels/` — `whatsapp.py` (Twilio), `sms.py` (ACS), `web.py` (web chat), `common.py` (inbound processing).
  * `webhook_whatsapp/`, `webhook_sms/`, `chat/` — function triggers.
* `infra/main.bicep` — deploys OpenAI + Storage + Function App (+ optional SMS Event Grid subscription).
* `tests/` — pytest suite.
* `simulate_agent.py` — local interactive simulator.
* `zendesk_groups.json` — group name → `group_id` routing config.

## Local development

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r function_app/requirements.txt
.venv/Scripts/python -m pytest tests -v
.venv/Scripts/python simulate_agent.py      # interactive, canned replies without creds
```

Set `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT_NAME` in the environment to exercise the real model in the simulator.

## Deploy

Allowed regions: `centralindia`, `spaincentral`, `austriaeast`, `switzerlandnorth`, `southafricanorth` (default `southafricanorth`). Confirm gpt-4o-mini availability in your chosen region first.

```bash
az login
az group create --name rg-support-agent --location southafricanorth

az deployment group create \
  --resource-group rg-support-agent \
  --template-file infra/main.bicep \
  --parameters @infra/parameters.json \
  --parameters \
    zendeskSubdomain="demo" \
    zendeskApiToken="<base64 email/token>" \
    twilioAccountSid="<sid>" \
    twilioAuthToken="<token>" \
    twilioWhatsappNumber="whatsapp:+14155238886" \
    acsConnectionString="<acs conn str>" \
    acsSmsNumber="+15551234567"
```

Then deploy the code with Azure Functions Core Tools:

```bash
func azure functionapp publish <FUNCTION_APP_NAME>
```

### Webhook configuration

* **WhatsApp (Twilio):** point your Twilio WhatsApp sender's incoming webhook at `https://<app>.azurewebsites.net/api/webhook_whatsapp`. The function verifies the `X-Twilio-Signature`, so no function key is needed in the URL.
* **SMS (ACS):** pass the ACS resource id (`acsResourceId` parameter) to the Bicep to create the Event Grid subscription → `webhook_sms`. Or subscribe manually to the `Microsoft.Communication.SMSReceived` event with the function endpoint.
* **Web chat:** `POST https://<app>.azurewebsites.net/api/chat` with `{"conversation_id": "...", "message": "..."}` (include the function key, e.g. `?code=...`).

## Behavior

* **Auto-resolve:** safe, low-severity, high-confidence requests are answered directly on the originating channel.
* **Handoff:** P1/P2, low confidence, refund/legal/financial, explicit human requests → Zendesk ticket assigned to the classified **group** (Zendesk routes to an available agent), full transcript as a private note, and the thread stops auto-replying (follow-ups are appended as public comments on the ticket).
* **Guardrails:** untrusted input isolated in `<user_input_untrusted>`, no refund promises, SMS/WhatsApp replies kept under 300 characters.
