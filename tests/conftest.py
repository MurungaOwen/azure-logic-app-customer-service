import pytest


@pytest.fixture(autouse=True)
def _agent_env(monkeypatch):
    for key in (
        "TABLE_STORAGE_CONNECTION_STRING",
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_API_KEY",
        "AZURE_OPENAI_DEPLOYMENT_NAME",
        "ZENDESK_SUBDOMAIN",
        "ZENDESK_API_TOKEN",
        "TWILIO_ACCOUNT_SID",
        "TWILIO_AUTH_TOKEN",
        "TWILIO_WHATSAPP_NUMBER",
        "ACS_CONNECTION_STRING",
        "ACS_SMS_NUMBER",
    ):
        monkeypatch.setenv(key, "test")
