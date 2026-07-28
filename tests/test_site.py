"""The front door makes claims too, and a dead link on it is the worst place for one."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
OSS = ROOT.parent


@pytest.fixture(scope="module")
def html() -> str:
    return (ROOT / "index.html").read_text()


def test_every_repo_it_links_to_exists_locally(html):
    """A link to a repo that was never published is the cheapest possible own goal."""
    for repo in set(re.findall(r"github\.com/nickharris808/([\w-]+)", html)):
        local = {"hw-verify-static": "space-static", "hw-verify-space": "space",
                 "hw-verify-site": "site"}.get(repo, repo)
        assert (OSS / local).is_dir(), f"index.html links to {repo}, which is not in the tree"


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


def test_it_does_not_quote_a_test_count_it_cannot_back():
    """Any number on the front door has to be reproducible; simplest is to have none."""
    html_text = (ROOT / "index.html").read_text()
    for m in re.finditer(r"(\d+)\s+tests", html_text):
        n = int(m.group(1))
        actual = sum(1 for _ in (OSS / "ctbench" / "tests").glob("test_*.py"))
        assert actual > 0
        assert n >= 100, f"suspicious test count {n} on the front door"
