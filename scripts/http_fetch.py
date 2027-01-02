#!/usr/bin/env python3
"""Standalone HTTP request and cookie-session helper (Python stdlib only)."""

import argparse
import concurrent.futures
import http.cookiejar
import json
import sys
import threading
import urllib.error
import urllib.request

SAVE_LOCK = threading.Lock()


def build_jar(path):
    jar = http.cookiejar.LWPCookieJar()
    if path:
        try:
            jar.load(path, ignore_discard=True, ignore_expires=True)
        except (FileNotFoundError, OSError):
            pass
    return jar


def save_jar(jar, path):
    if not path:
        return
    with SAVE_LOCK:
        try:
            jar.save(path, ignore_discard=True, ignore_expires=True)
        except OSError as exc:
            print(f"warning: could not save cookie jar: {exc}", file=sys.stderr)


def parse_headers(items):
    headers = {}
    for item in items or []:
        if ":" not in item:
            raise SystemExit(f"invalid header (expected 'Name: value'): {item}")
        key, value = item.split(":", 1)
        headers[key.strip()] = value.strip()
    return headers


def parse_cookies(items):
    return "; ".join(items) if items else None


def fetch_one(url, method="GET", headers=None, data=None, timeout=30,
              cookie_jar=None, cookie_header=None, max_chars=20000):
    headers = dict(headers or {})
    if cookie_header:
        existing = headers.get("Cookie")
        headers["Cookie"] = f"{existing}; {cookie_header}" if existing else cookie_header

    body = None
    if data is not None:
        if isinstance(data, str):
            body = data.encode("utf-8")
        else:
            body = json.dumps(data).encode("utf-8")
            headers.setdefault("Content-Type", "application/json")

    request = urllib.request.Request(
        url, data=body, headers=headers, method=method.upper()
    )
    handlers = []
    if cookie_jar is not None:
        handlers.append(urllib.request.HTTPCookieProcessor(cookie_jar))
    opener = urllib.request.build_opener(*handlers)

    max_bytes = min(1_000_000, max_chars * 4 + 4)

    def read_response(status, resp_headers, stream):
        raw = stream.read(max_bytes + 1)
        charset = None
        try:
            charset = resp_headers.get_content_charset()
        except AttributeError:
            pass
        text = raw[:max_bytes].decode(charset or "utf-8", errors="replace")
        truncated = len(raw) > max_bytes or len(text) > max_chars
        return {
            "url": url,
            "ok": True,
            "status": status,
            "headers": dict(resp_headers.items()),
            "text": text[:max_chars],
            "truncated": truncated,
        }

    try:
        with opener.open(request, timeout=timeout) as response:
            return read_response(response.status, response.headers, response)
    except urllib.error.HTTPError as exc:
        return read_response(exc.code, exc.headers, exc)
    except urllib.error.URLError as exc:
        return {"url": url, "ok": False, "error": str(exc.reason)}
    except TimeoutError:
        return {"url": url, "ok": False, "error": "request timed out"}
    except ValueError as exc:
        return {"url": url, "ok": False, "error": str(exc)}


def cmd_request(args):
    jar = build_jar(args.cookie_jar) if args.cookie_jar else None
    data = args.data
    if args.json_body:
        data = json.loads(args.json_body)
    result = fetch_one(
        args.url,
        method=args.method,
        headers=parse_headers(args.header),
        data=data,
        timeout=args.timeout,
        cookie_jar=jar,
        cookie_header=parse_cookies(args.cookie),
        max_chars=args.max_chars,
    )
    if jar is not None:
        save_jar(jar, args.cookie_jar)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


def cmd_batch(args):
    def worker(url):
        jar = build_jar(args.cookie_jar) if args.cookie_jar else None
        result = fetch_one(
            url,
            method=args.method,
            headers=parse_headers(args.header),
            timeout=args.timeout,
            cookie_jar=jar,
            max_chars=args.max_chars,
        )
        if jar is not None:
            save_jar(jar, args.cookie_jar)
        return result

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(worker, url) for url in args.urls]
        for future in futures:
            results.append(future.result())
    failed = sum(1 for item in results if not item.get("ok"))
    print(json.dumps({"results": results, "count": len(results),
                      "failed": failed}, ensure_ascii=False, indent=2))
    return 0 if failed == 0 else 1


def build_parser():
    parser = argparse.ArgumentParser(description="Fetch URLs and keep cookies with Python stdlib.")
    sub = parser.add_subparsers(dest="command", required=True)

    single = sub.add_parser("request", help="Fetch one URL.")
    single.add_argument("url")
    single.add_argument("--method", default="GET")
    single.add_argument("--header", action="append", metavar="NAME: VALUE")
    single.add_argument("--cookie", action="append", metavar="NAME=VALUE")
    single.add_argument("--data")
    single.add_argument("--json", dest="json_body", metavar="JSON")
    single.add_argument("--timeout", type=float, default=30)
    single.add_argument("--max-chars", type=int, default=20000)
    single.add_argument("--cookie-jar", metavar="PATH")
    single.set_defaults(func=cmd_request)

    batch = sub.add_parser("batch", help="Fetch several URLs concurrently.")
    batch.add_argument("urls", nargs="+")
    batch.add_argument("--method", default="GET")
    batch.add_argument("--header", action="append", metavar="NAME: VALUE")
    batch.add_argument("--timeout", type=float, default=30)
    batch.add_argument("--max-chars", type=int, default=20000)
    batch.add_argument("--concurrency", type=int, default=4)
    batch.add_argument("--cookie-jar", metavar="PATH")
    batch.set_defaults(func=cmd_batch)
    return parser


def main():
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
