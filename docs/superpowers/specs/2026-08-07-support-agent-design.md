# Support Agent — Design Spec

**Date:** 2026-08-07
**Status:** Approved (in review)
**Product area:** az-apps — customer-facing conversational AI support agent

## 1. Purpose

Replace the current single-shot complaint triage pipeline (Azure Logic App → OpenAI classification → Zendesk ticket) with a **multi-turn, customer-facing AI support agent** that holds real conversations across WhatsApp, SMS, and web chat. The agent answers questions, triages issues, performs Zendesk ticket operations, auto-resolves safe cases, and hands off to a human with the full transcript when required.

## 2. Scope

### In scope (v1)
- Multi-turn conversation memory per customer thread.
- Channels: **WhatsApp (Twilio)**, **SMS (Azure Communication Services)**, **Web chat** (HTTP JSON endpoint).
- Agent capabilities:
  - Answer questions and triage issues.
  - Perform Zendesk ticket operations: create, update status, add public/private comments.
  - Auto-resolve safe cases by replying to the customer's channel.
  - Hand off to a human: create ticket assigned to the AI-classified Zendesk **group**, attach the full transcript as a private note, notify the customer, and stop auto-replying on that thread.
- Azure Functions (Python, Consumption plan) service.
- Conversation state in Azure Table Storage.
- Bicep deployment on the **Azure for Students / Free Tier** cost model, default region **South Africa North**.
- Local simulation + unit tests.

### Out of scope / deferred
- **Email channel** — deferred. Module design leaves room for a SendGrid Inbound Parse `/webhook/email` later.
- External data lookups (order/account state APIs) — agent works only from what the customer says plus the ticket ids it creates.
- Billing/account backend actions (credits, cancellations against a billing system) — refunds/cancellations are policy-gated to **handoff**, never executed.
- Real-time agent availability tracking — human assignment is **by group**, delegated to Zendesk routing.
- Live human availability roster / assignee assignment.

## 3. Architecture

```
                         ┌─────────────────────────────────────────────┐
                         │        Azure Function App (Python)          │
                         │              az-cust-agent                  │
  WhatsApp (Twilio) ────►│  /webhook/whatsapp ─┐                       │
  SMS (ACS) ────────────►│  /webhook/sms    ───┼─►  agent core  ─────┐ │
  Web chat ─────────────►│  /chat            ──┘        │            │ │
                         │                              ▼            │ │
                         │   ┌────────────┐   ┌───────────────────┐  │ │
                         │   │  policy.py │   │ OpenAI gpt-4o-mini│  │ │
                         │   │ guardrails │   │ + function calling│  │ │
                         │   └─────┬──────┘   └─────────┬─────────┘  │ │
                         │         ▼                    ▲            │ │
                         │   ┌──────────────────────────┘            │ │
                         │   ▼                                       │ │
                         │   tools: create_ticket / update_ticket /  │ │
                         │   add_comment / handoff_to_human ─────┐   │ │
                         └───────────────────────────────────────┼───┘ │
                                                                 ▼     ▼
                          ┌──────────────┐   ┌──────────┐   ┌──────────────┐
                          │ Azure Table  │   │  Zendesk │   │  channel     │
                          │ Storage      │   │  (ticket │   │  outbound    │
                          │ conversation │   │   ops +  │   │  Twilio /    │
                          │  history     │   │  groups  │   │  ACS         │
                          └──────────────┘   └──────────┘   └──────────────┘
```

### Components
- **Function App (Consumption, Python)** — single deployable; all channel webhooks are HTTP triggers.
- **agent core (`agent/agent.py`)** — multi-turn orchestrator. Only module the channels talk to.
- **policy (`agent/policy.py`)** — hard guardrail gate on top of model output (handoff vs auto-resolve).
- **tools (`agent/tools/zendesk.py`)** — function-calling tools for Zendesk ticket ops and handoff.
- **store (`agent/store.py`)** — Azure Table Storage client for conversation state.
- **channels (`channels/`)** — per-channel inbound parsing + outbound send; normalizes to `(channel, identifier, text, meta)` and renders replies.

Each module has one job and a well-defined interface; no channel logic lives in the agent core.

## 4. Message lifecycle (one turn)

1. Channel provider POSTs to the matching webhook (`/webhook/whatsapp`, `/webhook/sms`, `/chat`).
2. Channel handler validates the request (Twilio signature / function key) and parses `(channel, identifier, text, meta)`.
3. `store.py` loads or creates the conversation record keyed by `channel:identifier`.
4. User message is appended to history.
5. Agent loop: call OpenAI (system prompt + trimmed history, `tools` enabled). If tool calls requested, execute them, append results, call again — up to 5 iterations — until a plain reply is produced.
6. **Policy gate** on the reply:
   - **Auto-resolve** → send reply via the channel, save history.
   - **Handoff** → create/update Zendesk ticket assigned to classified group, transcript as private note, notify customer a human will follow up, mark conversation `handed_off`, stop auto-replying.
7. Return `200` to the provider (prevents retry storms).

## 5. Conversation state model (Azure Table Storage)

Table `conversations`, one entity per customer thread.

| Field | Type | Notes |
|---|---|---|
| PartitionKey | string | channel: `whatsapp` / `sms` / `web` (future: `email`) |
| RowKey | string | channel identifier, e.g. `+254712345678`, web session id |
| customer_name | string | from first message, if available |
| email | string | optional |
| customer_tier | string | default `Standard` |
| status | string | `active` / `handed_off` / `resolved` |
| zendesk_ticket_id | string | set once a ticket exists |
| history | string (JSON) | array of `{role, content, ts}`, capped to last ~20 messages |
| created_at / updated_at | datetime | for idle-timeout logic |

