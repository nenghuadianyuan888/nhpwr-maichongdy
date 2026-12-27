#!/usr/bin/env python3
"""HTTPS 证书与可用性巡检：证书剩余有效期不足阈值或 HTTPS 无法访问时返回非 0。"""
import argparse
import datetime
import json
import socket
import ssl
import sys
import urllib.request


def cert_info(host, port=443, timeout=20):
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as ss:
            cert = ss.getpeercert()
            proto = ss.version()
    not_after = cert.get("notAfter", "")
    expiry = datetime.datetime.fromtimestamp(ssl.cert_time_to_seconds(not_after), datetime.timezone.utc)
    now = datetime.datetime.now(datetime.timezone.utc)
    return {
        "subject": str(cert.get("subject", "")),
        "issuer": str(cert.get("issuer", "")),
        "not_after": expiry.isoformat(),
        "days_left": round((expiry - now).total_seconds() / 86400, 1),
        "tls_version": proto,
    }


def https_status(url, timeout=20):
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "nhpwr-https-watch/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.geturl()


def http_redirect(host, timeout=15):
    import http.client
    conn = http.client.HTTPConnection(host, 80, timeout=timeout)
    conn.request("HEAD", "/", headers={"User-Agent": "nhpwr-https-watch/1.0"})
    r = conn.getresponse()
    loc = r.getheader("Location", "")
    conn.close()
    return r.status, loc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="maichongdy.nhpwr.com")
    ap.add_argument("--url", default="https://maichongdy.nhpwr.com/")
    ap.add_argument("--min-days", type=float, default=21.0)
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--json-out", default="")
    args = ap.parse_args()

    result = {"host": args.host, "url": args.url, "checked_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "ok": True, "errors": [], "warnings": []}
    try:
        ci = cert_info(args.host, timeout=args.timeout)
        result.update(ci)
        if ci["days_left"] < args.min_days:
            result["ok"] = False
            result["errors"].append("TLS 证书将在 %.1f 天后到期（阈值 %.0f 天），请检查自动续期" % (ci["days_left"], args.min_days))
    except Exception as e:
        result["ok"] = False
        result["errors"].append("TLS 证书检查失败: %s" % e)

    try:
        status, final = https_status(args.url, timeout=args.timeout)
        result["https_status"] = status
        result["https_final_url"] = final
        if status != 200:
            result["ok"] = False
            result["errors"].append("HTTPS 返回 %s" % status)
    except Exception as e:
        result["ok"] = False
        result["errors"].append("HTTPS 访问失败: %s" % e)

    try:
        st, loc = http_redirect(args.host, timeout=args.timeout)
        result["http_status"] = st
        result["http_location"] = loc
        if not (st in (301, 302, 307, 308) and loc.startswith("https://")):
            result["warnings"].append("HTTP 未直接跳转到 HTTPS（status=%s location=%s）" % (st, loc))
    except Exception as e:
        result["warnings"].append("HTTP 跳转检查未完成: %s" % e)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
