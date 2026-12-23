"""Persistência local atômica em JSON e dados iniciais baseados na folha da Orall10."""

from __future__ import annotations

import calendar
import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Iterable

from .models import (
    AppConfig,
    DaySchedule,
    MonthSchedule,
    PersonEntry,
    SectorRowConfig,
    SlotValue,
)

if getattr(sys, "frozen", False):
    BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    APP_ROOT = Path(sys.executable).resolve().parent
else:
    BUNDLE_ROOT = Path(__file__).resolve().parent.parent
    APP_ROOT = BUNDLE_ROOT

REPO_ROOT = APP_ROOT


def get_data_dir() -> Path:
    """Retorna o diretório de dados locais (permite sobrescrita via ORALL10_DATA_DIR)."""
    env_dir = os.environ.get("ORALL10_DATA_DIR")
    if env_dir:
        return Path(env_dir)
    return APP_ROOT / "data"


def build_default_sectors() -> list[SectorRowConfig]:
    """Cria a grade padrão idêntica à folha física da clínica."""
    return [
        SectorRowConfig(id="orto_fundo_1", label="ORTO FUNDO"),
        SectorRowConfig(id="orto_fundo_2", label="ORTO FUNDO"),
        SectorRowConfig(id="orto_fundo_3", label="ORTO FUNDO"),
        SectorRowConfig(id="orto_fundo_4", label="ORTO FUNDO"),
        SectorRowConfig(id="sep_1", label="", is_separator=True),
        SectorRowConfig(id="orto_frente_1", label="ORTO FRENTE"),
        SectorRowConfig(id="orto_frente_2", label="ORTO FRENTE"),
        SectorRowConfig(id="orto_meio_1", label="ORTO MEIO"),
        SectorRowConfig(id="orto_meio_2", label="ORTO MEIO"),
        SectorRowConfig(id="sep_2", label="", is_separator=True),
        SectorRowConfig(id="cg_fundo_1", label="CG FUNDO"),
        SectorRowConfig(id="cg_fundo_2", label="CG FUNDO"),
        SectorRowConfig(id="cg_meio_1", label="CG MEIO"),
        SectorRowConfig(id="cg_frente_1", label="CG FRENTE"),
        SectorRowConfig(
            id="esterilizacao_1",
            label="ESTERILIZAÇÃO",
            dark_label=False,
            default_morning_pro="08:00 AS 13:12",
            default_afternoon_pro="ESTERILIZAÇÃO",
        ),
    ]


def build_default_people() -> list[PersonEntry]:
    """Inicia sem nomes pré-cadastrados para preservar privacidade em repositório público."""
    return []


def build_default_config() -> AppConfig:
    """Configuração inicial padrão."""
    return AppConfig(
        samba_xlsx_path="",
        tab_format="MM-YYYY",
        include_saturday_by_default=True,
        people=build_default_people(),
        sectors=build_default_sectors(),
        weekday_templates={},
    )


def _write_json_atomic(path: Path, payload: dict) -> None:
    """Grava JSON via arquivo temporário e substituição atômica."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    os.replace(tmp_path, path)


def now_iso() -> str:
    """Timestamp ISO local sem microssegundos."""
    return dt.datetime.now().replace(microsecond=0).isoformat()


def load_config() -> AppConfig:
    """Carrega config.json ou cria o seed inicial."""
    config_path = get_data_dir() / "config.json"
    if not config_path.exists():
        cfg = build_default_config()
        save_config(cfg)
        return cfg

    raw = json.loads(config_path.read_text(encoding="utf-8"))
    cfg = AppConfig.model_validate(raw)
    if not cfg.sectors:
        cfg.sectors = build_default_sectors()
    if not cfg.people:
        cfg.people = build_default_people()
    return cfg


def save_config(cfg: AppConfig) -> AppConfig:
    """Persiste config.json com segurança."""
    config_path = get_data_dir() / "config.json"
    _write_json_atomic(config_path, cfg.model_dump(mode="json"))
    return cfg


def build_default_rows_for_sectors(sectors: Iterable[SectorRowConfig]) -> dict[str, SlotValue]:
    """Cria o mapa de linhas padrão de um dia (com defaults como Esterilização)."""
    rows: dict[str, SlotValue] = {}
    for sector in sectors:
        if sector.is_separator:
            continue
        rows[sector.id] = SlotValue(
            morning_pro=sector.default_morning_pro,
            morning_aux=sector.default_morning_aux,
            afternoon_pro=sector.default_afternoon_pro,
            afternoon_aux=sector.default_afternoon_aux,
        )
    return rows


def build_default_day(date_obj: dt.date, cfg: AppConfig) -> DaySchedule:
    """Gera um dia do calendário respeitando domingo/sábado e valores padrão."""
    weekday = date_obj.weekday()  # 0=Seg .. 5=Sáb, 6=Dom
    if weekday == 6:
        status = "off"
    elif weekday == 5 and not cfg.include_saturday_by_default:
        status = "off"
    else:
        status = "active"

    return DaySchedule(
        date=date_obj.isoformat(),
        status=status,
        note="Domingo" if weekday == 6 else "",
        rows=build_default_rows_for_sectors(cfg.sectors),
    )


def _month_file_path(year: int, month: int) -> Path:
    return get_data_dir() / "months" / f"{year:04d}-{month:02d}.json"


def _sync_day_sectors(day: DaySchedule, sectors: list[SectorRowConfig]) -> None:
    """Garante que novas linhas de setor existam nos dias já salvos."""
    for sector in sectors:
        if sector.is_separator:
            continue
        if sector.id not in day.rows:
            day.rows[sector.id] = SlotValue(
                morning_pro=sector.default_morning_pro,
                morning_aux=sector.default_morning_aux,
                afternoon_pro=sector.default_afternoon_pro,
                afternoon_aux=sector.default_afternoon_aux,
            )


def load_or_create_month(year: int, month: int, cfg: AppConfig | None = None) -> MonthSchedule:
    """Carrega a escala do mês ou gera todos os dias automaticamente."""
    if cfg is None:
        cfg = load_config()

    month_path = _month_file_path(year, month)
    if month_path.exists():
        raw = json.loads(month_path.read_text(encoding="utf-8"))
        schedule = MonthSchedule.model_validate(raw)
        for day in schedule.days:
            _sync_day_sectors(day, cfg.sectors)
        return schedule

    _, total_days = calendar.monthrange(year, month)
    days = [
        build_default_day(dt.date(year, month, day_num), cfg)
        for day_num in range(1, total_days + 1)
    ]
    schedule = MonthSchedule(
        year=year,
        month=month,
        days=days,
        updated_at=now_iso(),
    )
    save_month(schedule)
    return schedule


def save_month(schedule: MonthSchedule) -> MonthSchedule:
    """Persiste a escala do mês de forma atômica."""
    schedule.updated_at = now_iso()
    _write_json_atomic(_month_file_path(schedule.year, schedule.month), schedule.model_dump(mode="json"))
    return schedule


def is_day_customized(day: DaySchedule, sectors: list[SectorRowConfig]) -> bool:
    """Verifica se o dia tem algum preenchimento além dos valores padrão."""
    defaults = build_default_rows_for_sectors(sectors)
    for sector in sectors:
        if sector.is_separator:
            continue
        current = day.rows.get(sector.id)
        default_slot = defaults.get(sector.id, SlotValue())
        if not current:
            continue
        if (
            current.morning_pro != default_slot.morning_pro
            or current.morning_aux != default_slot.morning_aux
            or current.afternoon_pro != default_slot.afternoon_pro
            or current.afternoon_aux != default_slot.afternoon_aux
        ):
            return True
    return False
