"""Protocol-level tests for the OurGroceries MCP tool surface."""

from __future__ import annotations

from typing import Any

import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from our_groceries_mcp.server import build_server


class FakeGroceriesClient:
    """In-memory adapter used to prove MCP wiring without network access."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    async def list_grocery_lists(self) -> list[dict[str, object]]:
        self.calls.append(("list_grocery_lists", (), {}))
        return [{"id": "weekly", "name": "Weekly"}]

    async def get_items(self, list_name: str) -> list[dict[str, object]]:
        self.calls.append(("get_items", (list_name,), {}))
        return [{"id": "milk", "name": "Milk", "completed": False}]

    async def add_item(
        self,
        list_name: str,
        item: str,
        quantity: str | None = None,
        note: str | None = None,
    ) -> dict[str, object]:
        self.calls.append(
            (
                "add_item",
                (list_name, item),
                {"quantity": quantity, "note": note},
            )
        )
        return {"action": "add", "list": list_name, "item": item, "confirmed": True}

    async def complete_item(
        self,
        list_name: str,
        item: str,
        confirm: bool = False,
    ) -> dict[str, object]:
        self.calls.append(("complete_item", (list_name, item), {"confirm": confirm}))
        return {"action": "complete", "list": list_name, "item": item, "confirmed": confirm}

    async def remove_item(
        self,
        list_name: str,
        item: str,
        confirm: bool = False,
    ) -> dict[str, object]:
        self.calls.append(("remove_item", (list_name, item), {"confirm": confirm}))
        return {"action": "remove", "list": list_name, "item": item, "confirmed": confirm}

    async def move_item(
        self,
        source_list: str,
        destination_list: str,
        item: str,
        confirm: bool = False,
    ) -> dict[str, object]:
        self.calls.append(
            (
                "move_item",
                (source_list, destination_list, item),
                {"confirm": confirm},
            )
        )
        return {
            "action": "move",
            "source_list": source_list,
            "destination_list": destination_list,
            "item": item,
            "confirmed": confirm,
        }


@pytest.mark.anyio
async def test_in_memory_client_exposes_and_calls_only_grocery_tools() -> None:
    """A real MCP handshake exposes structured adapter results without a network call."""

    fake_client = FakeGroceriesClient()
    server = build_server(fake_client)

    async with create_connected_server_and_client_session(server) as client:
        tools_result = await client.list_tools()
        tools = {tool.name: tool for tool in tools_result.tools}

        assert set(tools) == {
            "list_grocery_lists",
            "get_items",
            "add_item",
            "complete_item",
            "remove_item",
            "move_item",
        }
        assert tools["get_items"].annotations is not None
        assert tools["get_items"].annotations.read_only_hint is True
        assert tools["get_items"].annotations.idempotent_hint is True
        assert tools["remove_item"].annotations is not None
        assert tools["remove_item"].annotations.destructive_hint is True

        items_result = await client.call_tool("get_items", {"list_name": "Weekly"})
        preview_result = await client.call_tool(
            "remove_item",
            {"list_name": "Weekly", "item": "Milk"},
        )

    assert items_result.isError is False
    assert items_result.structuredContent == {
        "result": [{"id": "milk", "name": "Milk", "completed": False}]
    }
    assert preview_result.isError is False
    assert preview_result.structuredContent == {
        "action": "remove",
        "list": "Weekly",
        "item": "Milk",
        "confirmed": False,
    }
    assert fake_client.calls == [
        ("get_items", ("Weekly",), {}),
        ("remove_item", ("Weekly", "Milk"), {"confirm": False}),
    ]
