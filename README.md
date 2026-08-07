# Azure Logic App - AI Customer Service & Zendesk Triage System (Student & Free Tier Optimized)

An automated serverless customer complaint triage pipeline built with **Azure Logic Apps (Consumption)**, **Azure OpenAI (GPT-4o-Mini)**, and **Zendesk API**.

> 🎓 **Azure for Students & Free Tier Optimized**:
> * **Logic App (Consumption)**: **$0/month base cost** (Includes 4,000 free action executions every month).
> * **Azure OpenAI (`gpt-4o-mini`)**: Costs less than $0.0001 per complaint triage execution (draws directly from your $100 student credit without expiring it).
> * **No App Service Plan**: Removed paid server farms (`WS1`), ensuring zero recurring monthly fees when idle.

---

## 🌟 Security & Intelligence Architecture

```
[ Customer Webhook / App (WhatsApp / SMS / Web / Email) ] 
          │
          ▼
[ Azure Logic App (Consumption Trigger - $0/mo Base) ]
          │
          ▼
[ Azure OpenAI GPT-4o-Mini Security Engine ]
  ├─► Security Guardrails: Prompt Injection Defense via XML Tags
  ├─► Financial/Legal Policy Checks (No Cash Refund Promises)
  ├─► Severity (P1-P4), Skill Tagging, & Confidence Scoring
  └─► HITL Flag Evaluation (hitl_required: true/false)
          │
          ├──► If HITL Required (P1/P2, Legal/Financial, Anger, or Confidence < 0.85):
          │       └─► Create Zendesk Ticket with Private Internal Note Draft + 'hitl_review_pending' Tag
          │
          └──► If Low Severity & Safe (P4 Calm Inquiry):
                  └─► Create Zendesk Ticket with Auto-Reply Public Comment
```

---

## 📁 Repository Structure

* [`main.bicep`](file:///C:/Users/hp/Desktop/projects/az-apps/main.bicep): Bicep template provisioning Azure OpenAI Service (`gpt-4o-mini`) and Logic App (Consumption $0 base cost).
* [`workflows/complaint-triage/workflow.json`](file:///C:/Users/hp/Desktop/projects/az-apps/workflows/complaint-triage/workflow.json): Azure Logic App workflow definition featuring XML prompt guardrails, HITL conditional branching, Zendesk team mapping, and WhatsApp/SMS/Email response switches.
* [`zendesk_groups.json`](file:///C:/Users/hp/Desktop/projects/az-apps/zendesk_groups.json): Zendesk Team Group ID & Skill Tag configuration.
* [`sample_payload.json`](file:///C:/Users/hp/Desktop/projects/az-apps/sample_payload.json): Test JSON payload for WhatsApp complaint triage.
* [`test-webhook.ps1`](file:///C:/Users/hp/Desktop/projects/az-apps/test-webhook.ps1): PowerShell script for testing WhatsApp, SMS, and Email webhook scenarios.

---

## 🚀 Deployment Instructions (Azure for Students)

### 1. Deploy Infrastructure using Azure CLI

```bash
# Set variables
RESOURCE_GROUP="rg-customer-service-student"
LOCATION="eastus"

# Create Resource Group
az group create --name $RESOURCE_GROUP --location $LOCATION

# Deploy Bicep template (Free Tier / Consumption)
az deployment group create \
  --resource-group $RESOURCE_GROUP \
  --template-file main.bicep \
  --parameters \
    zendeskSubdomain="demo" \
    zendeskApiToken=""
```

---

## 🧪 Cost-Free Testing with PowerShell

```powershell
# Run the test script against your deployed Consumption Logic App URL
.\test-webhook.ps1 -WebhookUrl "<YOUR_LOGIC_APP_HTTP_TRIGGER_URL>" -TestCase "WhatsApp_P1"
```