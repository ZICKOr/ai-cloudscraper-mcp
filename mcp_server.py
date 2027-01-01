#!/usr/bin/env python3
"""
MCP Server for ai-cloudscraper - exposes Cloudflare bypass capabilities as MCP tools.
Usable by any MCP-compatible agent (OpenCode, Claude Desktop, Cursor, etc.)
"""
import json
import asyncio
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    CallToolResult,
    ListToolsResult,
    CallToolResult,
    ListToolsResult,
)

# Import cloudscraper
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cloudscraper import create_scraper, CloudflareLoopProtection
from cloudscraper.async_cloudscraper import create_async_scraper


# Global scraper instances
_scraper = None
_async_scraper = None


def get_scraper(**kwargs):
    """Get or create a configured cloudscraper instance."""
    global _scraper
    if _scraper is None or kwargs:
        _scraper = create_scraper(**kwargs)
    return _scraper


async def get_async_scraper(**kwargs):
    """Get or create a configured async cloudscraper instance."""
    global _async_scraper
    if _async_scraper is None or kwargs:
        _async_scraper = create_async_scraper(**kwargs)
    return _async_scraper


# Define tools
TOOLS = [
    Tool(
        name="scrape",
        description="Fetch a URL with Cloudflare bypass. Handles challenges, Turnstile, JS challenges automatically.",
        inputSchema={
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to scrape"},
                "method": {"type": "string", "description": "HTTP method", "default": "GET", "enum": ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"]},
                "headers": {"type": "object", "description": "Custom headers", "additionalProperties": {"type": "string"}},
                "data": {"type": "object", "description": "Request body data (JSON)"},
                "params": {"type": "object", "description": "Query parameters", "additionalProperties": {"type": "string"}},
                "timeout": {"type": "number", "description": "Request timeout in seconds", "default": 30},
                "proxy": {"type": "string", "description": "Proxy URL (e.g., http://user:pass@host:port)"},
                "cookies": {"type": "object", "description": "Cookies to send", "additionalProperties": {"type": "string"}},
                "allow_redirects": {"type": "boolean", "default": True},
                "verify_ssl": {"type": "boolean", "default": True},
            },
            "required": ["url"],
        },
    ),
    Tool(
        name="scrape_async",
        description="Async version of scrape for concurrent requests.",
        inputSchema={
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to scrape"},
                "method": {"type": "string", "description": "HTTP method", "default": "GET", "enum": ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"]},
                "headers": {"type": "object", "description": "Custom headers", "additionalProperties": {"type": "string"}},
                "data": {"type": "object", "description": "Request body data (JSON)"},
                "params": {"type": "object", "description": "Query parameters", "additionalProperties": {"type": "string"}},
                "timeout": {"type": "number", "description": "Request timeout in seconds", "default": 30},
                "proxy": {"type": "string", "description": "Proxy URL"},
                "cookies": {"type": "object", "description": "Cookies to send", "additionalProperties": {"type": "string"}},
                "allow_redirects": {"type": "boolean", "default": True},
                "verify_ssl": {"type": "boolean", "default": True},
            },
            "required": ["url"],
        },
    ),
    Tool(
        name="batch_scrape",
        description="Scrape multiple URLs concurrently with Cloudflare bypass.",
        inputSchema={
            "type": "object",
            "properties": {
                "urls": {"type": "array", "items": {"type": "string"}, "description": "List of URLs to scrape"},
                "max_concurrent": {"type": "integer", "description": "Max concurrent requests", "default": 5},
                "method": {"type": "string", "description": "HTTP method for all", "default": "GET"},
                "headers": {"type": "object", "description": "Common headers for all requests", "additionalProperties": {"type": "string"}},
                "timeout": {"type": "number", "description": "Per-request timeout", "default": 30},
            },
            "required": ["urls"],
        },
    ),
    Tool(
        name="solve_challenge",
        description="Manually solve a Cloudflare challenge from HTML response.",
        inputSchema={
            "type": "object",
            "properties": {
                "html": {"type": "string", "description": "HTML content of the challenge page"},
                "url": {"type": "string", "description": "Original URL"},
                "method": {"type": "string", "description": "HTTP method", "default": "GET"},
                "headers": {"type": "object", "description": "Original request headers", "additionalProperties": {"type": "string"}},
            },
            "required": ["html", "url"],
        },
    ),
    Tool(
        name="get_cookies",
        description="Get cookies for a domain (useful for session persistence).",
        inputSchema={
            "type": "object",
            "properties": {
                "domain": {"type": "string", "description": "Domain to get cookies for"},
            },
            "required": ["domain"],
        },
    ),
    Tool(
        name="set_cookies",
        description="Set cookies for a domain.",
        inputSchema={
            "type": "object",
            "properties": {
                "domain": {"type": "string", "description": "Domain to set cookies for"},
                "cookies": {"type": "object", "description": "Cookies to set", "additionalProperties": {"type": "string"}},
            },
            "required": ["domain", "cookies"],
        },
    ),
    Tool(
        name="clear_cookies",
        description="Clear cookies for a domain or all.",
        inputSchema={
            "type": "object",
            "properties": {
                "domain": {"type": "string", "description": "Domain to clear (omit to clear all)"},
            },
        },
    ),
    Tool(
        name="configure_scraper",
        description="Configure the scraper with advanced options.",
        inputSchema={
            "type": "object",
            "properties": {
                "browser": {"type": "string", "description": "Browser to impersonate", "enum": ["chrome", "firefox", "safari", "edge"], "default": "chrome"},
                "interpreter": {"type": "string", "description": "JS interpreter", "enum": ["js2py", "nodejs", "v8", "native"], "default": "js2py"},
                "delay": {"type": "number", "description": "Delay between requests (seconds)", "default": 0.2},
                "debug": {"type": "boolean", "default": False},
                "disableCloudflareV1": {"type": "boolean", "default": False},
                "disableCloudflareV2": {"type": "boolean", "default": True},
                "disableCloudflareV3": {"type": "boolean", "default": True},
                "disableTurnstile": {"type": "boolean", "default": True},
                "enable_stealth": {"type": "boolean", "default": True},
                "enable_tls_fingerprinting": {"type": "boolean", "default": True},
                "enable_anti_detection": {"type": "boolean", "default": True},
                "enable_enhanced_spoofing": {"type": "boolean", "default": True},
                "enable_adaptive_timing": {"type": "boolean", "default": True},
                "enable_ml_optimization": {"type": "boolean", "default": True},
                "enable_enhanced_error_handling": {"type": "boolean", "default": True},
                "enable_metrics": {"type": "boolean", "default": True},
                "enable_performance_monitoring": {"type": "boolean", "default": True},
                "turbo_mode": {"type": "boolean", "default": False},
                "compatibility_mode": {"type": "boolean", "default": False},
                "proxy_options": {"type": "object", "description": "Proxy rotation options"},
                "captcha": {"type": "object", "description": "CAPTCHA solver configuration"},
                "browser_escalation": {"type": "boolean", "default": False},
                "browser_engine": {"type": "string", "description": "Browser engine for escalation", "enum": ["auto", "playwright", "camoufox"], "default": "auto"},
                "browser_headless": {"type": "boolean", "default": True},
                "browser_timeout": {"type": "number", "description": "Browser timeout (seconds)", "default": 45},
                "ai_optimize": {"type": "boolean", "default": False},
                "tls_profile": {"type": "string", "description": "TLS fingerprint profile", "enum": ["chrome120", "chrome119", "firefox120", "safari17_0", "edge120"]},
            },
        },
    ),
    Tool(
        name="get_metrics",
        description="Get scraper performance metrics.",
        inputSchema={
            "type": "object",
            "properties": {},
        },
    ),
    Tool(
        name="detect_challenge",
        description="Detect Cloudflare challenge type from response.",
        inputSchema={
            "type": "object",
            "properties": {
                "html": {"type": "string", "description": "HTML response content"},
                "status_code": {"type": "integer", "description": "HTTP status code"},
                "headers": {"type": "object", "description": "Response headers", "additionalProperties": {"type": "string"}},
            },
            "required": ["html", "status_code"],
        },
    ),
    Tool(
        name="warm_get",
        description="Progressive trust building: visits easy pages first, accumulates cookies/trust, simulates human behavior, then accesses protected page. Uses Playwright/Parkour for browser automation.",
        inputSchema={
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Target URL to access after warming"},
                "depth": {"type": "integer", "description": "Number of warm-up pages to visit", "default": 3},
                "headless": {"type": "boolean", "description": "Run browser headless", "default": True},
                "debug": {"type": "boolean", "description": "Enable debug output", "default": False},
                "disguise": {"type": "boolean", "description": "Enable ParkourBot identity masking (hardware spoofing)", "default": False},
                "proxy": {"type": "string", "description": "Proxy URL for browser"},
            },
            "required": ["url"],
        },
    ),
    Tool(
        name="warm_batch_get",
        description="Run warm_get on multiple URLs concurrently with concurrency limit.",
        inputSchema={
            "type": "object",
            "properties": {
                "urls": {"type": "array", "items": {"type": "string"}, "description": "List of URLs to warm and access"},
                "concurrency": {"type": "integer", "description": "Max concurrent browsers", "default": 2},
                "depth": {"type": "integer", "description": "Warm-up depth per URL", "default": 3},
                "headless": {"type": "boolean", "description": "Run browser headless", "default": True},
                "debug": {"type": "boolean", "description": "Enable debug output", "default": False},
                "disguise": {"type": "boolean", "description": "Enable ParkourBot identity masking", "default": False},
                "proxy": {"type": "string", "description": "Proxy URL for browser"},
            },
            "required": ["urls"],
        },
    ),
]


