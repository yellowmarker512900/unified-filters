#!/usr/bin/env python3
"""Build a desktop uBlock Origin supplement, without weakening unique filters."""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import hashlib
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

SOURCES = {
    "Yokoffing Privacy Essentials": "https://raw.githubusercontent.com/yokoffing/filterlists/main/privacy_essentials.txt",
    "Yokoffing Annoyances": "https://raw.githubusercontent.com/yokoffing/filterlists/main/annoyance_list.txt",
    "Yokoffing Third-party Fonts": "https://raw.githubusercontent.com/yokoffing/filterlists/main/block_third_party_fonts.txt",
    "Yokoffing Click2Load": "https://raw.githubusercontent.com/yokoffing/filterlists/main/click2load.txt",
    "Dandelion Sprout URL Shortener": "https://raw.githubusercontent.com/DandelionSprout/adfilt/master/LegitimateURLShortener.txt",
    "HaGeZi Spam TLDs": "https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/spam-tlds-ublock.txt",
    "Dandelion Sprout Anti-Malware": "https://raw.githubusercontent.com/DandelionSprout/adfilt/master/Dandelion%20Sprout%27s%20Anti-Malware%20List.txt",
    "iam-py-test Anti-Malware": "https://raw.githubusercontent.com/iam-py-test/my_filters_001/main/antimalware.txt",
    "ClearURLs for uBO (deprecated, unique rules retained)": "https://raw.githubusercontent.com/DandelionSprout/adfilt/master/ClearURLs%20for%20uBo/clear_urls_uboified.txt",
    "Fanboy Cookie Monster": "https://fanboy.co.nz/fanboy-cookiemonster.txt",
}
# Exact active desktop subscriptions reported by the owner. AI Widgets is off.
U = "https://ublockorigin.github.io/uAssets/"
BASELINE = {
    **{f"uBlock {name}": U + f"filters/{file}.txt" for name, file in [
        ("Ads", "filters"), ("Badware", "badware"), ("Privacy", "privacy"),
        ("Quick fixes", "quick-fixes"), ("Unbreak", "unbreak"),
        ("Cookie Notices", "annoyances-cookies"), ("Annoyances", "annoyances"),
        ("URL Tracking", "privacy-removeparam")]},
    **{name: U + f"thirdparties/{file}.txt" for name, file in [
        ("EasyList", "easylist"), ("EasyPrivacy", "easyprivacy"),
        ("EasyList Cookie Notices", "easylist-cookies"),
        ("EasyList Social Widgets", "easylist-social"),
        ("EasyList Other Annoyances", "easylist-annoyances"),
        ("EasyList Chat Widgets", "easylist-chat"),
        ("EasyList Newsletter Notices", "easylist-newsletters"),
        ("EasyList Notifications", "easylist-notifications")]},
    "Online Malicious URL Blocklist": "https://malware-filter.gitlab.io/urlhaus-filter/urlhaus-filter-vivaldi-online.txt",
    "Phishing URL Blocklist": "https://malware-filter.gitlab.io/phishing-filter/phishing-filter.txt",
    "Peter Lowe": "https://pgl.yoyo.org/adservers/serverlist.php?hostformat=hosts&showintro=1&mimetype=plaintext",
    "EasyList Germany": "https://easylist.to/easylistgermany/easylistgermany.txt",
}
# Do not introduce the formerly ignored, unrelated anti-paywall include.
OMIT = {"https://raw.githubusercontent.com/yokoffing/filterlists/main/antipaywall_filters_without_element_hiding.txt"}
CREDITS = {
    "yokoffing/filterlists": "https://github.com/yokoffing/filterlists",
    "DandelionSprout/adfilt": "https://github.com/DandelionSprout/adfilt/blob/master/LICENSE.md",
    "hagezi/dns-blocklists": "https://github.com/hagezi/dns-blocklists/blob/main/LICENSE",
    "iam-py-test/my_filters_001": "https://github.com/iam-py-test/my_filters_001",
    "fanboy.co.nz": "https://creativecommons.org/licenses/by/3.0/",
}
ALLOWED_HOSTS = {urllib.parse.urlsplit(u).hostname for u in [*SOURCES.values(), *BASELINE.values()]}
HEADER = re.compile(r"^\[Adblock(?: Plus)?(?: [^\]]*)?\]$", re.I)
META = re.compile(r"^!\s*(?:title|description|homepage|version|expires|checksum|last modified|updated|author|redirect)\s*:", re.I)
COMMENT = re.compile(r"^(?:!|#(?:\s|$))")
DIRECTIVE = re.compile(r"^!#(if|else|endif|include)(?:\s+(.*))?$")
HOST_RULE = re.compile(r"^(?:0\.0\.0\.0|127\.0\.0\.1)\s+([A-Za-z0-9._-]+)(?:\s+#.*)?$")
MAX_FILE = 20 * 1024 * 1024

