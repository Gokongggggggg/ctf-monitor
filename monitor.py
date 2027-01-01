#!/usr/bin/env python3
"""Daily monitor for a few web-security sites -> Discord, one channel per group.

Channels (each has its own webhook secret):
  - strellic:  https://str.lc/feed.xml                          (RSS, new posts)
  - jorian:    https://jorianwoltjer.com/blog/rss.xml           (RSS, new posts)
               https://book.jorianwoltjer.com/sitemap-pages.xml (new/changed pages via lastmod)
  - arkark:    github.com/arkark/my-ctf-challenges/challenges   (new folders)

Only sends to a channel when one of its sources has something new.
First run just saves a baseline.
"""

import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

STATE_FILE = Path(__file__).with_name("state.json")
WIB = timezone(timedelta(hours=7))
UA = {"User-Agent": "ctf-monitor/1.0"}
BOOK_DOMAIN = "https://book.jorianwoltjer.com"
BOOK_SITEMAP = BOOK_DOMAIN + "/sitemap-pages.xml"

CHANNELS = {
    "strellic": {"env": "DISCORD_WEBHOOK_STRELLIC", "sources": ["strellic"]},
    "jorian": {
        "env": "DISCORD_WEBHOOK_JORIAN",
        "sources": ["jorian_blog", "jorian_book"],
    },
    "arkark": {"env": "DISCORD_WEBHOOK_ARKARK", "sources": ["arkark"]},
}


def fetch(url, headers=None):
    h = dict(UA)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def parse_rss(xml_text):
    """Return [{'link': ..., 'title': ...}] for each <item>."""
    root = ET.fromstring(xml_text.encode("utf-8"))
    items = []
    for item in root.findall(".//item"):
        link = (item.findtext("link") or "").strip()
        title = (item.findtext("title") or "").strip()
        if link:
            items.append({"link": link, "title": title})
    return items


def fetch_book_pages():
    """Return {url: lastmod} from the GitBook sitemap."""
    root = ET.fromstring(fetch(BOOK_SITEMAP).encode("utf-8"))
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    pages = {}
    for url_el in root.findall("sm:url", ns):
        loc = (url_el.findtext("sm:loc", namespaces=ns) or "").strip()
        lastmod = (url_el.findtext("sm:lastmod", namespaces=ns) or "").strip()
        if loc:
            pages[loc] = lastmod
    return pages


def fetch_arkark_folders():
    """Return sorted folder names under challenges/."""
    headers = {}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.loads(
        fetch(
            "https://api.github.com/repos/arkark/my-ctf-challenges/contents/challenges",
            headers,
        )
    )
    return sorted(e["name"] for e in data if e.get("type") == "dir")


def build_message(sections):
    """sections: [(label, [markdown item, ...]), ...] -> one message under 2000 chars."""
    date = datetime.now(WIB).strftime("%d %b %Y")
    lines = [f"@everyone **Update baru ({date})**"]
    total = sum(len(items) for _, items in sections)
    added = 0
    for label, items in sections:
        header = f"**{label}**"
        block = []
        for item in items:
            if len("\n".join(lines + [header] + block + [f"- {item}"])) + 40 > 1950:
                break
            block.append(f"- {item}")
        if block:
            lines.append(header)
            lines.extend(block)
            added += len(block)
    if added < total:
        lines.append(f"... +{total - added} lagi")
    return "\n".join(lines)


