"""Replace one generated block inside docs/evaluation.md, leaving the prose around it.

Each eval script owns exactly one block between `<!-- {name}:start -->` and
`<!-- {name}:end -->`, so regenerating RAGAS scores can't wipe the retrieval table
(and vice versa) and hand-written methodology/caveats survive every run.
"""


def replace_block(text: str, name: str, body: str) -> str:
    """Swap the content between the named markers; raise if either marker is missing."""

    start_marker = f"<!-- {name}:start -->"
    end_marker = f"<!-- {name}:end -->"
    if start_marker not in text or end_marker not in text:
        raise ValueError(f"markers for block {name!r} not found")

    start = text.index(start_marker) + len(start_marker)
    end = text.index(end_marker)
    if end < start:
        raise ValueError(f"end marker precedes start marker for block {name!r}")

    return f"{text[:start]}\n{body}\n{text[end:]}"
