"""API FastAPI e servidor de arquivos estáticos da Escala de Auxiliares — Orall10."""

from __future__ import annotations

import datetime as dt
import mimetypes
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Garante MIME type correto para .js/.css no Windows independente do registro do sistema
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")

from .conflicts import detect_day_conflicts
from .excel_sync import ExcelSyncError, check_samba_status, publish_month_to_xlsx
from .models import (
    AppConfig,
    CopyDayRequest,
    DaySchedule,
    PersonEntry,
    RepeatWeekRequest,
    SambaTestRequest,
    SlotValue,
    WeekdayTemplateRequest,
)
from .storage import (
    BUNDLE_ROOT,
    is_day_customized,
    load_config,
    load_or_create_month,
    now_iso,
    save_config,
    save_month,
)

STATIC_DIR = BUNDLE_ROOT / "static"

app = FastAPI(title="Escala de Auxiliares — Orall10", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _serialize_month_with_conflicts(schedule, cfg: AppConfig) -> dict:
    conflicts_by_date = {
        day.date: [c.model_dump(mode="json") for c in detect_day_conflicts(day, cfg.sectors)]
        for day in schedule.days
    }
    return {
        **schedule.model_dump(mode="json"),
        "conflicts": conflicts_by_date,
    }


@app.get("/")
def read_root() -> FileResponse:
    """Serve a interface web principal."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health_check() -> dict:
    """Verificação simples de disponibilidade do servidor local."""
    return {"ok": True}


@app.get("/api/config", response_model=AppConfig)
def get_config() -> AppConfig:
    """Retorna configurações, lista de pessoas, setores e modelos semanais."""
    return load_config()


@app.put("/api/config", response_model=AppConfig)
def update_config(payload: AppConfig) -> AppConfig:
    """Atualiza configurações globais da clínica."""
    payload.people = sorted(payload.people, key=lambda p: p.name)
    return save_config(payload)


@app.post("/api/people", response_model=AppConfig)
def add_person(person: PersonEntry) -> AppConfig:
    """Adiciona ou atualiza rapidamente um nome na lista de trabalho."""
    cfg = load_config()
    existing_idx = next(
        (i for i, p in enumerate(cfg.people) if p.name == person.name),
        None,
    )
    if existing_idx is not None:
        existing = cfg.people[existing_idx]
        if existing.role != person.role:
            existing.role = "ambos"
        existing.active = True
    else:
        cfg.people.append(person)
        cfg.people.sort(key=lambda p: p.name)
    return save_config(cfg)


@app.post("/api/samba/test")
def test_samba_path(req: SambaTestRequest) -> dict:
    """Valida se o caminho da planilha .xlsx no Samba está acessível e livre."""
    return check_samba_status(req.path)


@app.get("/api/months/{year}/{month}")
def get_month(year: int, month: int) -> dict:
    """Retorna a escala do mês inteiro com conflitos calculados por dia."""
    if not (1 <= month <= 12) or not (2020 <= year <= 2100):
        raise HTTPException(status_code=400, detail="Mês ou ano inválido.")
    cfg = load_config()
    schedule = load_or_create_month(year, month, cfg)
    return _serialize_month_with_conflicts(schedule, cfg)


@app.put("/api/months/{year}/{month}/days/{date_str}")
def update_day(year: int, month: int, date_str: str, day_payload: DaySchedule) -> dict:
    """Salva imediatamente um dia alterado e recalcula os conflitos."""
    if day_payload.date != date_str:
        raise HTTPException(status_code=400, detail="Data do corpo não confere com a URL.")
    cfg = load_config()
    schedule = load_or_create_month(year, month, cfg)

    idx = next((i for i, d in enumerate(schedule.days) if d.date == date_str), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Dia não encontrado no mês.")

    schedule.days[idx] = day_payload
    schedule = save_month(schedule)
    return _serialize_month_with_conflicts(schedule, cfg)


@app.post("/api/months/{year}/{month}/weekday-template")
def save_weekday_template(year: int, month: int, req: WeekdayTemplateRequest) -> AppConfig:
    """Guarda o preenchimento de uma data como modelo do seu dia da semana."""
    cfg = load_config()
    schedule = load_or_create_month(year, month, cfg)
    source = next((d for d in schedule.days if d.date == req.source_date), None)
    if source is None:
        raise HTTPException(status_code=404, detail="Data de origem não encontrada.")

    weekday_key = str(dt.date.fromisoformat(source.date).weekday())
    cfg.weekday_templates[weekday_key] = {
        row_id: slot.model_copy() for row_id, slot in source.rows.items()
    }
    return save_config(cfg)


@app.post("/api/months/{year}/{month}/copy-day")
def copy_day_or_apply_templates(year: int, month: int, req: CopyDayRequest) -> dict:
    """Copia escala entre dois dias ou aplica a semana-modelo nos dias ativos do mês."""
    cfg = load_config()
    schedule = load_or_create_month(year, month, cfg)

    if req.mode == "single":
        if not req.source_date or not req.target_date:
            raise HTTPException(status_code=400, detail="Informe origem e destino.")
        source = next((d for d in schedule.days if d.date == req.source_date), None)
        target = next((d for d in schedule.days if d.date == req.target_date), None)
        if source is None or target is None:
            raise HTTPException(status_code=404, detail="Dia de origem ou destino não encontrado.")

        target.rows = {
            row_id: SlotValue(**slot.model_dump())
            for row_id, slot in source.rows.items()
        }
        target.status = "active"
        target.note = ""
        schedule = save_month(schedule)
        return _serialize_month_with_conflicts(schedule, cfg)

    # mode == "apply_week_templates"
    if not cfg.weekday_templates:
        raise HTTPException(
            status_code=400,
            detail="Nenhum modelo de dia da semana foi salvo ainda.",
        )

    applied_count = 0
    for day in schedule.days:
        if day.status != "active":
            continue
        weekday_key = str(dt.date.fromisoformat(day.date).weekday())
        template = cfg.weekday_templates.get(weekday_key)
        if not template:
            continue
        if not req.overwrite_filled and is_day_customized(day, cfg.sectors):
            continue
        for row_id, slot in template.items():
            day.rows[row_id] = SlotValue(**slot.model_dump())
        applied_count += 1

    schedule = save_month(schedule)
    result = _serialize_month_with_conflicts(schedule, cfg)
    result["applied_count"] = applied_count
    return result


@app.post("/api/months/{year}/{month}/repeat-week")
def repeat_week_across_month(year: int, month: int, req: RepeatWeekRequest) -> dict:
    """Replica os dias preenchidos de uma semana de referência para todo o mês."""
    cfg = load_config()
    source_schedule = load_or_create_month(req.source_year, req.source_month, cfg)
    target_schedule = load_or_create_month(year, month, cfg)

    week_days = [
        d
        for d in source_schedule.days
        if req.week_start_date <= d.date <= req.week_end_date and d.status == "active"
    ]
    if not week_days:
        raise HTTPException(
            status_code=400,
            detail="A semana escolhida não possui dias ativos para copiar.",
        )

    template_by_weekday: dict[int, dict[str, SlotValue]] = {}
    for day in week_days:
        wd = dt.date.fromisoformat(day.date).weekday()
        template_by_weekday[wd] = {
            row_id: SlotValue(**slot.model_dump())
            for row_id, slot in day.rows.items()
        }

    applied_count = 0
    for day in target_schedule.days:
        if day.status != "active":
            continue
        if req.source_year == year and req.source_month == month:
            if req.week_start_date <= day.date <= req.week_end_date:
                continue
        wd = dt.date.fromisoformat(day.date).weekday()
        tpl = template_by_weekday.get(wd)
        if not tpl:
            continue
        if not req.overwrite_filled and is_day_customized(day, cfg.sectors):
            continue
        for row_id, slot in tpl.items():
            day.rows[row_id] = SlotValue(**slot.model_dump())
        applied_count += 1

    target_schedule = save_month(target_schedule)
    result = _serialize_month_with_conflicts(target_schedule, cfg)
    result["applied_count"] = applied_count
    return result


@app.post("/api/months/{year}/{month}/publish")
def publish_month(year: int, month: int) -> dict:
    """Publica a aba do mês no arquivo .xlsx configurado no servidor Samba."""
    cfg = load_config()
    schedule = load_or_create_month(year, month, cfg)
    try:
        summary = publish_month_to_xlsx(schedule, cfg)
    except ExcelSyncError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    schedule.last_synced_at = now_iso()
    save_month(schedule)
    return {
        "ok": True,
        "last_synced_at": schedule.last_synced_at,
        **summary,
    }
