# ai-cloudscraper-mcp

> **MCP Server for Cloudflare Bypass** — Expose `ai-cloudscraper` as callable tools for any AI agent (OpenCode, Claude Desktop, Cursor, Continue, etc.)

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

This package includes an MCP (Model Context Protocol) server that exposes Cloudflare bypass capabilities as callable tools. Works with **any MCP-compatible agent**:

- **OpenCode** (native)
- **Claude Desktop** (via config)
- **Cursor** (via config)
- **Continue.dev** (via config)
- **Any custom MCP client**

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

The installer will:
1. ✅ Check Python 3.10+ and pip
2. ✅ Install `ai-cloudscraper-mcp` package via pip
3. ✅ Auto-detect and configure MCP for: OpenCode, Claude Desktop, Cursor, Continue.dev, VS Code
4. ✅ Verify installation

### Manual Install

```bash
pip install ai-cloudscraper-mcp
```

Then configure your agent manually (see below).

This installs the `ai-cloudscraper-mcp` command.

## Quick Test

```bash
# Run the server directly (stdio mode)
ai-cloudscraper-mcp

# Or with Python
python -m mcp_server
```

## Configuration for Different Agents

### OpenCode (Native)

Add to your `~/.config/opencode/opencode.json`:

```json
{
  "mcp": {
    "servers": {
      "ai-cloudscraper": {
        "type": "local",
        "command": ["ai-cloudscraper-mcp"],
        "enabled": true
      }
    }
  }
}
```

Or if installed in a different environment:

```json
{
  "mcp": {
    "servers": {
      "ai-cloudscraper": {
        "type": "local",
        "command": ["python", "-m", "mcp_server"],
        "cwd": "/path/to/ai-cloudscraper",
        "enabled": true
      }
    }
  }
}
```

### Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "ai-cloudscraper": {
      "command": "ai-cloudscraper-mcp",
      "args": []
    }
  }
}
```

Or with explicit Python path:

```json
{
  "mcpServers": {
    "ai-cloudscraper": {
      "command": "python",
      "args": ["-m", "mcp_server"],
      "cwd": "C:\\Users\\zinzi\\Desktop\\ai-cloudscraper"
    }
  }
}
```

### Cursor

Add to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "ai-cloudscraper": {
      "command": "ai-cloudscraper-mcp"
    }
  }
}
```

### Continue.dev

Add to `~/.continue/config.json`:

```json
{
  "mcpServers": {
    "ai-cloudscraper": {
      "command": "ai-cloudscraper-mcp"
    }
  }
}
```

## Available Tools

| Tool | Description |
|------|-------------|
| `scrape` | Fetch a URL with Cloudflare bypass (sync) |
| `scrape_async` | Async version for concurrent requests |
| `batch_scrape` | Scrape multiple URLs concurrently |
| `solve_challenge` | Manually solve a Cloudflare challenge from HTML |
| `get_cookies` | Get cookies for a domain |
| `set_cookies` | Set cookies for a domain |
| `clear_cookies` | Clear cookies for a domain or all |
| `configure_scraper` | Configure advanced scraper options |
| `get_metrics` | Get scraper performance metrics |
| `detect_challenge` | Detect Cloudflare challenge type from response |
| `warm_get` | Progressive trust building with browser automation (Playwright/Parkour) |
| `warm_batch_get` | Concurrent warm_get for multiple URLs |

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

### With Proxy and Custom Headers

```json
{
  "tool": "scrape",
  "arguments": {
    "url": "https://api.example.com/data",
    "method": "POST",
    "headers": {
      "Authorization": "Bearer token123",
      "Content-Type": "application/json"
    },
    "data": {"query": "test"},
    "proxy": "http://user:pass@proxy.example.com:8080",
    "timeout": 60
  }
}
```

### Batch Scraping

```json
{
  "tool": "batch_scrape",
  "arguments": {
    "urls": [
      "https://site1.com",
      "https://site2.com",
      "https://site3.com"
    ],
    "max_concurrent": 5,
    "timeout": 30
  }
}
```

### Configure for Maximum Bypass

```json
{
  "tool": "configure_scraper",
  "arguments": {
    "browser": "chrome",
    "interpreter": "nodejs",
    "enable_stealth": true,
    "enable_tls_fingerprinting": true,
    "enable_anti_detection": true,
    "enable_enhanced_spoofing": true,
    "enable_adaptive_timing": true,
    "enable_ml_optimization": true,
    "turbo_mode": false,
    "browser_escalation": true,
    "browser_engine": "camoufox",
    "tls_profile": "chrome120"
  }
}
```

### Manual Challenge Solving

```json
{
  "tool": "solve_challenge",
  "arguments": {
    "html": "<html>...challenge page HTML...</html>",
    "url": "https://example.com/cdn-cgi/challenge-platform/..."
  }
}
```