def _format_response(response) -> Dict[str, Any]:
    """Format a requests response into a serializable dict."""
    return {
        "status_code": response.status_code,
        "headers": dict(response.headers),
        "text": response.text,
        "url": response.url,
        "cookies": dict(response.cookies),
        "encoding": response.encoding,
        "ok": response.ok,
        "reason": response.reason,
        "elapsed": response.elapsed.total_seconds() if response.elapsed else None,
    }


def _format_async_response(response) -> Dict[str, Any]:
    """Format an aiohttp ClientResponse into a serializable dict."""
    return {
        "status_code": response.status,
        "headers": dict(response.headers),
        "text": "",  # Will be filled after reading
        "url": str(response.url),
        "cookies": {},  # aiohttp cookies are in session
        "encoding": response.charset or "utf-8",
        "ok": 200 <= response.status < 300,
        "reason": "",
        "elapsed": None,
    }


def _format_error(error: Exception) -> Dict[str, Any]:
    """Format an error into a serializable dict."""
    return {
        "error": type(error).__name__,
        "message": str(error),
    }


async def on_list_tools(context, params) -> ListToolsResult:
    """Handle tools/list request."""
    return ListToolsResult(tools=TOOLS)


async def on_call_tool(context, params) -> CallToolResult:
    """Handle tools/call request."""
    name = params.name
    arguments = params.arguments or {}
    
    if name == "scrape":
        url = arguments.pop("url")
        method = arguments.pop("method", "GET")
        headers = arguments.pop("headers", {})
        data = arguments.pop("data", None)
        params_dict = arguments.pop("params", None)
        timeout = arguments.pop("timeout", 30)
        proxy = arguments.pop("proxy", None)
        cookies = arguments.pop("cookies", {})
        allow_redirects = arguments.pop("allow_redirects", True)
        verify_ssl = arguments.pop("verify_ssl", True)
        
        scraper = get_scraper()
        proxies = {"http": proxy, "https": proxy} if proxy else None
        
        try:
            response = scraper.request(
                method=method,
                url=url,
                headers=headers,
                json=data if data and method in ["POST", "PUT", "PATCH"] else None,
                data=data if data and method not in ["POST", "PUT", "PATCH"] else None,
                params=params_dict,
                timeout=timeout,
                proxies=proxies,
                cookies=cookies,
                allow_redirects=allow_redirects,
                verify=verify_ssl,
            )
            result = _format_response(response)
        except Exception as e:
            result = _format_error(e)
        
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])
    
    elif name == "scrape_async":
        url = arguments.pop("url")
        method = arguments.pop("method", "GET")
        headers = arguments.pop("headers", {})
        data = arguments.pop("data", None)
        params_dict = arguments.pop("params", None)
        timeout = arguments.pop("timeout", 30)
        proxy = arguments.pop("proxy", None)
        cookies = arguments.pop("cookies", {})
        allow_redirects = arguments.pop("allow_redirects", True)
        verify_ssl = arguments.pop("verify_ssl", True)
        
        scraper = await get_async_scraper()
        # aiohttp uses 'proxy' not 'proxies'
        proxy_url = proxy if proxy else None
        
        try:
            response = await scraper.request(
                method=method,
                url=url,
                headers=headers,
                json=data if data and method in ["POST", "PUT", "PATCH"] else None,
                data=data if data and method not in ["POST", "PUT", "PATCH"] else None,
                params=params_dict,
                timeout=timeout,
                proxy=proxy_url,
                cookies=cookies,
                allow_redirects=allow_redirects,
                ssl=None if not verify_ssl else True,
            )
            text = await response.text()
            result = _format_async_response(response)
            result["text"] = text
        except Exception as e:
            result = _format_error(e)
        
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])
    
    elif name == "batch_scrape":
        urls = arguments.pop("urls")
        max_concurrent = arguments.pop("max_concurrent", 5)
        method = arguments.pop("method", "GET")
        headers = arguments.pop("headers", {})
        timeout = arguments.pop("timeout", 30)
        
        scraper = await get_async_scraper()
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def fetch_one(url):
            async with semaphore:
                try:
                    response = await scraper.request(
                        method=method,
                        url=url,
                        headers=headers,
                        timeout=timeout,
                    )
                    text = await response.text()
                    result = _format_async_response(response)
                    result["text"] = text
                    return {"url": url, "success": True, **result}
                except Exception as e:
                    return {"url": url, "success": False, **_format_error(e)}
        
        results = await asyncio.gather(*[fetch_one(url) for url in urls], return_exceptions=True)
        
        formatted_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                formatted_results.append({"url": urls[i], "success": False, **_format_error(result)})
            else:
                formatted_results.append(result)
        
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(formatted_results, indent=2))])
    
    elif name == "solve_challenge":
        html = arguments["html"]
        url = arguments["url"]
        method = arguments.get("method", "GET")
        headers = arguments.get("headers", {})
        
        scraper = get_scraper()
        
        from cloudscraper.cloudflare import Cloudflare
        from cloudscraper.cloudflare_v2 import CloudflareV2
        from cloudscraper.cloudflare_v3 import CloudflareV3
        from cloudscraper.turnstile import CloudflareTurnstile
        import weakref
        
        class MockResponse:
            def __init__(self, html, url, status_code=200):
                self.text = html
                self.content = html.encode()
                self.url = url
                self.status_code = status_code
                self.headers = {"Server": "cloudflare"}
                self.cookies = {}
        
        mock_response = MockResponse(html, url)
        
        try:
            cf_v1 = Cloudflare(weakref.proxy(scraper))
            cf_v2 = CloudflareV2(weakref.proxy(scraper))
            cf_v3 = CloudflareV3(weakref.proxy(scraper))
            turnstile = CloudflareTurnstile(weakref.proxy(scraper))
            
            if cf_v1.is_Challenge_Request(mock_response):
                result = cf_v1.Challenge_Response(mock_response, headers=headers)
            elif cf_v2.is_challenge(mock_response):
                result = cf_v2.handle_challenge(mock_response, headers=headers)
            elif cf_v2.is_captcha_challenge(mock_response):
                result = cf_v2.handle_captcha_challenge(mock_response, headers=headers)
            elif cf_v3.is_V3_Challenge(mock_response):
                result = cf_v3.handle_V3_Challenge(mock_response, headers=headers)
            elif turnstile.is_Turnstile_Challenge(mock_response):
                result = turnstile.handle_Turnstile_Challenge(mock_response, headers=headers)
            else:
                return CallToolResult(content=[TextContent(type="text", text=json.dumps({"error": "No challenge detected", "challenge_type": "none"}))])
            
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(_format_response(result), indent=2))])
        except Exception as e:
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(_format_error(e), indent=2))])
    
    elif name == "get_cookies":
        domain = arguments["domain"]
        scraper = get_scraper()
        cookies = {c.name: c.value for c in scraper.cookies if domain in c.domain}
        return CallToolResult(content=[TextContent(type="text", text=json.dumps({"domain": domain, "cookies": cookies}, indent=2))])
    
    elif name == "set_cookies":
        domain = arguments["domain"]
        cookies = arguments["cookies"]
        scraper = get_scraper()
        for name, value in cookies.items():
            scraper.cookies.set(name, value, domain=domain)
        return CallToolResult(content=[TextContent(type="text", text=json.dumps({"success": True, "domain": domain, "count": len(cookies)}, indent=2))])
    
    elif name == "clear_cookies":
        domain = arguments.get("domain")
        scraper = get_scraper()
        if domain:
            to_remove = [c for c in scraper.cookies if domain in c.domain]
            for c in to_remove:
                scraper.cookies.clear(domain=domain, path=c.path, name=c.name)
            return CallToolResult(content=[TextContent(type="text", text=json.dumps({"success": True, "cleared_domain": domain, "count": len(to_remove)}, indent=2))])
        else:
            scraper.cookies.clear()
            return CallToolResult(content=[TextContent(type="text", text=json.dumps({"success": True, "cleared_all": True}, indent=2))])
    
    elif name == "configure_scraper":
        global _scraper, _async_scraper
        _scraper = None
        _async_scraper = None
        
        config = {k: v for k, v in arguments.items() if v is not None}
        
        scraper = create_scraper(**config)
        _scraper = scraper
        
        return CallToolResult(content=[TextContent(type="text", text=json.dumps({"success": True, "config": config}, indent=2))])
    
    elif name == "get_metrics":
        scraper = get_scraper()
        if hasattr(scraper, 'metrics') and scraper.metrics:
            metrics_data = {
                "request_count": getattr(scraper, 'request_count', 0),
                "session_duration": time.time() - getattr(scraper, 'session_start_time', time.time()),
            }
            try:
                metrics_data["collector"] = scraper.metrics.get_summary()
            except:
                pass
        else:
            metrics_data = {"message": "Metrics not enabled"}
        
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(metrics_data, indent=2))])
    
    elif name == "detect_challenge":
        html = arguments["html"]
        status_code = arguments["status_code"]
        headers = arguments.get("headers", {})
        
        from cloudscraper.browser_solver import detect_challenge
        
        class MockResponse:
            def __init__(self, html, status_code, headers):
                self.text = html
                self.content = html.encode()
                self.status_code = status_code
                self.headers = headers
        
        mock_response = MockResponse(html, status_code, headers)
        challenge_type = detect_challenge(mock_response)
        
        return CallToolResult(content=[TextContent(type="text", text=json.dumps({
            "challenge_type": challenge_type,
            "is_challenge": challenge_type is not None,
        }, indent=2))])
    
    elif name == "warm_get":
        url = arguments["url"]
        depth = arguments.get("depth", 3)
        headless = arguments.get("headless", True)
        debug = arguments.get("debug", False)
        disguise = arguments.get("disguise", False)
        proxy = arguments.get("proxy", None)
        
        try:
            from cloudscraper.trust_builder import warm_get
            result = warm_get(url, depth=depth, headless=headless, debug=debug, disguise=disguise, proxy=proxy)
            return CallToolResult(content=[TextContent(type="text", text=json.dumps({
                "status_code": result.status_code,
                "text": result.text,
                "url": result.url,
                "cookies": result.cookies,
                "user_agent": result.user_agent,
            }, indent=2))])
        except Exception as e:
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(_format_error(e), indent=2))])
    
    elif name == "warm_batch_get":
        urls = arguments["urls"]
        concurrency = arguments.get("concurrency", 2)
        depth = arguments.get("depth", 3)
        headless = arguments.get("headless", True)
        debug = arguments.get("debug", False)
        disguise = arguments.get("disguise", False)
        proxy = arguments.get("proxy", None)
        
        try:
            from cloudscraper.trust_builder import warm_batch_get
            results = await warm_batch_get(urls, concurrency=concurrency, depth=depth, headless=headless, debug=debug, disguise=disguise, proxy=proxy)
            return CallToolResult(content=[TextContent(type="text", text=json.dumps([{
                "status_code": r.status_code,
                "text": r.text,
                "url": r.url,
                "cookies": r.cookies,
                "user_agent": r.user_agent,
            } for r in results], indent=2))])
        except Exception as e:
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(_format_error(e), indent=2))])
    
    else:
        return CallToolResult(content=[TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}, indent=2))])


# Create server with handlers
server = Server(
    name="ai-cloudscraper",
    version="3.9.0",
    title="AI CloudScraper MCP Server",
    description="Cloudflare bypass capabilities as MCP tools",
    on_list_tools=on_list_tools,
    on_call_tool=on_call_tool,
)


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def cli():
    """Sync entry point for the console script."""
    asyncio.run(main())


if __name__ == "__main__":
    cli()