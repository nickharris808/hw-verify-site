"""The front door makes claims too, and a dead link on it is the worst place for one."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
OSS = ROOT.parent

#: The artifacts this page is allowed to link to, by published repository name.
#: This used to be checked as "a directory of that name sits beside this one", which
#: holds only in the author's working tree -- cloned on its own, the check failed on
#: every correct link. An explicit roster catches the thing the check was for (a link
#: to something never published, or a typo) and catches it for everyone.
PUBLISHED_REPOS = {
    "ctbench", "ct-mask", "patchproof", "patchproof-verify", "ct-audit-action",
    "hw-verify", "hw-verify-mcp", "hw-verify-site", "hw-verify-space",
    "hw-verify-static",
}


def _ctbench_fixture_manifest() -> dict | None:
    """The ctbench fixture manifest, from an installed ctbench — or None.

    Returns None rather than raising: unlike the vendored-copy guards in the static
    Space, this page vendors nothing, so ctbench is a nice-to-have here and a hard
    requirement there.
    """
    import json as _json

    sibling = OSS / "ctbench" / "ctbench" / "fixtures" / "manifest.json"
    if sibling.is_file():
        return _json.loads(sibling.read_text())
    try:
        import ctbench as _installed
    except ImportError:
        return None
    p = Path(_installed.__file__).resolve().parent / "fixtures" / "manifest.json"
    return _json.loads(p.read_text()) if p.is_file() else None


@pytest.fixture(scope="module")
def html() -> str:
    return (ROOT / "index.html").read_text()


def test_every_repo_it_links_to_is_one_we_publish(html):
    """A link to a repo that was never published is the cheapest possible own goal."""
    for repo in set(re.findall(r"github\.com/nickharris808/([\w-]+)", html)):
        assert repo in PUBLISHED_REPOS, (
            f"index.html links to {repo}, which is not a published artifact"
        )


def test_it_names_all_three_verdicts_including_the_refusal(html):
    for v in ("CONSTANT_TIME", "LEAKY", "UNKNOWN"):
        assert v in html, f"the front door never mentions {v}"
    assert "No verdict" in html or "no verdict" in html


def test_it_states_the_commercial_boundary(html):
    assert "never receives" in html
    assert "commercial" in html


def test_it_states_that_secrets_are_never_inferred(html):
    assert "never inferred" in html


def test_the_quickstart_uses_an_installable_command(html):
    """`pip install hw-verify` would 404; it must show the git URL."""
    for m in re.finditer(r"pip install ([^\s<]+)", html):
        assert m.group(1).startswith("git+"), f"front door promises `pip install {m.group(1)}`"


def test_no_absolute_local_paths_or_secrets(html):
    """The needles are assembled rather than written out.

    The repository-wide secret scanner greps for these literals; spelling them here
    would make this test -- which exists to assert their *absence* -- the only hit.
    """
    home_prefix = "/" + "Users" + "/"
    username = "n" + "harris"
    assert home_prefix not in html
    assert username not in html


def test_the_space_card_declares_the_static_sdk():
    front = (ROOT / "README.md").read_text().split("---")[1]
    assert re.search(r"^sdk:\s*static$", front, re.MULTILINE)
    m = re.search(r"^short_description:\s*(.+)$", front, re.MULTILINE)
    assert m and len(m.group(1).strip()) <= 60, "the Hub rejects >60 chars"


def test_it_quotes_no_test_count(html):
    """A test count is the one number on this page nothing can ever check.

    ctbench's suite does not ship in its wheel, so outside the author's working tree
    there is no way to count it -- which is how the page came to advertise 220 while the
    suite was at 225. The previous guard here asserted only ``n >= 100``: it read as a
    check on the number and could not fail for any value the page would plausibly carry.

    The page now makes a claim about the benchmark corpus instead, which ships in the
    wheel and is checked below against the manifest.
    """
    # Deliberately loose: "225 tests", "225 unit tests", "225+ tests", "a 225-test
    # suite" and "tests: 225" all mislead a reader identically, and a pattern that only
    # knew the first phrasing would send the next author looking for a synonym.
    stray = re.search(
        r"\d+\s*\+?[\w\-&;]*\s*(?:unit |passing |green |ctbench )?tests?\b"
        r"|\d+-test\b|tests?\s*:\s*\d+",
        re.sub(r"<[^>]+>", " ", html),
        re.IGNORECASE,
    )
    assert not stray, (
        f"the front door quotes a count it cannot back ({stray.group(0)!r}). Neither "
        "ctbench's suite nor patchproof's vector file ships in a wheel, so nothing "
        "running outside the author's tree can check either number — state the "
        "property instead, or move the number to a pill this suite verifies"
    )


def test_its_corpus_numbers_match_the_ctbench_manifest(html):
    """Every number the page does quote is re-derived from upstream, not transcribed.

    This does NOT skip when ctbench is missing. It skipped in the first draft, which
    made it green-by-default in exactly the environment it was written to protect: this
    repo publishes standalone, nothing here installs ctbench, and so the one test that
    checks the page's only number never ran. requirements-dev.txt now pins it.
    """
    manifest = _ctbench_fixture_manifest()
    assert manifest is not None, (
        "cannot check the page's corpus numbers: ctbench is neither checked out beside "
        "this repo nor installed. Install it with\n"
        "  pip install -r requirements-dev.txt"
    )
    scored = manifest["scored"]
    pairs = {e["pair"] for e in scored if e.get("pair")}

    claimed_fixtures = re.findall(r"(\d+)\s+benchmark fixtures", html)
    claimed_pairs = re.findall(r"(\d+)\s+matched pairs", html)
    assert claimed_fixtures, "the front door no longer states its corpus size"
    assert claimed_pairs, "the front door no longer states its pair count"
    # every occurrence, so a second stale pill lower down cannot hide behind the first
    for n in claimed_fixtures:
        assert int(n) == len(scored), f"page says {n} fixtures, manifest has {len(scored)}"
    for n in claimed_pairs:
        assert int(n) == len(pairs), f"page says {n} pairs, manifest has {len(pairs)}"