def valid_url(url):
    p = urllib.parse.urlsplit(url)
    if (p.scheme != "https" or p.hostname not in ALLOWED_HOSTS
        or p.username or p.password or p.port or p.fragment):
        raise ValueError("unapproved source URL")
    return url

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        valid_url(newurl)
        # Do not silently relocate a list; includes must resolve against its own source.
        if urllib.parse.urlsplit(req.full_url).hostname != urllib.parse.urlsplit(newurl).hostname:
            raise ValueError("cross-host redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def download(url):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), SafeRedirect())
    req = urllib.request.Request(valid_url(url), headers={"User-Agent": "EssentialsLightPC/2.0"})
    with opener.open(req, timeout=30) as f:
        valid_url(f.url)
        data = f.read(MAX_FILE + 1)
    if len(data) > MAX_FILE or len(data) < 80:
        raise ValueError("unexpected source size")
    s = data.decode("utf-8-sig")
    if "\x00" in s or re.search(r"(?is)^\s*<(?:!doctype|html|head|body|xml)", s):
        raise ValueError("not a plaintext filter list")
    return s

def include_url(parent, relative):
    p = urllib.parse.urlsplit(relative)
    decoded = urllib.parse.unquote(p.path)
    if (p.scheme or p.netloc or p.query or p.fragment or decoded.startswith("/")
        or "\\" in decoded or any(x in (".", "..") for x in decoded.split("/"))):
        raise ValueError("unsupported include location")
    target = urllib.parse.urljoin(parent, urllib.parse.quote(decoded, safe="/%"))
    return valid_url(target)

def parse(url, load, outer=(), chain=(), omit=frozenset()):
    """Yield (kind, text, conditional context); inline includes in original order."""
    if url in chain or len(chain) >= 8:
        raise ValueError("include cycle/depth")
    stack = list(outer)
    start = len(stack)
    branches = []
    for raw in load(url).splitlines():
        line = raw.strip().lstrip("\ufeff")
        if not line or HEADER.fullmatch(line):
            continue
        if line.startswith("!#"):
            m = DIRECTIVE.fullmatch(line)
            if not m:
                raise ValueError("unsupported preprocessing directive: " + line[:100])
            cmd, arg = m.groups()
            if cmd == "if":
                if not arg:
                    raise ValueError("empty if")
                stack.append((arg.strip(), True))
                branches.append(False)
                yield "directive", line, tuple(stack)
            elif cmd == "else":
                if arg or len(stack) <= start or branches[-1]:
                    raise ValueError("unexpected else")
                branches[-1] = True
                stack[-1] = (stack[-1][0], False)
                yield "directive", line, tuple(stack)
            elif cmd == "endif":
                if arg or len(stack) <= start:
                    raise ValueError("unexpected endif")
                stack.pop()
                branches.pop()
                yield "directive", line, tuple(stack)
            else:
                if not arg:
                    raise ValueError("empty include")
                target = include_url(url, arg.strip())
                if target in omit:
                    yield "comment", "! Optional anti-paywall include intentionally not imported: " + target, tuple(stack)
                else:
                    yield "comment", "! Begin included source: " + target, tuple(stack)
                    yield from parse(target, load, tuple(stack), chain + (url,), omit)
                    yield "comment", "! End included source: " + target, tuple(stack)
            continue
        if COMMENT.match(line):
            # Preserve source attribution and comments, but not misleading combined-list metadata.
            if META.match(line):
                line = "! Upstream " + line.lstrip("!").strip()
            elif line.startswith("#"):
                line = "! " + line
            yield "comment", line, tuple(stack)
            continue
        if line.startswith("[Adblock") or re.match(r"(?i)^<(?:html|!doctype|body)", line):
            raise ValueError("invalid embedded header")
        yield "rule", line, tuple(stack)
    if len(stack) != start:
        raise ValueError("unbalanced if")

def covered(index, rule, scope):
    # A rule is redundant only when identical text occurs with equal or weaker
    # syntactic conditions. Never equate different patterns or exceptions.
    context = frozenset(scope)
    return any(s <= context for s in index.get(rule, ()))

def add(index, rule, scope):
    context = frozenset(scope)
    old = index[rule]
    if not any(s <= context for s in old):
        index[rule] = {s for s in old if not context < s} | {context}

def build(load, sources=SOURCES, baseline=BASELINE):
    index = collections.defaultdict(set)
    baseline_count = 0
    for name, url in baseline.items():
        count = 0
        for kind, line, scope in parse(url, load):
            if kind != "rule":
                continue
            add(index, line, scope)
            count += 1
        if not count:
            raise ValueError("empty baseline: " + name)
        baseline_count += count
    # Collect first, so a later unconditional rule can also cover an earlier
    # conditional duplicate. Keep the original source order and directives.
    parsed = {}
    available = collections.defaultdict(set)
    for name, url in sources.items():
        events = parsed[name] = list(parse(url, load, omit=OMIT))
        for kind, line, scope in events:
            if kind == "rule" and not covered(index, line, scope):
                add(available, line, scope)
    seen = collections.defaultdict(set)
    lines = ["[Adblock Plus 2.0]", "! Title: Essentials Light PC Filterlist",
             "! Description: Supplemental privacy, comfort and security filters for desktop uBlock Origin.",
             "! Homepage: https://github.com/yellowmarker512900/unified-filters",
             "! Expires: 1 day",
             "! Requires the baseline subscriptions documented in docs/essentials-light-pc.md.",
             "! Generated from upstream lists; exact rule/context deduplication only.",
             "! Upstream attribution and licence links are retained; source licences apply."]
    stats = []
    all_rules = []
    for name, url in sources.items():
        lines.extend(["", "! ===== " + name + " =====", "! Source: " + url])
        for key, link in CREDITS.items():
            if key in url:
                lines.append("! Upstream project/licence: " + link)
        c = collections.Counter()
        for kind, line, scope in parsed[name]:
            if kind != "rule":
                lines.append(line)
                c[kind] += 1
                continue
            c["input"] += 1
            all_rules.append((line, scope))
            if covered(index, line, scope):
                c["baseline_duplicate"] += 1
            elif frozenset(scope) not in available[line] or covered(seen, line, scope):
                c["local_duplicate"] += 1
            else:
                # A line may only be removed when coverage was demonstrated above.
                add(seen, line, scope)
                lines.append(line)
                c["kept"] += 1
        if not c["input"]:
            raise ValueError("empty source: " + name)
        stats.append({"source": name, **c})
    # Proof of coverage: each original entry survives directly or through an identical,
    # applicable baseline entry. No claim about runtime behavior of different rules.
    if any(not (covered(index, r, s) or covered(seen, r, s)) for r, s in all_rules):
        raise AssertionError("coverage regression")
    output = "\n".join(lines).rstrip() + "\n"
    report = {"baseline_rules": baseline_count, "sources": stats,
              "input": sum(c["input"] for c in stats),
              "kept": sum(c.get("kept", 0) for c in stats),
              "baseline_duplicates": sum(c.get("baseline_duplicate", 0) for c in stats),
              "local_duplicates": sum(c.get("local_duplicate", 0) for c in stats),
              "bytes": len(output.encode("utf-8")),
              "coverage": "exact text and condition coverage checked"}
    return output, report

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("filters/essentials_light_pc.txt"))
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    cache = {}
    urls = list(dict.fromkeys([*SOURCES.values(), *BASELINE.values()]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for url, data in zip(urls, pool.map(download, urls)):
            cache[url] = data
    def load(url):
        if url not in cache:
            if len(cache) >= 100:
                raise ValueError("source count limit")
            cache[url] = download(url)
        return cache[url]
    output, report = build(load)
    # Test the generated structure again (no residual includes or nested headers).
    check = list(parse(next(iter(SOURCES.values())), lambda _: output))
    if sum(k == "rule" for k, _, _ in check) != report["kept"]:
        raise AssertionError("generated rule count mismatch")
    if any(k == "directive" and l.startswith("!#include") for k, l, _ in check):
        raise AssertionError("unresolved include")
    if not report["kept"] or report["kept"] > 150_000:
        raise ValueError("unexpected output rule count")
    report["source_sha256"] = {u: hashlib.sha256(s.encode("utf-8")).hexdigest() for u, s in cache.items()}
    # No timestamp-only churn; data changes are the version.
    tmp = args.output.with_name(args.output.name + ".tmp")
    tmp.write_text(output, encoding="utf-8", newline="\n")
    tmp.replace(args.output)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "source_sha256"}, ensure_ascii=True))

if __name__ == "__main__":
    main()
