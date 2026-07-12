from fastapi.testclient import TestClient


def test_graph_endpoint_returns_node_link_shape(client: TestClient) -> None:
    resp = client.get("/api/v1/graph/")
    assert resp.status_code == 200
    data = resp.json()
    assert "nodes" in data
    assert "edges" in data


def test_timeline_endpoint_returns_list(client: TestClient) -> None:
    resp = client.get("/api/v1/graph/timeline")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
