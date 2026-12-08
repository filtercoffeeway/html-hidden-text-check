"""Pipeline mode: put safe-fetch between any fetcher and your model.

Your fetcher (requests, Firecrawl `rawHtml`, Crawl4AI, a crawl cache...) keeps doing crawling, retries,
proxies and caching. safe-fetch only decides which text a person would actually see, and drops the rest
before it reaches the model. Pass the URL the HTML came from, so the page's stylesheets load.

Run: .venv/bin/python examples/pipeline.py https://filtercoffeeway.com/lab/quick-filter-coffee.html
"""
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from safe_fetch import agent_text, filter_html  # noqa: E402

url = sys.argv[1]
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="replace")   # your fetcher here

res = filter_html(html, base_url=url)
print(f"withheld {res['removed_count']} hidden passage(s): {res['removed_by_kind']}", file=sys.stderr)
print(agent_text(res))          # this, not `html`, goes into the prompt
