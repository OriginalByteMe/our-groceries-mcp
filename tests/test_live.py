"""Opt-in, read-only MCP integration coverage for configured accounts."""

from __future__ import annotations

import os

import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from our_groceries_mcp.server import build_server


pytestmark = pytest.mark.live


@pytest.mark.anyio
@pytest.mark.skipif(
    not all(
        os.environ.get(variable)
        for variable in ("OURGROCERIES_EMAIL", "OURGROCERIES_PASSWORD")
    ),
    reason="requires configured OurGroceries credentials",
)
async def test_list_grocery_lists_over_an_in_memory_mcp_session() -> None:
    """Use the default adapter only to perform one read-only list request."""

    server = build_server()
    async with create_connected_server_and_client_session(server) as client:
        result = await client.call_tool("list_grocery_lists", {})

    if result.isError:
        pytest.fail("list_grocery_lists returned an error")
    structured_content = result.structuredContent
    if not isinstance(structured_content, dict) or not isinstance(
        structured_content.get("result"), list
    ):
        pytest.fail("list_grocery_lists did not return a structured list")
