#!/usr/bin/env python3
import asyncio
import feedparser
import aiohttp
from backend.app.config import get_settings

settings = get_settings()

# Sources avec 0 articles en base
test_sources = [
    ("Naked Security", "https://nakedsecurity.sophos.com/feed/"),
    ("CERT-FR - Alertes", "https://www.cert.ssi.gouv.fr/alerte/feed"),
    ("CERT-FR - Avis", "https://www.cert.ssi.gouv.fr/avis/feed"),
    ("NIST NVD Recent CVEs", "https://nvd.nist.gov/feeds/xml/cve/misc/nvd-rss.xml"),
    ("ANSSI", "https://www.ssi.gouv.fr/feed/"),
]

async def test_feed(name, url):
    headers = {"User-Agent": settings.collect_user_agent}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    print(f"FAIL {name}: HTTP {resp.status}")
                    return
                raw = await resp.text()
                feed = feedparser.parse(raw)
                entry_count = len(feed.entries)
                print(f"OK {name}")
                print(f"   Entries: {entry_count}")
                if entry_count > 0:
                    first = feed.entries[0]
                    print(f"   First title: {first.get('title', 'no title')[:60]}")
                    print(f"   Has link: {bool(first.get('link'))}")
    except Exception as e:
        print(f"FAIL {name}: {type(e).__name__}: {e}")

async def main():
    for name, url in test_sources:
        await test_feed(name, url)
        print()

if __name__ == "__main__":
    asyncio.run(main())