History is trimmed to a token budget (~4k window) before each call.

## 6. Agent core and tools

`agent/agent.py` orchestration:
- Load/trim history → append user message → OpenAI call with tools → run tool(s) → repeat (max 5) → final reply → policy gate → persist.
- `temperature: 0.1` for consistency.
- Untrusted customer input wrapped in `<user_input_untrusted>` tags; system prompt enforces no refund promises and channel-appropriate reply length (short for SMS/WhatsApp).

Function-calling tools (`agent/tools/zendesk.py`):
| Tool | Arguments | Behavior |
|---|---|---|
| `create_ticket` | subject, description, priority, type, target_group | Creates Zendesk ticket, returns id/url |
| `update_ticket` | ticket_id, status | Changes status (open / pending / solved) |
| `add_comment` | ticket_id, body, public | Adds public comment or internal note |
| `handoff_to_human` | reason, target_group | Runs handoff flow, returns confirmation |

No lookup/search tools in v1.

## 7. Policy gate and human handoff

Handoff is triggered by any of:
- AI `hitl_required` flag.
- Severity P1/P2.
- Confidence < 0.85.
- Customer explicitly asks for a human.
- Refund / legal / financial keywords (never auto-issued; always human).

Handoff behavior:
1. Create Zendesk ticket with subject `[P{severity}] [channel] {subject}`.
2. Assign `group_id` from `zendesk_groups.json` matching the AI-classified `target_group_name`; Zendesk routes to an available agent.
3. Add private note containing the **full transcript** + `hitl_review_pending` tag.
4. Reply to customer: a human will follow up shortly.
5. Conversation status → `handed_off`; subsequent messages in that thread are logged but **not** auto-answered (pushed to the ticket via public comment instead).

Safe cases (low severity, high confidence, no policy trigger) → **auto-resolve** reply on the originating channel.

## 8. Channels

| Channel | Inbound | Outbound | Notes |
|---|---|---|---|
| WhatsApp | Twilio webhook → `/webhook/whatsapp` | Twilio Messages API | Verify `X-Twilio-Signature`; dedupe by `MessageSid` |
| SMS | ACS webhook → `/webhook/sms` | ACS SMS API | Auth via function key in webhook URL; dedupe by message id |
| Web chat | `POST /chat` JSON `{conversation_id, message}` | JSON response | Session id = conversation_id |
| Email | deferred | ACS Email (future) | SendGrid Inbound Parse planned |

## 9. Deployment (Bicep)

Target folder layout (git history retained, Logic App artifacts removed):

```
az-apps/
  function_app/
    agent/
      __init__.py  agent.py  policy.py  store.py
      tools/zendesk.py
      models.py
    channels/
      whatsapp.py  sms.py  web.py  common.py
    webhook_whatsapp/
    webhook_sms/
    chat/
    requirements.txt
    host.json
    local.settings.json
  infra/main.bicep
  zendesk_groups.json
  tests/  (pytest)
  simulate_agent.py
  README.md
```

`infra/main.bicep`:
- **Azure OpenAI** (gpt-4o-mini) — reuse existing provisioning.
- **Storage Account** — Table Storage for conversations.
- **Function App** (Consumption plan, Python 3.x) with app settings: `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT_NAME`, `ZENDESK_SUBDOMAIN`, `ZENDESK_API_TOKEN`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_NUMBER`, `ACS_CONNECTION_STRING`, `ACS_SMS_NUMBER`, `CONVERSATIONS_TABLE_NAME`.
- **Allowed regions** (Azure for Students free tier): `centralindia`, `spaincentral`, `austriaeast`, `switzerlandnorth`, `southafricanorth`. `location` param defaults to **South Africa North**. **Caveat:** gpt-4o-mini may not be available in every listed region — deploy OpenAI in the first allowed region that offers it (checked pre-deploy via `az cognitiveservices account list-usage` or the availability list); storage/functions can stay in a different allowed region if needed. Deployment notes call this out.

Cost model (student tier): Functions Consumption (~1M free exec/month), Storage (~free tier), gpt-4o-mini pay-as-you-go — no paid App Service plan.

## 10. Error handling and security

- **Idempotency:** dedupe inbound by provider message id (`MessageSid`, ACS message id) to survive provider retries.
- **Failure fallback:** if OpenAI/Zendesk fails mid-turn → canned "we've logged your issue" reply + create ticket for human review. Never silently drop a customer.
- **History cap + idle timeout:** trim old messages; conversations idle > M days flagged/closed.
- **Secrets:** all keys in app settings; nothing hardcoded; `local.settings.json` git-ignored.
- **Auth:** Twilio signature verification; function keys on SMS/web endpoints; Zendesk basic auth from app settings.
- **Prompt safety:** `<user_input_untrusted>` isolation + `policy.py` as hard gate.

## 11. Testing

- `pytest` unit tests: `policy.py`, `store.py`, Zendesk tools (mocked API), agent loop (mocked OpenAI).
- `simulate_agent.py` local simulator (mirrors current `simulate_triage.py` pattern).
- Per-channel webhook test script.
- Live end-to-end after deploy: one WhatsApp auto-resolve, one WhatsApp handoff, one SMS, one web-chat session.

## 12. Non-goals (v1)

- No email channel, no external lookups, no billing actions, no availability roster, no search tools, no agent web UI for humans (Zendesk is the human workspace).
