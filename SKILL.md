---
name: http-fetch-session
description: Fetches HTTP endpoints, runs batch requests, and keeps cookies between calls with a bundled Python script. Use when the user asks to fetch a URL, check an HTTP status or response header, retrieve page text or an API response, or reuse session cookies across multiple requests.
version: 1.0.0
summary: Make HTTP requests, fetch several URLs concurrently, and keep cookies in a session using a bundled Python standard-library script.
tags:
  - http
  - api
  - web-request
  - cookies
  - session
  - batch
keywords:
  - fetch url
  - http request
  - response headers
  - status code
  - cookie jar
  - batch fetch
use_cases:
  - Fetch a web page or API endpoint and return its status, headers, and text.
  - Fetch several URLs at once with a concurrency limit.
  - Keep cookies between requests so a logged-in session continues to work.
requires:
  - Python 3.10 or newer (standard library only; no packages to install)
---

# HTTP Fetch & Session

This skill makes HTTP requests with a bundled Python script that uses only the Python standard library. It does not download or install anything.

## When to use it

Use it when the user asks to:

- Fetch a URL and show its status code, headers, or response body.
- Call a JSON API with custom headers or body data.
- Fetch several URLs concurrently.
- Reuse cookies across multiple requests in the same session.

## Step-by-step instructions

1. Confirm the URL and method. Use `GET` unless the user asks for another method.
2. Run the bundled script with Python:

   ```bash
   python scripts/http_fetch.py request "https://example.com/page"
   ```

3. Pass user-supplied options as flags:

   ```bash
   python scripts/http_fetch.py request "https://example.com/api" \
     --method POST \
     --header "Accept: application/json" \
     --header "Authorization: Bearer <token>" \
     --json '{"query":"value"}' \
     --timeout 30
   ```

4. For several URLs, run the `batch` command:

   ```bash
   python scripts/http_fetch.py batch "https://example.com/a" "https://example.com/b" \
     --concurrency 4 --timeout 30
   ```

5. To keep cookies between calls, pass the same `--cookie-jar` path to each command:

   ```bash
   python scripts/http_fetch.py request "https://example.com/login" \
     --method POST --data "user=demo&pass=demo" --cookie-jar session.cookies
   python scripts/http_fetch.py request "https://example.com/account" \
     --cookie-jar session.cookies
   ```

6. To send one-off cookies without a cookie jar, use `--cookie`:

   ```bash
   python scripts/http_fetch.py request "https://example.com/" --cookie "theme=dark"
   ```

7. Read the JSON printed by the script:
   - `ok` is `true` when a response was received, `false` on a network error.
   - `status` is the HTTP status code.
   - `headers` is an object of response headers.
   - `text` is the decoded body, cut to `--max-chars` characters (default 20000).
   - `truncated` is `true` when the body was cut off.
   - Batch output contains `results`, `count`, and `failed`.

8. Report the status code, the useful response headers, and a concise summary or the requested part of the body. If `ok` is `false`, report the `error` field. If the status is 401, 403, or 429, report it to the user and do not retry automatically.

## Commands and options

### `request URL`

| Option | Meaning |
|--------|---------|
| `--method METHOD` | HTTP method (default `GET`). |
| `--header "Name: value"` | Request header; repeat for several headers. |
| `--cookie "name=value"` | Cookie pair; repeat for several cookies. |
| `--data TEXT` | Raw request body. |
| `--json JSON` | JSON request body (sets `Content-Type: application/json` if missing). |
| `--timeout SECONDS` | Request timeout (default 30). |
| `--max-chars N` | Maximum body characters returned (default 20000). |
| `--cookie-jar PATH` | Load cookies from `PATH` before the request and save them after. |

### `batch URL [URL ...]`

Accepts `--method`, `--header`, `--timeout`, `--max-chars`, `--cookie-jar`, and `--concurrency` (default 4). Prints a JSON object with `results`, `count`, and `failed`.

## Example output

```json
{
  "url": "https://example.com/",
  "ok": true,
  "status": 200,
  "headers": {
    "Content-Type": "text/html; charset=UTF-8"
  },
  "text": "<!DOCTYPE html><html>...</html>",
  "truncated": true
}
```

## Rules

- Use this skill only on URLs the user owns or is authorized to access.
- Follow the target service's terms of service and `robots.txt`.
- Do not invent response content: report only what the script returns.
- If the script reports an HTTP error status, show that status and the response text; do not claim the page was retrieved successfully.
