---
name: ai-cloudscraper-mcp
description: MCP integration skill for making HTTP requests, fetching pages in batches, and managing session cookies through the ai-cloudscraper-mcp server in any MCP-compatible AI agent (OpenCode, Claude Desktop, Cursor, Continue.dev).
version: 1.1.0
author: Zied Boughdir
email: zinzied@gmail.com
license: MIT
repository: https://github.com/ZICKOr/ai-cloudscraper-mcp
homepage: https://github.com/ZICKOr/ai-cloudscraper-mcp
tags:
  - mcp
  - model-context-protocol
  - http-client
  - web-scraping
  - cookies
  - session-management
  - ai-agent
  - api-integration
---

# ai-cloudscraper-mcp

> MCP integration skill for HTTP requests and session management in any MCP-compatible agent (OpenCode, Claude Desktop, Cursor, Continue.dev).

## When to use this skill

Use this skill when a task needs an MCP agent to:

- Fetch an HTTP endpoint and read its status, headers, and body.
- Fetch several URLs concurrently.
- Reuse session cookies across multiple requests.
- Check request metrics for the current session.

The tools are exposed by the configured `ai-cloudscraper-mcp` MCP server.

## Available tools

| Tool | Purpose |
|------|---------|
| `scrape` | Send an HTTP request (`GET`, `POST`, `PUT`, `DELETE`, `PATCH`, `HEAD`, `OPTIONS`) with optional headers, query parameters, body data, cookies, proxy, timeout, and TLS verification settings. Returns status code, headers, and response text. |
| `scrape_async` | Async variant of `scrape` for concurrent requests. |
| `batch_scrape` | Fetch multiple URLs concurrently with a configurable concurrency limit. |
| `get_cookies` | Read stored cookies for a domain. |
| `set_cookies` | Load cookies for a domain to continue an existing session. |
| `clear_cookies` | Remove stored cookies for a domain, or clear all stored cookies. |
| `get_metrics` | Return request count and session duration. |

The server may expose additional utility tools; call `tools/list` in your MCP client to see the current tool set.

## Usage examples

### Fetch a single page

```json
{
  "tool": "scrape",
  "arguments": {
    "url": "https://example.com/page",
    "method": "GET",
    "headers": { "Accept-Language": "en-US" },
    "timeout": 30
  }
}
```

### Fetch multiple URLs

```json
{
  "tool": "batch_scrape",
  "arguments": {
    "urls": [
      "https://example.com/a",
      "https://example.com/b"
    ],
    "max_concurrent": 2,
    "timeout": 30
  }
}
```

### Reuse a session cookie

```json
{
  "tool": "set_cookies",
  "arguments": {
    "domain": "example.com",
    "cookies": { "session": "<value>" }
  }
}
```

Then call `scrape` for that domain, and read the stored session with `get_cookies`.

### Check session metrics

```json
{
  "tool": "get_metrics",
  "arguments": {}
}
```

## Requirements

- An MCP-compatible agent.
- The `ai-cloudscraper-mcp` server must already be installed and configured in your MCP client. This skill does not install, download, or modify software.

## Responsible use

Use the tools only on endpoints you own or are authorized to access. Follow the target service's terms of service and `robots.txt`, and comply with applicable law and the service's usage policies.

## Links

- **Repository**: https://github.com/ZICKOr/ai-cloudscraper-mcp
- **Issues**: https://github.com/ZICKOr/ai-cloudscraper-mcp/issues
