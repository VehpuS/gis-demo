def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_terracotta_is_mounted_unchanged(client):
    response = client.get("/tc/datasets")
    assert response.status_code == 200
    assert response.json()["datasets"] == []
    assert client.get("/tc/keys").json()["keys"][0]["key"] == "group"


def test_openapi_lists_catalog_routes(client):
    paths = client.get("/api/openapi.json").json()["paths"]
    assert "/api/layers" in paths
    assert "/api/sources" in paths