### Progressive Trust Building (warm_get)

```json
{
  "tool": "warm_get",
  "arguments": {
    "url": "https://hard-site.com/protected-page",
    "depth": 3,
    "headless": true,
    "debug": true,
    "disguise": false,
    "proxy": "http://user:pass@proxy.example.com:8080"
  }
}
```

**Parameters:**
- `depth` (int, default=3): Number of warm-up pages to visit before target
- `headless` (bool, default=true): Run browser headless
- `debug` (bool, default=false): Enable debug output
- `disguise` (bool, default=false): Enable ParkourBot identity masking (hardware spoofing, fingerprint sync)
- `proxy` (string, optional): Proxy for browser

### Batch Trust Building (warm_batch_get)

```json
{
  "tool": "warm_batch_get",
  "arguments": {
    "urls": [
      "https://site1.com/protected",
      "https://site2.com/protected"
    ],
    "concurrency": 2,
    "depth": 3,
    "headless": true,
    "disguise": true
  }
}
```

## Advanced Options

### `configure_scraper` Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `browser` | string | "chrome" | Browser to impersonate |
| `interpreter` | string | "js2py" | JS engine for challenges |
| `delay` | number | 0.2 | Delay between requests (seconds) |
| `debug` | boolean | false | Enable debug output |
| `disableCloudflareV1` | boolean | false | Disable v1 challenge handling |
| `disableCloudflareV2` | boolean | true | Disable v2 challenge handling |
| `disableCloudflareV3` | boolean | true | Disable v3 challenge handling |
| `disableTurnstile` | boolean | true | Disable Turnstile handling |
| `enable_stealth` | boolean | true | Enable stealth mode |
| `enable_tls_fingerprinting` | boolean | true | TLS fingerprinting |
| `enable_anti_detection` | boolean | true | Anti-detection headers |
| `enable_enhanced_spoofing` | boolean | true | Fingerprint spoofing |
| `enable_adaptive_timing` | boolean | true | Smart request timing |
| `enable_ml_optimization` | boolean | true | ML-based optimization |
| `enable_enhanced_error_handling` | boolean | true | Enhanced error recovery |
| `enable_metrics` | boolean | true | Collect metrics |
| `enable_performance_monitoring` | boolean | true | Performance monitoring |
| `turbo_mode` | boolean | false | Maximum speed mode |
| `compatibility_mode` | boolean | false | Compatibility with original cloudscraper |
| `browser_escalation` | boolean | false | Use real browser for managed challenges |
| `browser_engine` | string | "auto" | Browser engine (playwright/camoufox) |
| `browser_headless` | boolean | true | Run browser headless |
| `browser_timeout` | number | 45 | Browser timeout (seconds) |
| `ai_optimize` | boolean | false | AI-based header optimization |
| `tls_profile` | string | - | TLS fingerprint profile |

### `warm_get` / `warm_batch_get` Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `depth` | integer | 3 | Number of warm-up pages to visit |
| `headless` | boolean | true | Run browser headless |
| `debug` | boolean | false | Enable debug output |
| `disguise` | boolean | false | Enable ParkourBot identity masking (hardware spoofing, fingerprint sync, ghost cursor) |
| `proxy` | string | - | Proxy URL for browser (http://user:pass@host:port) |
| `concurrency` | integer | 2 | Max concurrent browsers (warm_batch_get only) |

**Notes on `disguise=true`:**
- Requires `py-parkour>=3.0.0` (`pip install py-parkour`)
- Uses ParkourBot v3+ for advanced identity masking
- Spoofs: WebGL fingerprint, canvas, hardware concurrency, device memory, plugins, languages
- Adds human-like mouse movements (Bezier curves) and click patterns
- AI Vision fallback for Turnstile checkbox detection

## Troubleshooting

### Server won't start
- Ensure `ai-cloudscraper` is installed: `pip install -e .`
- Check Python version >= 3.10
- Verify `mcp` package is installed: `pip install mcp`

### Tools not appearing
- Restart your agent after config changes
- Check agent logs for MCP connection errors
- Verify the command path is correct

### Scraping fails
- Try enabling `browser_escalation: true` for managed challenges
- Use `interpreter: "nodejs"` for better JS challenge solving
- Configure `proxy` for IP rotation
- Check `debug: true` for detailed logs

## Running as HTTP Server (Alternative)

For HTTP/SSE transport instead of stdio:

```python
# http_server.py
from mcp_server import server
import uvicorn

app = server.streamable_http_app()
uvicorn.run(app, host="0.0.0.0", port=8000)
```

Then configure agents with:
```json
{
  "mcpServers": {
    "ai-cloudscraper": {
      "url": "http://localhost:8000/mcp"
    }
  }
}
```