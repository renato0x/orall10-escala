"""Testes de integração da API FastAPI."""

from fastapi.testclient import TestClient
from openpyxl import Workbook

from app.main import app


def test_full_api_workflow(tmp_path, monkeypatch):
    monkeypatch.setenv("ORALL10_DATA_DIR", str(tmp_path / "app_data"))
    client = TestClient(app)

    assert client.get("/api/health").json() == {"ok": True}
    assert client.get("/").status_code == 200
    js_res = client.get("/static/app.js")
    assert js_res.status_code == 200
    assert "javascript" in js_res.headers["content-type"]

    # Adiciona novo nome
    res = client.post(
        "/api/people",
        json={"name": "aux. exemplo", "role": "auxiliar", "active": True},
    )
    assert res.status_code == 200
    assert any(p["name"] == "AUX. EXEMPLO" for p in res.json()["people"])

    # Carrega mês e edita dia 2026-12-09
    month_res = client.get("/api/months/2026/12").json()
    d9 = next(d for d in month_res["days"] if d["date"] == "2026-12-09")
    d9["rows"]["orto_fundo_1"]["morning_pro"] = "DR. EXEMPLO"
    d9["rows"]["orto_fundo_1"]["morning_aux"] = "AUX. EXEMPLO"

    put_res = client.put("/api/months/2026/12/days/2026-12-09", json=d9)
    assert put_res.status_code == 200
    updated_d9 = next(d for d in put_res.json()["days"] if d["date"] == "2026-12-09")
    assert updated_d9["rows"]["orto_fundo_1"]["morning_aux"] == "AUX. EXEMPLO"

    # Repete a semana de 2026-12-09 (2026-12-07 a 2026-12-12) para o restante do mês
    repeat_res = client.post(
        "/api/months/2026/12/repeat-week",
        json={
            "source_year": 2026,
            "source_month": 12,
            "week_start_date": "2026-12-07",
            "week_end_date": "2026-12-12",
            "overwrite_filled": False,
        },
    )
    assert repeat_res.status_code == 200
    assert repeat_res.json()["applied_count"] >= 3
    d16 = next(d for d in repeat_res.json()["days"] if d["date"] == "2026-12-16")
    assert d16["rows"]["orto_fundo_1"]["morning_aux"] == "AUX. EXEMPLO"

    # Configura caminho Samba e publica
    samba_file = tmp_path / "EscalaClinica.xlsx"
    Workbook().save(samba_file)

    cfg = client.get("/api/config").json()
    cfg["samba_xlsx_path"] = str(samba_file)
    assert client.put("/api/config", json=cfg).status_code == 200

    pub_res = client.post("/api/months/2026/12/publish")
    assert pub_res.status_code == 200
    assert pub_res.json()["tab_name"] == "12-2026"

    # Testa endpoint de verificação do Samba e repetição entre meses (Dezembro -> Janeiro)
    test_samba = client.post("/api/samba/test", json={"path": str(samba_file)})
    assert test_samba.status_code == 200
    assert test_samba.json()["ok"] is True

    jan_repeat = client.post(
        "/api/months/2027/1/repeat-week",
        json={
            "source_year": 2026,
            "source_month": 12,
            "week_start_date": "2026-12-07",
            "week_end_date": "2026-12-12",
            "overwrite_filled": False,
        },
    )
    assert jan_repeat.status_code == 200
    assert jan_repeat.json()["applied_count"] >= 4
    jan_wed = next(d for d in jan_repeat.json()["days"] if d["date"] == "2027-01-06")
    assert jan_wed["rows"]["orto_fundo_1"]["morning_aux"] == "AUX. EXEMPLO"
