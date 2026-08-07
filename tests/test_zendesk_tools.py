import json

from function_app.agent.tools.zendesk import ZendeskClient, load_group_map, group_id_for


def fake_post(url, headers=None, json=None, timeout=None, **kw):
    return _FakeResp({"ticket": {"id": 42, "url": "https://x.zendesk.com/agent/tickets/42"}})


def fake_put(url, headers=None, json=None, timeout=None, **kw):
    return _FakeResp({"ticket": {"id": 42}})


class _FakeResp:
    def __init__(self, payload):
        self._payload = payload
        self.status_code = 200

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


def test_create_ticket(monkeypatch):
    monkeypatch.setattr("requests.post", fake_post)
    c = ZendeskClient(subdomain="demo", api_token="dGVzdA==")
    out = c.create_ticket(subject="S", description="D", group_id=360001111111)
    assert out["id"] == 42
    assert out["url"].endswith("/42")


def test_update_ticket(monkeypatch):
    monkeypatch.setattr("requests.put", fake_put)
    c = ZendeskClient(subdomain="demo", api_token="dGVzdA==")
    assert c.update_ticket(42, status="solved")["id"] == 42


def test_group_mapping():
    m = load_group_map("function_app/zendesk_groups.json")
    assert group_id_for(m, "Billing Escalations") == 360002222222
    assert group_id_for(m, "Nope") is None


def test_tools_schema_present():
    from function_app.agent.tools.zendesk import ZENDESK_TOOLS
    names = {t["function"]["name"] for t in ZENDESK_TOOLS}
    assert {"create_ticket", "update_ticket", "add_comment", "handoff_to_human"} <= names
