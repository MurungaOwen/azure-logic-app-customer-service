from function_app.agent.models import Conversation
from function_app.agent.store import ConversationStore


class FakeTable:
    def __init__(self):
        self.data = {}

    def get_entity(self, partition_key, row_key):
        if (partition_key, row_key) not in self.data:
            raise KeyError("not found")
        return dict(self.data[(partition_key, row_key)])

    def upsert_entity(self, entity):
        self.data[(entity["PartitionKey"], entity["RowKey"])] = entity


class FakeClient:
    def __init__(self):
        self.tables = {}

    def get_table_client(self, name):
        return self.tables.setdefault(name, FakeTable())

    def create_table(self, name):
        self.tables.setdefault(name, FakeTable())


def test_save_and_get_roundtrip(monkeypatch):
    client = FakeClient()
    monkeypatch.setattr("function_app.agent.store.TableServiceClient.from_connection_string", lambda cs: client)
    store = ConversationStore(conn_str="x", table_name="conversations")
    store.ensure_table()
    conv = Conversation(channel="whatsapp", identifier="+123", history=[{"role": "user", "content": "hi"}], status="active")
    store.save(conv)
    got = store.get("whatsapp", "+123")
    assert got is not None
    assert got.history == [{"role": "user", "content": "hi"}]
    assert got.status == "active"


def test_get_missing_returns_none(monkeypatch):
    client = FakeClient()
    monkeypatch.setattr("function_app.agent.store.TableServiceClient.from_connection_string", lambda cs: client)
    store = ConversationStore(conn_str="x", table_name="conversations")
    assert store.get("whatsapp", "nope") is None
