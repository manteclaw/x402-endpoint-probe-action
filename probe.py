#!/usr/bin/env python3
"""Probe an x402 endpoint without paying.

Sends one unauthenticated GET, asserts the expected status (402 for a paid
route), and when required validates that the 402 carries a parseable payment
challenge: a base64 PAYMENT-REQUIRED header and/or an `accepts` array in the
JSON body. Never signs or sends a payment. Python 3 standard library only.
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request


def parse_challenge(headers, body):
    """Return (accepts_count, networks) from a 402 response, (0, []) if none."""
    candidates = []
    header = headers.get("PAYMENT-REQUIRED") or headers.get("payment-required")
    if header:
        try:
            padded = header + "=" * (-len(header) % 4)
            candidates.append(json.loads(base64.b64decode(padded)))
        except Exception:
            pass
    try:
        candidates.append(json.loads(body))
    except Exception:
        pass
    for cand in candidates:
        if isinstance(cand, dict) and isinstance(cand.get("accepts"), list):
            accepts = cand["accepts"]
            networks = sorted({str(a.get("network")) for a in accepts
                               if isinstance(a, dict) and a.get("network")})
            return len(accepts), networks
    return 0, []


def probe(url, expect_status, require_challenge, timeout):
    req = urllib.request.Request(
        url, method="GET",
        headers={"User-Agent": "x402-endpoint-probe-action/1.0",
                 "Accept": "application/json"})
    start = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status, headers, body = resp.status, resp.headers, resp.read(262144)
    except urllib.error.HTTPError as e:
        status, headers, body = e.code, e.headers, e.read(262144)
    except Exception as e:  # network error: report, never raise raw
        return {"status": 0, "latency_ms": int((time.monotonic() - start) * 1000),
                "accepts_count": 0, "networks": [], "error": type(e).__name__}
    latency = int((time.monotonic() - start) * 1000)
    accepts_count, networks = (parse_challenge(headers, body)
                               if status == 402 else (0, []))
    ok = status == expect_status
    if ok and status == 402 and require_challenge:
        ok = accepts_count > 0
    return {"status": status, "latency_ms": latency,
            "accepts_count": accepts_count, "networks": networks,
            "ok": ok, "error": None}


def main():
    url = os.environ.get("PROBE_URL", "").strip()
    if not url.startswith(("https://", "http://")):
        print("::error::url input must be an http(s) URL")
        return 1
    expect = int(os.environ.get("PROBE_EXPECT_STATUS", "402"))
    require = os.environ.get("PROBE_REQUIRE_CHALLENGE", "true").lower() == "true"
    timeout = float(os.environ.get("PROBE_TIMEOUT", "15"))
    r = probe(url, expect, require, timeout)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"status={r['status']}\nlatency-ms={r['latency_ms']}\n"
                    f"accepts-count={r['accepts_count']}\n"
                    f"networks={','.join(r['networks'])}\n")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"### x402 probe\n\n- URL: `{url}`\n- Status: {r['status']} "
                    f"(expected {expect})\n- Latency: {r['latency_ms']} ms\n"
                    f"- Payment options: {r['accepts_count']}"
                    + (f" on {', '.join(r['networks'])}" if r["networks"] else "")
                    + "\n")
    if r["error"]:
        print(f"::error::probe failed: {r['error']}")
        return 1
    print(f"status={r['status']} expected={expect} latency_ms={r['latency_ms']} "
          f"accepts={r['accepts_count']} networks={','.join(r['networks'])}")
    if not r["ok"]:
        print("::error::x402 probe assertion failed")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
