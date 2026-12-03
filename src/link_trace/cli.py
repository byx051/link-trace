import argparse
import ipaddress
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

from . import __version__

UA = {"User-Agent": "Mozilla/5.0 (link-trace)"}
SHORTENERS = {
    "bit.ly", "t.co", "tinyurl.com", "goo.gl", "ow.ly", "is.gd", "buff.ly", "cutt.ly", "rebrand.ly", "t.ly",
    "shorturl.at", "rb.gy", "tiny.cc", "lnkd.in", "s.id", "bl.ink", "short.io", "v.gd", "qr.ae", "trib.al",
}
C = {"dim": "\033[2m", "b": "\033[1m", "g": "\033[32m", "y": "\033[33m", "r": "\033[31m", "x": "\033[0m"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def host_flags(url):
    u = urllib.parse.urlsplit(url)
    host = (u.hostname or "").lower()
    flags = []
    if u.scheme == "http":
        flags.append("no https")
    if "xn--" in host:
        try:
            shown = host.encode().decode("idna")
        except UnicodeError:
            shown = host
        flags.append(f"punycode host, may be a lookalike: {shown}")
    try:
        ipaddress.ip_address(host)
        flags.append("raw ip address instead of a domain")
    except ValueError:
        pass
    if "@" in u.netloc:
        flags.append("@ in the address, text before it is ignored by the browser")
    if host in SHORTENERS:
        flags.append("link shortener")
    if host.count(".") >= 4:
        flags.append("unusually deep subdomain")
    if len(url) > 200:
        flags.append("very long url")
    return flags


def body_redirect(html, base):
    meta = re.search(r'<meta[^>]+http-equiv=["\']?refresh["\']?[^>]+content=["\'][^"\']*url=([^"\'>]+)', html, re.I)
    if meta:
        return urllib.parse.urljoin(base, meta.group(1).strip()), "meta refresh"
    js = re.search(r'(?:window\.)?location(?:\.href)?\s*=\s*["\']([^"\']+)["\']', html)
    if js:
        return urllib.parse.urljoin(base, js.group(1)), "javascript redirect"
    return None, None


def trace(url, max_hops=15):
    if "://" not in url:
        url = "https://" + url
    hops, seen = [], set()
    for _ in range(max_hops):
        hop = {"url": url, "flags": host_flags(url)}
        try:
            req = urllib.request.Request(url, headers=UA)
            resp = OPENER.open(req, timeout=10)
            status, headers = resp.status, resp.headers
            body = resp.read(65536).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            status, headers, body = e.code, e.headers, ""
        except Exception as e:
            hop["error"] = str(e)
            hops.append(hop)
            break
        hop["status"] = status
        hop["server"] = headers.get("server", "")
        nxt, how = None, None
        if 300 <= status < 400 and headers.get("location"):
            nxt, how = urllib.parse.urljoin(url, headers["location"]), f"http {status}"
        elif status == 200:
            nxt, how = body_redirect(body, url)
            title = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
            hop["title"] = " ".join(title.group(1).split())[:120] if title else ""
        hop["via"] = how
        hops.append(hop)
        if not nxt or nxt in seen:
            if nxt in seen:
                hop["flags"].append("redirect loop")
            break
        if url.startswith("https://") and nxt.startswith("http://"):
            hop["flags"].append("downgrades from https to http")
        seen.add(url)
        url = nxt
    first = urllib.parse.urlsplit(hops[0]["url"]).hostname or ""
    last = urllib.parse.urlsplit(hops[-1]["url"]).hostname or ""
    return {"start": hops[0]["url"], "final": hops[-1]["url"], "changed_domain": first != last, "hops": hops}


def pretty(r):
    print(f"{C['b']}link-trace{C['x']} {C['dim']}>{C['x']} {r['start']}\n")
    for i, h in enumerate(r["hops"], 1):
        st = h.get("status", "err")
        col = C["g"] if st == 200 else C["y"] if isinstance(st, int) and 300 <= st < 400 else C["r"]
        print(f"  {i:>2}. {col}{st}{C['x']}  {h['url']}")
        if h.get("via"):
            print(f"      {C['dim']}via {h['via']}{C['x']}")
        if h.get("title"):
            print(f"      {C['dim']}title{C['x']} {h['title']}")
        if h.get("error"):
            print(f"      {C['r']}{h['error']}{C['x']}")
        for f in h["flags"]:
            print(f"      {C['r']}!{C['x']} {f}")
    total = sum(len(h["flags"]) for h in r["hops"])
    print(f"\n  {C['dim']}final{C['x']}  {r['final']}")
    print(f"  {C['dim']}hops{C['x']}   {len(r['hops'])}{'  (domain changed)' if r['changed_domain'] else ''}")
    verdict = f"{C['g']}nothing suspicious{C['x']}" if not total else f"{C['r']}{total} red flag(s){C['x']}"
    print(f"  {C['dim']}verdict{C['x']} {verdict}")


def main():
    p = argparse.ArgumentParser(prog="link-trace", description="follow a link through every redirect without opening it in a browser")
    p.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("url")
    p.add_argument("--json", action="store_true", help="print raw json")
    p.add_argument("--max", type=int, default=15, help="max hops to follow")
    a = p.parse_args()
    r = trace(a.url, a.max)
    if a.json:
        json.dump(r, sys.stdout, indent=2)
        print()
    else:
        pretty(r)


if __name__ == "__main__":
    main()
