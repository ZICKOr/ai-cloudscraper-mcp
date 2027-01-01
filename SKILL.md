---
name: ai-cloudscraper-mcp
description: MCP Server exposing ai-cloudscraper Cloudflare bypass capabilities as 12 callable tools for any AI agent (OpenCode, Claude Desktop, Cursor, Continue, etc.). Features progressive trust building (warm_get), browser automation (Playwright/Parkour), TLS fingerprinting, anti-detection, ML optimization, and adaptive timing.
version: 1.0.0
author: Zied Boughdir
email: zinzied@gmail.com
license: MIT
repository: https://github.com/ZICKOr/ai-cloudscraper-mcp
homepage: https://github.com/ZICKOr/ai-cloudscraper-mcp
tags:
  - mcp
  - model-context-protocol
  - cloudflare
  - scraping
  - bypass
  - ai-agent
  - cloudscraper
  - turnstile
  - waf-bypass
  - browser-automation
  - playwright
  - parkour
  - tls-fingerprinting
  - anti-detection
  - ml-optimization
---

# ai-cloudscraper-mcp

> **MCP Server for Cloudflare Bypass** — Expose `ai-cloudscraper` as callable tools for any AI agent (OpenCode, Claude Desktop, Cursor, Continue, etc.)

## Why use this MCP?

AI agents normally fail on Cloudflare-protected pages: `curl` / `requests` returns a **403 / 503 "Just a moment..."** challenge instead of content. This MCP gives the agent tools to fetch the real page.

| Task | Without MCP | With MCP |
|------|-------------|----------|
| Fetch a CF-protected page | `curl` → 403/challenge, gives up | `scrape` → real content |
| IUAM / Turnstile / managed challenge | Cannot access | `warm_get` → builds trust, solves challenge |
| Many protected pages | Manual one-by-one | `batch_scrape` / `warm_batch_get` |
| Session cookies across calls | Re-auth each time | `get_cookies` / `set_cookies` / `clear_cookies` |
| Diagnose a blocked request | Guesswork | `detect_challenge` → challenge type |

Why MCP instead of importing the library: works with **any** MCP agent (one install, same 12 tools), no per-agent Python glue, no code execution needed, and state (cookies, config, metrics) persists across calls.

Honest limits: it does not "break" Cloudflare — it uses browser emulation, TLS spoofing, and real-browser fallback to solve challenges legitimately. Datacenter-blocked sites still need a proxy; origin errors like **522** are not fixable client-side. Respect target ToS / `robots.txt`.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ai-cloudscraper-mcp Architecture                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐  │
│   │   Claude    │    │   Cursor    │    │  OpenCode   │    │  Continue   │  │
│   │  Desktop    │    │             │    │             │    │   .dev      │  │
│   └──────┬──────┘    └──────┬──────┘    └──────┬──────┘    └──────┬──────┘  │
│          │                  │                  │                  │          │
│          │      MCP Protocol (JSON-RPC over stdio/HTTP)            │          │
│          ▼                  ▼                  ▼                  ▼          │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                    ai-cloudscraper-mcp Server                        │   │
│   │  ┌─────────────────────────────────────────────────────────────┐   │   │
│   │  │  Tool Registry (12 tools)                                    │   │   │
│   │  │  ├─ scrape / scrape_async / batch_scrape                    │   │   │
│   │  │  ├─ warm_get / warm_batch_get  ◄── Progressive trust build  │   │   │
│   │  │  ├─ solve_challenge           ◄── Manual challenge solving  │   │   │
│   │  │  ├─ detect_challenge          ◄── Challenge type detection  │   │   │
│   │  │  ├─ get/set/clear_cookies     ◄── Session persistence      │   │   │
│   │  │  ├─ configure_scraper         ◄── Full bypass configuration │   │   │
│   │  │  └─ get_metrics               ◄── Performance monitoring   │   │   │
│   │  └─────────────────────────────────────────────────────────────┘   │   │
│   └────────────────────────────┬──────────────────────────────────────┘   │
│                                │                                           │
│        ┌───────────────────────┼───────────────────────┐                  │
│        ▼                       ▼                       ▼                  │
│ ┌─────────────┐        ┌─────────────┐        ┌─────────────┐           │
│ │   Sync      │        │   Async     │        │  Browser    │           │
│ │   Requests  │        │   aiohttp   │        │  Automation │           │
│ │  (cloudscraper)     │  (async_     │        │ (Playwright │           │
│ │   v3.9+)    │        │  cloudscraper)       │  / Parkour) │           │
│ └──────┬──────┘        └──────┬──────┘        └──────┬──────┘           │
│        │                      │                      │                   │
│        ▼                      ▼                      ▼                   │
│ ┌─────────────────────────────────────────────────────────────────────┐   │
│ │                    Cloudflare Bypass Engine                          │   │
│ │  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │   │
│ │  │ TLS         │ │ Anti-Detect │ │ ML          │ │ Adaptive    │   │   │
│ │  │ Fingerprint │ │ (Canvas/    │ │ Optimization│ │ Timing      │   │   │
│ │  │ (Chrome/FF/ │ │  WebGL/VP)   │ │             │ │             │   │   │
│ │  │  Safari/Ed) │ │             │ │             │ │             │   │   │
│ │  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘   │   │
│ └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Features

