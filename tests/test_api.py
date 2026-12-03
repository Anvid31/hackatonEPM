"""Pruebas de integración de la API REST FastAPI incluyendo autenticación JWT y RBAC."""
from __future__ import annotations

from fastapi.testclient import TestClient

from epm_ice.api.auth import (
    DEFAULT_ANALYST_PASSWORD,
    DEFAULT_ANALYST_USER,
    DEFAULT_CLIENT_PASSWORD,
)


def _login_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_demo_accounts_public(api_client: TestClient) -> None:
    res = api_client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database_engine"] == "sqlite"
    assert body["households_loaded"] == 4

    demos = api_client.get("/api/auth/demo-accounts")
    assert demos.status_code == 200
    # 1 analista + 4 hogares sintéticos
    assert len(demos.json()) == 5


def test_protected_routes_require_auth(api_client: TestClient) -> None:
    assert api_client.get("/api/analytics/overview").status_code == 401
    assert api_client.get("/api/households").status_code == 401
    assert api_client.get("/api/client/me").status_code == 401
    assert api_client.get("/api/auth/me").status_code == 401


def test_invalid_login_rejected(api_client: TestClient) -> None:
    res = api_client.post(
        "/api/auth/login", json={"username": DEFAULT_ANALYST_USER, "password": "wrong"}
    )
    assert res.status_code == 401


def test_analyst_full_access(api_client: TestClient) -> None:
    headers = _login_headers(api_client, DEFAULT_ANALYST_USER, DEFAULT_ANALYST_PASSWORD)

    me = api_client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "analyst"

    res_list = api_client.get("/api/households", headers=headers)
    assert res_list.status_code == 200
    items = res_list.json()
    assert len(items) == 4
    assert [i["ranking_ice"] for i in items] == [1, 2, 3, 4]

    filtered = api_client.get(
        "/api/households", params={"arquetipo": "Vulnerable en Mora"}, headers=headers
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["id_service"] == "H02"

    ok = api_client.get("/api/households/H01", headers=headers)
    assert ok.status_code == 200
    assert len(ok.json()["curva_24h"]) == 24

    missing = api_client.get("/api/households/H999", headers=headers)
    assert missing.status_code == 404

    overview = api_client.get("/api/analytics/overview", headers=headers)
    assert overview.status_code == 200
    data = overview.json()
    assert len(data["households"]) == 4
    assert len(data["portfolio"]) == 6
    assert len(data["new_businesses"]) == 3

    sim = api_client.post(
        "/api/analytics/el-nino/simulate",
        json={"red_base_pct": 20, "red_punta_pct": 25, "hogares_escala_epm": 150000},
        headers=headers,
    )
    assert sim.status_code == 200
    assert sim.json()["gwh_anio_escala"] > 0


def test_client_rbac_isolation(api_client: TestClient) -> None:
    # Acepta inicio de sesión con código corto de hogar ('H01')
    headers = _login_headers(api_client, "H01", DEFAULT_CLIENT_PASSWORD)

    me = api_client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "client"
    assert me.json()["household_id"] == "H01"

    # Puede ver su propio dashboard y su propia ficha
    own_dash = api_client.get("/api/client/me", headers=headers)
    assert own_dash.status_code == 200
    assert own_dash.json()["household"]["id_service"] == "H01"
    assert own_dash.json()["total_households"] == 4

    own_hh = api_client.get("/api/households/H01", headers=headers)
    assert own_hh.status_code == 200

    # NO puede ver datos de otro hogar ni endpoints corporativos (403 Forbidden)
    assert api_client.get("/api/households/H02", headers=headers).status_code == 403
    assert api_client.get("/api/households/H02/forecast", headers=headers).status_code == 403
    assert api_client.get("/api/households", headers=headers).status_code == 403
    assert api_client.get("/api/analytics/overview", headers=headers).status_code == 403
    assert (
        api_client.post(
            "/api/analytics/el-nino/simulate",
            json={"red_base_pct": 15, "red_punta_pct": 20, "hogares_escala_epm": 100000},
            headers=headers,
        ).status_code
        == 403
    )