def send_webhook(webhook_url, content):
    payload = {
        "username": "CTF Monitor",
        "content": content[:2000],
        "allowed_mentions": {"parse": ["everyone"]},
    }
    req = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={**UA, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()


def main():
    state = {}
    if STATE_FILE.exists():
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    new_state = dict(state)
    pending = []  # (source_key, label, items, current_state_value)

    # 1. strellic (RSS)
    try:
        items = parse_rss(fetch("https://str.lc/feed.xml"))
        current = [it["link"] for it in items]
        old = state.get("strellic")
        if old is None:
            new_state["strellic"] = current
        else:
            seen = set(old)
            fresh = [it for it in items if it["link"] not in seen]
            if fresh:
                pending.append(
                    (
                        "strellic",
                        "strellic",
                        [f"[{it['title']}]({it['link']})" for it in fresh],
                        current,
                    )
                )
            else:
                new_state["strellic"] = current
    except Exception as e:
        print(f"[error] strellic: {e}", file=sys.stderr)

    # 2. Jorian Woltjer blog (RSS)
    try:
        items = parse_rss(fetch("https://jorianwoltjer.com/blog/rss.xml"))
        current = [it["link"] for it in items]
        old = state.get("jorian_blog")
        if old is None:
            new_state["jorian_blog"] = current
        else:
            seen = set(old)
            fresh = [it for it in items if it["link"] not in seen]
            if fresh:
                pending.append(
                    (
                        "jorian_blog",
                        "Jorian Woltjer blog",
                        [f"[{it['title']}]({it['link']})" for it in fresh],
                        current,
                    )
                )
            else:
                new_state["jorian_blog"] = current
    except Exception as e:
        print(f"[error] jorian_blog: {e}", file=sys.stderr)

    # 3. Jorian Woltjer book (sitemap lastmod)
    try:
        pages = fetch_book_pages()
        old = state.get("jorian_book")
        if old is None:
            new_state["jorian_book"] = pages
        else:
            fresh = [u for u in pages if u not in old]
            updated = [u for u in pages if u in old and pages[u] != old[u]]
            lines = []
            for u in fresh:
                path = u.replace(BOOK_DOMAIN, "") or "/"
                lines.append(f"[{path}]({u}) (baru)")
            for u in sorted(updated, key=lambda x: pages[x], reverse=True):
                path = u.replace(BOOK_DOMAIN, "") or "/"
                lines.append(f"[{path}]({u}) (diubah {pages[u][:10]})")
            if lines:
                pending.append(("jorian_book", "Jorian Woltjer book", lines, pages))
            else:
                new_state["jorian_book"] = pages
    except Exception as e:
        print(f"[error] jorian_book: {e}", file=sys.stderr)

    # 4. arkark/my-ctf-challenges (new folders)
    try:
        folders = fetch_arkark_folders()
        old = state.get("arkark")
        if old is None:
            new_state["arkark"] = folders
        else:
            seen = set(old)
            fresh = [f for f in folders if f not in seen]
            if fresh:
                pending.append(
                    (
                        "arkark",
                        "arkark/my-ctf-challenges",
                        [f"`{f}`" for f in fresh],
                        folders,
                    )
                )
            else:
                new_state["arkark"] = folders
    except Exception as e:
        print(f"[error] arkark: {e}", file=sys.stderr)

    exit_code = 0
    for channel, conf in CHANNELS.items():
        entries = [p for p in pending if p[0] in conf["sources"]]
        if not entries:
            continue
        env_name = conf["env"]
        webhook = os.environ.get(env_name, "").strip()
        if not webhook:
            # Keep the old state for these sources so the update retries next run.
            print(
                f"[error] {env_name} is not set; state for {channel} not updated",
                file=sys.stderr,
            )
            exit_code = 1
            continue
        message = build_message([(label, items) for _, label, items, _ in entries])
        try:
            send_webhook(webhook, message)
        except Exception as e:
            print(
                f"[error] {channel} webhook failed: {e}; state not updated",
                file=sys.stderr,
            )
            exit_code = 1
            continue
        for key, _label, _items, current in entries:
            new_state[key] = current
        print(f"sent {channel} update:")
        print(message)

    if not pending:
        print("no changes")

    new_state["last_run"] = datetime.now(WIB).isoformat(timespec="seconds")
    STATE_FILE.write_text(
        json.dumps(new_state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