- **12 MCP Tools** for complete Cloudflare bypass
- **Progressive Trust Building** (`warm_get`) - visits easy pages first, accumulates cookies/trust, simulates human behavior
- **Browser Automation** - Playwright + ParkourBot for identity masking (hardware spoofing, fingerprint sync, ghost cursor)
- **TLS Fingerprinting** - Chrome/Firefox/Safari/Edge profiles with rotation
- **Anti-Detection** - Canvas/WebGL/Viewport spoofing headers
- **ML Optimization** - Strategy selection per domain
- **Adaptive Timing** - Smart delays to avoid rate limits
- **Challenge Solving** - IUAM, Turnstile, JS challenges (v1/v2/v3)
- **Session Persistence** - Cookie management across requests
- **Performance Monitoring** - Metrics collection

## Tools

| Tool | Description |
|------|-------------|
| `scrape` | Sync Cloudflare-bypassed HTTP requests |
| `scrape_async` | Async version for concurrent use |
| `batch_scrape` | Multiple URLs with concurrency control |
| `warm_get` | Progressive trust building (Playwright/Parkour) |
| `warm_batch_get` | Concurrent warm_get for multiple URLs |
| `solve_challenge` | Manual challenge solving from HTML |
| `detect_challenge` | Identify challenge type (IUAM, Turnstile, JS) |
| `get_cookies` | Get cookies for a domain |
| `set_cookies` | Set cookies for a domain |
| `clear_cookies` | Clear cookies for a domain or all |
| `configure_scraper` | Full bypass configuration |
| `get_metrics` | Performance monitoring |

## Installation

### One-Line Install (Recommended)

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/ZICKOr/ai-cloudscraper-mcp/main/scripts/install.ps1 | iex
```

**Linux/macOS (bash):**
```bash
curl -fsSL https://raw.githubusercontent.com/ZICKOr/ai-cloudscraper-mcp/main/scripts/install.sh | bash
```

### Manual Install

```bash
pip install ai-cloudscraper-mcp
```

## Configuration

The installer auto-configures MCP for detected agents. Manual configuration:

**OpenCode** (`~/.config/opencode/opencode.json`):
```json
{
  "mcp": {
    "ai-cloudscraper": {
      "type": "local",
      "command": ["ai-cloudscraper-mcp"],
      "enabled": true
    }
  }
}
```

**Claude Desktop** (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "ai-cloudscraper": {
      "command": "ai-cloudscraper-mcp"
    }
  }
}
```

**Cursor** (`~/.cursor/mcp.json`):
```json
{
  "mcpServers": {
    "ai-cloudscraper": {
      "command": "ai-cloudscraper-mcp"
    }
  }
}
```

**Continue.dev** (`~/.continue/config.json`):
```json
{
  "mcpServers": {
    "ai-cloudscraper": {
      "command": "ai-cloudscraper-mcp"
    }
  }
}
```

## Usage Examples

### Basic Scraping
```json
{
  "tool": "scrape",
  "arguments": {
    "url": "https://example.com",
    "method": "GET"
  }
}
```

### Maximum Bypass Configuration
```json
{
  "tool": "configure_scraper",
  "arguments": {
    "browser_escalation": true,
    "browser_engine": "camoufox",
    "disguise": true,
    "interpreter": "nodejs",
    "enable_stealth": true,
    "enable_tls_fingerprinting": true,
    "enable_anti_detection": true,
    "enable_enhanced_spoofing": true,
    "enable_adaptive_timing": true,
    "enable_ml_optimization": true
  }
}
```

### Progressive Trust Building (Hard Sites)
```json
{
  "tool": "warm_get",
  "arguments": {
    "url": "https://hard-site.com/protected-page",
    "depth": 3,
    "headless": true,
    "debug": false,
    "disguise": true,
    "proxy": "http://user:pass@proxy.example.com:8080"
  }
}
```

### Batch Processing
```json
{
  "tool": "warm_batch_get",
  "arguments": {
    "urls": [
      "https://site1.com/protected",
      "https://site2.com/protected",
      "https://site3.com/protected"
    ],
    "concurrency": 2,
    "depth": 3,
    "disguise": true
  }
}
```

## Requirements

- Python 3.10+
- `ai-cloudscraper` >= 3.9.0 (installed automatically)
- `mcp` >= 2.4.0
- `playwright` >= 1.40.0 (for warm_get)
- `nest-asyncio` >= 1.6.0

Optional (for ParkourBot disguise mode):
- `py-parkour` >= 3.0.0

## License

MIT License - see LICENSE file for details.

## Links

- **Repository**: https://github.com/ZICKOr/ai-cloudscraper-mcp
- **Issues**: https://github.com/ZICKOr/ai-cloudscraper-mcp/issues
- **PyPI**: https://pypi.org/project/ai-cloudscraper-mcp
- **Documentation**: https://github.com/ZICKOr/ai-cloudscraper-mcp/blob/main/README.md