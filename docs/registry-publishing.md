# Publishing the companion skill and MCP Registry metadata

> **Status as of 2026-07-27:** this repository contains a future `server.json` manifest only. No PyPI release, Vercel Skills publication, or MCP Registry submission is made by this task.

This project has two distinct distribution surfaces. They must not be conflated.

| Surface | What it distributes | What it does not do |
| --- | --- | --- |
| [Vercel Skills](https://github.com/vercel-labs/skills) | The companion agent instruction skill, `skills/our-groceries-mcp/SKILL.md`, from a GitHub source. | It does not publish an MCP Registry listing or register/configure an MCP transport. |
| [Official MCP Registry](https://github.com/modelcontextprotocol/registry) | `server.json` metadata that points clients at a separately published package. | It does not host the Python package or create a hosted HTTP service. |

## Install the companion skill with Vercel Skills

After `https://github.com/OriginalByteMe/our-groceries-mcp` exists as a **public** GitHub repository, install the skill from the repository:

```bash
npx skills add https://github.com/OriginalByteMe/our-groceries-mcp \
  --skill our-groceries-mcp
```

The Vercel CLI documents GitHub repository URLs as a supported source format and discovers `SKILL.md` files under `skills/`. Its documented behavior is to install selected skill files into coding-agent skill directories. This is an instruction-skill installation only: it neither submits `server.json` to the MCP Registry nor makes the server's `stdio` transport available as a remote endpoint.

## Registry manifest

[`../server.json`](../server.json) is deliberately a local-package declaration:

- The schema is pinned to the current official URL: `https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json`.
- The registry name is `io.github.OriginalByteMe/our-groceries-mcp` and the repository is `https://github.com/OriginalByteMe/our-groceries-mcp`.
- It declares `our-groceries-mcp` version `0.1.0` from the official PyPI index, with the `uvx` runtime hint and a `stdio` transport.
- `OURGROCERIES_EMAIL` and `OURGROCERIES_PASSWORD` are required secrets. Do not put either value in `server.json`, source control, issue text, or a command line.
- It intentionally contains no `remotes` entry because there is no publicly hosted endpoint.

## Prerequisites and blockers

Complete these prerequisites in order before attempting official MCP Registry publication:

1. **Make the canonical GitHub repository public.** The repository at `https://github.com/OriginalByteMe/our-groceries-mcp` must exist publicly before the GitHub source form above can install the companion skill and before the manifest's repository URL is useful to users.
2. **Add the PyPI ownership marker before releasing.** The README packaged as the PyPI project description must contain this exact, boundary-terminated marker (an HTML comment is supported):

   ```markdown
   <!-- mcp-name: io.github.OriginalByteMe/our-groceries-mcp -->
   ```

   The MCP Registry checks this marker in the PyPI package README, and the value must exactly match `server.json`'s `name`. The marker is present in the repository README.
3. **Publish `our-groceries-mcp` version `0.1.0` to public PyPI.** The official registry stores metadata rather than artifacts, so the exact package version must already be publicly available at `https://pypi.org/project/our-groceries-mcp/` before registry publication. Do not submit this manifest until that release and its README marker are visible on PyPI.
4. **Keep all identifiers aligned.** The package version, `server.json` version, package identifier, ownership marker, GitHub-authenticated namespace, and repository URL must remain the values shown above.

## Validate and publish the MCP Registry metadata

The commands below are intentionally documented for a later release operator. **Do not run them as part of this task.**

1. Install the official publisher CLI (the official CLI reference documents this Homebrew method), then inspect its help:

   ```bash
   brew install mcp-publisher
   mcp-publisher --help
   ```

2. Validate the checked-in manifest before logging in or publishing:

   ```bash
   mcp-publisher validate server.json
   ```

   `validate` checks JSON syntax, schema compliance, and semantic rules without publishing. A successful local validation does not replace the registry's server-side package-ownership and namespace checks.

3. After the public GitHub repository and PyPI `0.1.0` prerequisites are complete, authenticate as the GitHub account that controls the `OriginalByteMe` namespace:

   ```bash
   mcp-publisher login github
   ```

4. Publish the exact manifest:

   ```bash
   mcp-publisher publish server.json
   ```

   The publisher validates the manifest, and the official registry then verifies PyPI package ownership and GitHub namespace authorization before accepting it.

5. Confirm the registry entry only after a successful publish:

   ```bash
   curl "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.OriginalByteMe/our-groceries-mcp"
   ```

No registry submission is made by this repository change.

## Future hosted HTTP transport

This manifest advertises only a local `stdio` package launch. A future Streamable HTTP deployment is a separate product operation: it needs a real hosted HTTPS endpoint and an application-authentication design before a `remotes` entry can be added.

Do **not** expose an unauthenticated Streamable HTTP server directly to the public Internet. Streamable HTTP provides no built-in application authentication for this deployment. Put any future remote service behind a trusted, authenticated tunnel or reverse proxy, and publish the remote endpoint only after that protection and the hosted service are operating.

## Official primary sources

- Vercel Skills: [README — source formats](https://github.com/vercel-labs/skills#source-formats) and [README — skill discovery](https://github.com/vercel-labs/skills#skill-discovery).
- MCP Registry: [publishing quickstart](https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/quickstart.mdx).
- MCP Registry: [generic `server.json` format](https://github.com/modelcontextprotocol/registry/blob/main/docs/reference/server-json/generic-server-json.md), [current schema](https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json), and [official registry requirements](https://github.com/modelcontextprotocol/registry/blob/main/docs/reference/server-json/official-registry-requirements.md).
- MCP Registry: [PyPI package type and ownership marker](https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/package-types.mdx#pypi-packages).
- MCP Registry: [publisher CLI command reference](https://github.com/modelcontextprotocol/registry/blob/main/docs/reference/cli/commands.md).
