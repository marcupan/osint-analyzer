import pytest

from app.evaluation.docs_block import replace_block

DOC = """# Title
<!-- a:start -->
old a
<!-- a:end -->
prose
<!-- b:start -->
old b
<!-- b:end -->
"""


def test_replaces_only_the_named_block() -> None:
    out = replace_block(DOC, "b", "new b")
    assert "new b" in out
    assert "old b" not in out
    assert "old a" in out  # the other block is untouched
    assert "prose" in out


def test_is_idempotent() -> None:
    once = replace_block(DOC, "a", "x")
    assert replace_block(once, "a", "x") == once


def test_missing_markers_raise() -> None:
    with pytest.raises(ValueError):
        replace_block(DOC, "c", "x")


def test_swapped_markers_raise() -> None:
    with pytest.raises(ValueError):
        replace_block("<!-- a:end -->\n<!-- a:start -->", "a", "x")
