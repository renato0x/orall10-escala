"""Testes da camada de persistência JSON e seed inicial."""

from app.storage import load_config, load_or_create_month, save_month


def test_seed_config_matches_clinic_layout_without_personal_data(tmp_path, monkeypatch):
    monkeypatch.setenv("ORALL10_DATA_DIR", str(tmp_path))

    cfg = load_config()
    assert cfg.people == []
    assert cfg.samba_xlsx_path == ""
    non_separators = [s for s in cfg.sectors if not s.is_separator]
    separators = [s for s in cfg.sectors if s.is_separator]
    assert len(non_separators) == 13
    assert len(separators) == 2
    assert non_separators[-1].label == "ESTERILIZAÇÃO"
    assert non_separators[-1].dark_label is False
    assert non_separators[-1].default_morning_pro == "08:00 AS 13:12"
    assert non_separators[-1].default_afternoon_pro == "ESTERILIZAÇÃO"


def test_month_generation_and_persistence(tmp_path, monkeypatch):
    monkeypatch.setenv("ORALL10_DATA_DIR", str(tmp_path))

    month = load_or_create_month(2026, 12)
    assert len(month.days) == 31
    # 2026-12-06 é domingo -> off por padrão; 2026-12-09 é quarta -> active
    sunday = next(d for d in month.days if d.date == "2026-12-06")
    wednesday = next(d for d in month.days if d.date == "2026-12-09")
    assert sunday.status == "off"
    assert wednesday.status == "active"
    assert wednesday.rows["esterilizacao_1"].morning_pro == "08:00 AS 13:12"

    wednesday.rows["orto_fundo_1"].afternoon_pro = "dra. exemplo"
    assert wednesday.rows["orto_fundo_1"].afternoon_pro == "dra. exemplo"
    save_month(month)

    reloaded = load_or_create_month(2026, 12)
    reloaded_wed = next(d for d in reloaded.days if d.date == "2026-12-09")
    assert reloaded_wed.rows["orto_fundo_1"].afternoon_pro == "DRA. EXEMPLO"
