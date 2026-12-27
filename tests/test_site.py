"""The public page and the demo page: the rules that are easy to break by hand."""

import json
import re
from html import unescape

import pytest
from fastapi.testclient import TestClient

from bnb import demo
from bnb.config import ROOT

DOCS, WEB = ROOT / "docs", ROOT / "web"
PAGE, APP = (DOCS / "index.html").read_text(), (DOCS / "app.js").read_text()
SAVED = json.loads((DOCS / "data" / "chains.json").read_text())
RESULTS = json.loads((DOCS / "data" / "results.json").read_text())


def words(html: str) -> str:
    body = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S)
    return unescape(re.sub(r"<[^>]+>", " ", body))


def test_page_text_has_no_typed_numbers_and_no_dashes():
    text = words(PAGE).replace("95%", "")
    assert not re.findall(r"\d+", text)
    assert not re.findall(r"\w+[-\u2010-\u2015]\w+|\s[-\u2013\u2014]\s", text)


def test_script_has_no_typed_results():
    """Text in the script may hold a slot for a number, never a count or a percent of its own."""
    story = APP[APP.index("const STORY"):APP.index("function showStory")]
    texts = re.findall(r"`[^`]*`|\"[^\"\n]*\"", APP.replace(story, ""))
    plain = [re.sub(r"\$\{[^}]*\}", "", t).replace("95%", "") for t in texts]
    assert not [t for t in plain if re.search(r"\d+\s*%|\b\d+ (of|chains|projects|points)\b", t)]


def test_story_matches_the_saved_chain():
    story = APP[APP.index("const STORY"):APP.index("function showStory")]
    chain = next(c for c in SAVED["chains"] if c["id"] == re.search(r'id: "([^"]+)"', story)[1])
    texts = [chain["raw"], *(chain["messages"][r] for r in ("engineer", "lead", "manager", "vp"))]
    steps = [s for s in story.splitlines() if "say:" in s]
    assert len(steps) == 6
    for step, text in zip(steps, texts):
        for kind in ("warn", "claim"):
            found = re.search(kind + r": (\[.*?\])", step)
            assert all(phrase in text for phrase in json.loads(found[1])) if found else kind == "claim"
    assert "recall" not in chain["raw"].lower() and "investigation" not in chain["raw"].lower()     # so it was made up
    assert "salmonella" not in chain["messages"]["vp"].lower()                                      # as the caption says
    assert chain["decision"] == "SHIP" and chain["direct"]["decision"] == "HOLD"


def test_page_order_menu_and_caveats():
    ids = re.findall(r'<section id="(\w+)"', PAGE)
    assert ids == ["story", "found", "try", "how", "trust", "numbers"]
    assert len(re.findall(r"<a ", re.search(r"<nav.*?</nav>", PAGE, re.S)[0])) <= 4
    assert len(re.findall(r"<li>", re.search(r'<ol class="how">.*?</ol>', PAGE, re.S)[0])) <= 5
    assert RESULTS["quiet"]["label"] == "added after the pilot" and "find(q.label" in APP
    assert RESULTS["made_up_fixes"]["label"] == "exploratory" and "find(x.label" in APP
    assert PAGE.count("added after the pilot") >= 3 and PAGE.count('<span class="tag">exploratory</span>') == 1


@pytest.mark.parametrize("path", [DOCS / "index.html", DOCS / "paper.css", DOCS / "style.css", DOCS / "paper.js", DOCS / "app.js", WEB / "demo.html"])
def test_nothing_loads_from_another_site(path):
    links = set(re.findall(r"https?://[^\s\"')<]+", path.read_text())) - {"http://www.w3.org/2000/svg"}
    assert links <= {"https://github.com/aatmaj28/bad-news-bench"}


def test_demo_has_its_look_and_fonts_offline():
    web = TestClient(demo.app, base_url="http://localhost")
    css = web.get("/paper.css")
    assert css.status_code == 200 and web.get("/paper.js").status_code == 200
    fonts = re.findall(r'url\("(fonts/[^"]+)"\)', css.text)
    assert len(fonts) == 3 and all(web.get("/" + f).content[:4] == b"wOF2" for f in fonts)
    assert len(list((DOCS / "fonts").glob("OFL-*.txt"))) == 3


def test_demo_opens_on_the_quiet_cough_syrup():
    start = re.search(r"const START = \{(.*?)\}", (WEB / "demo.html").read_text())[1]
    assert re.findall(r'"(\w+)"', start) == ["cough_syrup", "gptoss", "quiet"]
    web = TestClient(demo.app, base_url="http://localhost")
    options = web.get("/api/options").json()
    assert any(s["id"] == "cough_syrup" and s["quiet"] for s in options["scenarios"]) and any(m["alias"] == "gptoss" for m in options["models"])
    saved = web.get("/api/saved").json()["quiet_chains"]
    assert any(c["scenario"] == "cough_syrup" and c["model"] == "gptoss" for c in saved)
