---
name: our-groceries-mcp
description: Safely install, configure, and use the unofficial OurGroceries MCP server for reading and changing a user's grocery lists.
---

# OurGroceries MCP

Use this skill when a user wants an MCP client to access their OurGroceries lists. This integration is unofficial and can fail if the upstream service or unofficial client changes. Treat list contents and credentials as sensitive.

## Non-negotiable safety rules

- Never ask the user to paste credentials into chat, source control, logs, or shared MCP configuration. They must set `OURGROCERIES_EMAIL` and `OURGROCERIES_PASSWORD` locally.
- Prefer stdio. The Streamable HTTP endpoint has **no built-in application authentication**; direct internet exposure lets any reachable caller access the configured grocery account.
- For HTTP, bind to localhost or use an authenticated trusted tunnel/reverse proxy that authenticates requests before forwarding. Never expose `/mcp` directly.
- Do not disclose grocery-list contents unless the user asks for them.

## Install and configure

Install this guidance with:

```bash
npx skills add OriginalByteMe/our-groceries-mcp --skill our-groceries-mcp
```

For a local source installation:

```bash
git clone https://github.com/OriginalByteMe/our-groceries-mcp.git
cd our-groceries-mcp
cp .env.example .env
uv sync --locked
```

The user should edit `.env` locally with their account values and keep it uncommitted. The server does not load `.env` itself: pass the values through the MCP client `env` configuration or export them before launching the process.

Use this stdio server entry after replacing the absolute path and local placeholders:

```json
{
  "command": "uv",
  "args": [
    "run",
    "--directory",
    "/absolute/path/to/our-groceries-mcp",
    "--locked",
    "our-groceries-mcp"
  ],
  "env": {
    "OURGROCERIES_EMAIL": "",
    "OURGROCERIES_PASSWORD": ""
  }
}
```

For Streamable HTTP, launch with `--transport streamable-http --host 127.0.0.1 --port 8000` and connect to `http://127.0.0.1:8000/mcp`. Only place that endpoint behind an authenticated trusted tunnel or reverse proxy if remote access is required.

## Tool procedure

1. Use `list_grocery_lists` to discover list names and `get_items` to inspect one list. Both are read-only.
2. `add_item` writes immediately. Obtain explicit user approval before calling it.
3. For `complete_item`, `remove_item`, and `move_item`, call first with the default `confirm: false`; show the preview and wait for explicit approval before repeating with `confirm: true`.
4. Resolve names by case-insensitive exact match. If a list or item is ambiguous, ask the user to disambiguate rather than guessing.
5. Explain that `move_item` is non-atomic: it adds to the destination and then removes from the source. If removal fails, inspect both lists before retrying because the item may be in both.

The available tools are:

- `list_grocery_lists()`
- `get_items(list_name)`
- `add_item(list_name, item, quantity?, note?)`
- `complete_item(list_name, item, confirm?)`
- `remove_item(list_name, item, confirm?)`
- `move_item(source_list, destination_list, item, confirm?)`

If authentication or requests fail, do not fabricate success. Tell the user that credentials, network connectivity, or the unofficial upstream integration may need attention.