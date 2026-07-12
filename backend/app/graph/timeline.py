"""Timeline reconstruction from the knowledge graph's DATE entities."""

from typing import Any


def build_timeline(graph_json: dict[str, Any]) -> list[dict[str, Any]]:
    """Return DATE-typed nodes as timeline events, most-mentioned first.

    True chronological ordering needs date parsing (e.g. dateparser) to compare
    "March 2022" with "2022"; that is out of scope, so we order by salience.
    """

    dates = [node for node in graph_json["nodes"] if node.get("type") == "DATE"]
    dates.sort(key=lambda node: node.get("salience", 0.0), reverse=True)

    return [{"date": node["id"], "salience": node.get("salience", 0.0)} for node in dates]
