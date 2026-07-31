def test_root_health_check(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_status_requires_api_key(client):
    resp = client.get("/status")
    assert resp.status_code == 401


def test_status_with_valid_key(client, api_key_headers):
    resp = client.get("/status", headers=api_key_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert "database_connected" in body
    assert body["database_connected"] is True


def test_keyword_crud_flow(client, api_key_headers):
    create_resp = client.post(
        "/keywords",
        json={"keyword": "express entry draw", "category": "express_entry"},
        headers=api_key_headers,
    )
    assert create_resp.status_code == 200
    keyword_id = create_resp.json()["id"]

    list_resp = client.get("/keywords", headers=api_key_headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    update_resp = client.put(
        f"/keywords/{keyword_id}",
        json={"keyword": "express entry draw", "category": "express_entry", "is_active": False},
        headers=api_key_headers,
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["is_active"] is False

    delete_resp = client.delete(f"/keywords/{keyword_id}", headers=api_key_headers)
    assert delete_resp.status_code == 200

    final_list = client.get("/keywords", headers=api_key_headers)
    assert final_list.json()["total"] == 0


def test_keyword_duplicate_returns_conflict(client, api_key_headers):
    payload = {"keyword": "study permit", "category": "temporary_residence"}
    first = client.post("/keywords", json=payload, headers=api_key_headers)
    assert first.status_code == 200

    second = client.post("/keywords", json=payload, headers=api_key_headers)
    assert second.status_code == 409


def test_news_list_empty(client, api_key_headers):
    resp = client.get("/news", headers=api_key_headers)
    assert resp.status_code == 200
    assert resp.json() == {"total": 0, "items": []}


def test_internal_links_crud(client, api_key_headers):
    create_resp = client.post(
        "/internal-links",
        json={"keyword": "CRS score", "url": "https://indcad.com/crs-calculator", "max_per_article": 1},
        headers=api_key_headers,
    )
    assert create_resp.status_code == 200
    link_id = create_resp.json()["id"]

    delete_resp = client.delete(f"/internal-links/{link_id}", headers=api_key_headers)
    assert delete_resp.status_code == 200


def test_dashboard_page_renders(client):
    resp = client.get("/dashboard")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "Dashboard" in resp.text or "dashboard" in resp.text.lower()
