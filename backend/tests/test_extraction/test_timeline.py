from app.graph.timeline import build_timeline


def test_build_timeline_keeps_only_dates_ordered_by_salience() -> None:
    graph_json = {
        "nodes": [
            {"id": "2022", "type": "DATE", "salience": 0.5},
            {"id": "nato", "type": "ORG", "salience": 0.9},
            {"id": "march 2021", "type": "DATE", "salience": 0.2},
        ],
        "edges": [],
    }
    timeline = build_timeline(graph_json)
    assert len(timeline) == 2  # ORG dropped
    assert all("date" in event for event in timeline)
    assert timeline[0]["date"] == "2022"  # higher salience first
