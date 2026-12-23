"""Testes da lógica de detecção de conflitos da escala."""

from app.conflicts import detect_day_conflicts
from app.models import DaySchedule, SlotValue
from app.storage import build_default_rows_for_sectors, build_default_sectors


def test_same_aux_in_same_sector_is_valid():
    """Uma mesma auxiliar pode cobrir 2 cadeiras do mesmo setor sem erro."""
    sectors = build_default_sectors()
    rows = build_default_rows_for_sectors(sectors)
    rows["orto_frente_1"] = SlotValue(
        morning_pro="DR. ALFA",
        morning_aux="AUX. CLARA",
        afternoon_pro="DR. ALFA",
        afternoon_aux="AUX. CLARA",
    )
    rows["orto_frente_2"] = SlotValue(
        morning_pro="DRA. BETA",
        morning_aux="AUX. CLARA",
        afternoon_pro="DRA. BETA",
        afternoon_aux="AUX. CLARA",
    )
    day = DaySchedule(date="2026-12-09", status="active", rows=rows)

    conflicts = detect_day_conflicts(day, sectors)
    assert conflicts == []


def test_cross_sector_same_shift_triggers_warning():
    """Mesma pessoa em dois setores distintos no mesmo turno gera alerta."""
    sectors = build_default_sectors()
    rows = build_default_rows_for_sectors(sectors)
    rows["cg_fundo_1"] = SlotValue(morning_pro="DR. GAMA", morning_aux="AUX. LUCAS")
    rows["cg_frente_1"] = SlotValue(morning_pro="DRA. DELTA", morning_aux="AUX. LUCAS")
    day = DaySchedule(date="2026-12-09", status="active", rows=rows)

    conflicts = detect_day_conflicts(day, sectors)
    assert len(conflicts) == 1
    assert conflicts[0].kind == "cross_sector"
    assert conflicts[0].shift == "MANHÃ"
    assert conflicts[0].person == "AUX. LUCAS"
    assert len(conflicts[0].cells) == 2


def test_duplicate_professional_same_shift_triggers_warning():
    """Mesmo dentista em duas cadeiras no mesmo turno gera alerta."""
    sectors = build_default_sectors()
    rows = build_default_rows_for_sectors(sectors)
    rows["orto_frente_1"] = SlotValue(morning_pro="DRA. BETA", morning_aux="AUX. CLARA")
    rows["orto_frente_2"] = SlotValue(morning_pro="DRA. BETA", morning_aux="AUX. MATEUS")
    day = DaySchedule(date="2026-12-09", status="active", rows=rows)

    conflicts = detect_day_conflicts(day, sectors)
    assert len(conflicts) == 1
    assert conflicts[0].kind == "duplicate_pro"
    assert conflicts[0].person == "DRA. BETA"


def test_off_day_ignores_conflicts():
    sectors = build_default_sectors()
    rows = build_default_rows_for_sectors(sectors)
    rows["cg_fundo_1"] = SlotValue(morning_pro="DR. GAMA", morning_aux="AUX. LUCAS")
    rows["cg_frente_1"] = SlotValue(morning_pro="DRA. DELTA", morning_aux="AUX. LUCAS")
    day = DaySchedule(date="2026-12-13", status="off", rows=rows)

    assert detect_day_conflicts(day, sectors) == []
