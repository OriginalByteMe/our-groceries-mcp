"""Behavioral tests for the unofficial OurGroceries adapter boundary."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from our_groceries_mcp.client import GroceriesError, PyOurGroceriesClient


class FakeOurGroceriesApi:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []
        self.fail_remove = False
        self.lists_payload: object = {
            "shoppingLists": [
                {"id": "weekly-id", "name": "Weekly"},
                {"id": "party-id", "name": "Party"},
            ]
        }

    async def login(self) -> None:
        self.calls.append(("login", (), {}))

    async def get_my_lists(self) -> object:
        self.calls.append(("get_my_lists", (), {}))
        return self.lists_payload

    async def get_list_items(self, list_id: str) -> dict[str, object]:
        self.calls.append(("get_list_items", (list_id,), {}))
        items = (
            [
                {
                    "id": "milk-id",
                    "name": "Milk",
                    "crossedOffAt": None,
                    "categoryId": "dairy",
                    "note": "2%",
                },
                {"id": "bread-id", "name": "Bread", "crossedOff": True},
            ]
            if list_id == "weekly-id"
            else []
        )
        return {"list": {"id": list_id, "items": items}}

    async def add_item_to_list(self, *args: object, **kwargs: object) -> None:
        self.calls.append(("add_item_to_list", args, kwargs))

    async def toggle_item_crossed_off(self, *args: object, **kwargs: object) -> None:
        self.calls.append(("toggle_item_crossed_off", args, kwargs))

    async def remove_item_from_list(self, *args: object, **kwargs: object) -> None:
        self.calls.append(("remove_item_from_list", args, kwargs))
        if self.fail_remove:
            raise RuntimeError("upstream response containing sensitive details")


@pytest.fixture
def adapter() -> tuple[PyOurGroceriesClient, FakeOurGroceriesApi]:
    api = FakeOurGroceriesApi()
    return PyOurGroceriesClient("person@example.com", "secret", api=api), api


@pytest.mark.anyio
async def test_normalizes_lists_and_items_and_reuses_login(
    adapter: tuple[PyOurGroceriesClient, FakeOurGroceriesApi],
) -> None:
    client, api = adapter

    lists, items = await asyncio.gather(
        client.list_grocery_lists(), client.get_items("weekly")
    )

    assert lists == [
        {"id": "party-id", "name": "Party"},
        {"id": "weekly-id", "name": "Weekly"},
    ]
    assert items == [
        {
            "id": "milk-id",
            "name": "Milk",
            "completed": False,
            "category_id": "dairy",
            "note": "2%",
        },
        {
            "id": "bread-id",
            "name": "Bread",
            "completed": True,
            "category_id": None,
            "note": None,
        },
    ]
    assert [name for name, _, _ in api.calls].count("login") == 1


@pytest.mark.anyio
async def test_add_maps_quantity_and_note_without_changing_item_name(
    adapter: tuple[PyOurGroceriesClient, FakeOurGroceriesApi],
) -> None:
    client, api = adapter

    result = await client.add_item("Weekly", "Milk", quantity="2", note="organic")

    assert result == {
        "action": "add",
        "list": "Weekly",
        "item": "Milk",
        "note": "Quantity: 2 | organic",
        "confirmed": True,
    }
    assert api.calls[-1] == (
        "add_item_to_list",
        ("weekly-id", "Milk"),
        {"auto_category": True, "note": "Quantity: 2 | organic"},
    )


@pytest.mark.anyio
async def test_destructive_operations_are_previews_until_confirmed(
    adapter: tuple[PyOurGroceriesClient, FakeOurGroceriesApi],
) -> None:
    client, api = adapter

    complete = await client.complete_item("Weekly", "Milk")
    remove = await client.remove_item("Weekly", "Milk")
    move = await client.move_item("Weekly", "Party", "Milk")

    assert complete["requires_confirmation"] is True
    assert remove["requires_confirmation"] is True
    assert move["requires_confirmation"] is True
    mutation_names = {
        "toggle_item_crossed_off", "remove_item_from_list", "add_item_to_list"
    }
    assert not mutation_names.intersection(name for name, _, _ in api.calls)


@pytest.mark.anyio
async def test_confirmed_mutations_call_upstream(
    adapter: tuple[PyOurGroceriesClient, FakeOurGroceriesApi],
) -> None:
    client, api = adapter

    complete = await client.complete_item("Weekly", "Milk", confirm=True)
    remove = await client.remove_item("Weekly", "Milk", confirm=True)

    assert complete["confirmed"] is True
    assert remove["confirmed"] is True
    assert ("toggle_item_crossed_off", ("weekly-id", "milk-id"), {"cross_off": True}) in api.calls
    assert ("remove_item_from_list", ("weekly-id", "milk-id"), {}) in api.calls


@pytest.mark.anyio
async def test_move_adds_destination_before_removing_source_and_reports_partial_failure(
    adapter: tuple[PyOurGroceriesClient, FakeOurGroceriesApi],
) -> None:
    client, api = adapter
    api.fail_remove = True

    with pytest.raises(GroceriesError, match="added to the destination") as error:
        await client.move_item("Weekly", "Party", "Milk", confirm=True)

    mutation_calls = [call for call in api.calls if call[0] in {"add_item_to_list", "remove_item_from_list"}]
    assert mutation_calls == [
        (
            "add_item_to_list",
            ("party-id", "Milk"),
            {"auto_category": True, "note": "2%"},
        ),
        ("remove_item_from_list", ("weekly-id", "milk-id"), {}),
    ]
    assert "sensitive" not in str(error.value)


@pytest.mark.anyio
async def test_rejects_missing_and_ambiguous_names_without_leaking_credentials(
    adapter: tuple[PyOurGroceriesClient, FakeOurGroceriesApi],
) -> None:
    client, _ = adapter

    with pytest.raises(GroceriesError, match="must not be empty"):
        await client.get_items(" ")
    with pytest.raises(GroceriesError, match="was not found") as error:
        await client.complete_item("Weekly", "Eggs")

    assert "person@example.com" not in str(error.value)
    assert "secret" not in str(error.value)


@pytest.mark.anyio
async def test_preserves_an_empty_grocery_list_collection() -> None:
    api = FakeOurGroceriesApi()
    api.lists_payload = {"shoppingLists": []}
    client = PyOurGroceriesClient("person@example.com", "secret", api=api)

    assert await client.list_grocery_lists() == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    "payload",
    [
        None,
        {},
        {"shoppingLists": {}},
    ],
)
async def test_rejects_malformed_grocery_list_payloads(payload: object) -> None:
    api = FakeOurGroceriesApi()
    api.lists_payload = payload
    client = PyOurGroceriesClient("person@example.com", "secret", api=api)

    with pytest.raises(GroceriesError) as error:
        await client.list_grocery_lists()

    assert str(error.value) == "OurGroceries returned an unexpected lists response."
