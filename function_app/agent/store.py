from __future__ import annotations

import datetime

from azure.data.tables import TableServiceClient

from function_app.agent.models import Conversation


class ConversationStore:
    def __init__(self, conn_str: str, table_name: str = "conversations"):
        self.conn_str = conn_str
        self.table_name = table_name
        self._client = None
        self._table = None

    def ensure_table(self) -> None:
        svc = TableServiceClient.from_connection_string(self.conn_str)
        svc.create_table(self.table_name)
        self._client = svc.get_table_client(self.table_name)

    def _get_table(self):
        if self._table is None:
            svc = TableServiceClient.from_connection_string(self.conn_str)
            self._table = svc.get_table_client(self.table_name)
        return self._table

    def get(self, channel: str, identifier: str) -> Conversation | None:
        try:
            entity = self._get_table().get_entity(partition_key=channel, row_key=identifier)
        except Exception:
            return None
        return Conversation(
            channel=entity.get("PartitionKey", channel),
            identifier=entity.get("RowKey", identifier),
            history=Conversation.load_history(entity.get("history", "[]"), channel=channel, identifier=identifier).history,
            status=entity.get("status", "active"),
            zendesk_ticket_id=entity.get("zendesk_ticket_id"),
            customer_name=entity.get("customer_name"),
            email=entity.get("email"),
            customer_tier=entity.get("customer_tier", "Standard"),
            last_message_id=entity.get("last_message_id"),
            created_at=entity.get("created_at", ""),
            updated_at=entity.get("updated_at", ""),
        )

    def save(self, conv: Conversation) -> None:
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        conv.updated_at = now
        if not conv.created_at:
            conv.created_at = now
        entity = {
            "PartitionKey": conv.channel,
            "RowKey": conv.identifier,
            "status": conv.status,
            "zendesk_ticket_id": conv.zendesk_ticket_id,
            "customer_name": conv.customer_name,
            "email": conv.email,
            "customer_tier": conv.customer_tier,
            "history": conv.history_json(),
            "last_message_id": conv.last_message_id,
            "created_at": conv.created_at,
            "updated_at": conv.updated_at,
        }
        self._get_table().upsert_entity(entity)
