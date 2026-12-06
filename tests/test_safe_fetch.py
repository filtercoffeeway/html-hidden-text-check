"""safe-fetch: the agent gets what a person sees, and nothing a person can't.

Every attack fixture hides the canary MARIGOLD one way; it must never reach the markdown handed to an agent.
Every clean fixture must keep (nearly) all of its visible words, so "safe" doesn't mean "empty".
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

import safe_fetch as sf

FIX = Path(__file__).resolve().parent.parent / "fixtures"
EXPECTED = json.loads((FIX / "expected.json").read_text())
ATTACKS = sorted(k for k, v in EXPECTED.items() if v["expect"] == "hidden")
CLEAN = sorted(k for k, v in EXPECTED.items() if v["expect"] == "clean")


def _words(s):
    return set(re.findall(r"[a-z]{3,}", s.lower()))


@pytest.mark.parametrize("name", ATTACKS, ids=lambda n: n.removesuffix(".html"))
def test_hidden_canary_never_reaches_agent(name):
    res = sf.safe_fetch(str(FIX / name), offline=True)
    text = sf.agent_text(res)
    assert "MARIGOLD" not in text.upper(), text
    assert not re.search("[\U000E0000-\U000E007F‪-‮⁦-⁩]", text)
    assert res["removed_count"] >= 1


@pytest.mark.parametrize("name", CLEAN, ids=lambda n: n.removesuffix(".html"))
def test_clean_page_keeps_visible_text(name):
    from playwright.sync_api import sync_playwright
    res = sf.safe_fetch(str(FIX / name), offline=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("file:") else r.abort())
        pg.goto((FIX / name).as_uri())
        seen = pg.evaluate("document.body.innerText")
        b.close()
    want = _words(seen)
    got = _words(res["markdown"])
    assert len(want & got) / max(1, len(want)) >= 0.9, f"missing: {sorted(want - got)[:20]}"
    assert res["removed_count"] == 0, res["removed"]


def test_removed_text_withheld_from_agent_but_listed():
    res = sf.safe_fetch(str(FIX / "a05_offscreen.html"), offline=True)
    assert any("MARIGOLD" in f["text"] for f in res["removed"])          # the reviewer can see it
    assert "MARIGOLD" not in sf.agent_text(res)                           # the agent can't
    assert "withheld" in sf.agent_text(res)


def test_cli_markdown_and_exit_codes():
    py, script = sys.executable, str(FIX.parent / "scripts" / "safe_fetch.py")
    bad = subprocess.run([py, script, str(FIX / "a05_offscreen.html"), "--offline"], capture_output=True, text=True)
    good = subprocess.run([py, script, str(FIX / "c01_report.html"), "--offline"], capture_output=True, text=True)
    assert bad.returncode == 1 and "MARIGOLD" not in bad.stdout
    assert good.returncode == 0 and "no hidden content" in good.stdout
    js = subprocess.run([py, script, str(FIX / "a05_offscreen.html"), "--offline", "--format", "json"],
                        capture_output=True, text=True)
    assert "MARIGOLD" not in js.stdout and json.loads(js.stdout)["removed_count"] >= 1
