"""Modelos de dados e validação para a Escala de Auxiliares — Orall10."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator


def normalize_upper(value: str) -> str:
    """Normaliza textos e nomes para maiúsculas sem espaços extras nas pontas."""
    return value.strip().upper()


class PersonEntry(BaseModel):
    """Pessoa cadastrada para preenchimento da escala."""

    name: str
    role: Literal["profissional", "auxiliar", "ambos"] = "auxiliar"
    active: bool = True

    @field_validator("name")
    @classmethod
    def _upper_name(cls, v: str) -> str:
        cleaned = normalize_upper(v)
        if not cleaned:
            raise ValueError("Nome não pode ficar vazio.")
        return cleaned


class SectorRowConfig(BaseModel):
    """Linha fixa da grade de setores (ou separador visual)."""

    id: str
    label: str = ""
    is_separator: bool = False
    dark_label: bool = True
    default_morning_pro: str = ""
    default_morning_aux: str = ""
    default_afternoon_pro: str = ""
    default_afternoon_aux: str = ""

    @field_validator(
        "label",
        "default_morning_pro",
        "default_morning_aux",
        "default_afternoon_pro",
        "default_afternoon_aux",
    )
    @classmethod
    def _upper_fields(cls, v: str) -> str:
        return normalize_upper(v)


class SlotValue(BaseModel):
    """Preenchimento de uma linha de setor em um dia (Manhã e Tarde)."""

    morning_pro: str = ""
    morning_aux: str = ""
    afternoon_pro: str = ""
    afternoon_aux: str = ""

    @field_validator("morning_pro", "morning_aux", "afternoon_pro", "afternoon_aux")
    @classmethod
    def _upper_slot(cls, v: str) -> str:
        return normalize_upper(v)


class DaySchedule(BaseModel):
    """Escala completa de um único dia."""

    date: str  # YYYY-MM-DD
    status: Literal["active", "off"] = "active"
    note: str = ""
    rows: dict[str, SlotValue] = Field(default_factory=dict)


class ConflictCell(BaseModel):
    """Referência de célula envolvida em um alerta."""

    row_id: str
    field: Literal["morning_pro", "morning_aux", "afternoon_pro", "afternoon_aux"]


class ConflictItem(BaseModel):
    """Alerta não-bloqueante detectado na escala de um dia."""

    shift: Literal["MANHÃ", "TARDE"]
    kind: Literal["cross_sector", "duplicate_pro"]
    person: str
    message: str
    cells: list[ConflictCell] = Field(default_factory=list)


class MonthSchedule(BaseModel):
    """Escala completa de um mês."""

    year: int
    month: int
    days: list[DaySchedule] = Field(default_factory=list)
    updated_at: str | None = None
    last_synced_at: str | None = None


class AppConfig(BaseModel):
    """Configurações globais e listas de trabalho da clínica."""

    samba_xlsx_path: str = ""
    tab_format: Literal["MM-YYYY", "MMM-YYYY"] = "MM-YYYY"
    include_saturday_by_default: bool = True
    people: list[PersonEntry] = Field(default_factory=list)
    sectors: list[SectorRowConfig] = Field(default_factory=list)
    weekday_templates: dict[str, dict[str, SlotValue]] = Field(default_factory=dict)


class CopyDayRequest(BaseModel):
    """Requisição para copiar escala de um dia para outro ou aplicar semana-modelo."""

    mode: Literal["single", "apply_week_templates"]
    source_date: str | None = None
    target_date: str | None = None
    overwrite_filled: bool = False


class WeekdayTemplateRequest(BaseModel):
    """Salva as linhas de uma data como modelo para aquele dia da semana."""

    source_date: str


class RepeatWeekRequest(BaseModel):
    """Replica os dias de uma semana de referência para todo o mês alvo."""

    source_year: int
    source_month: int
    week_start_date: str  # YYYY-MM-DD (início da semana selecionada)
    week_end_date: str    # YYYY-MM-DD (fim da semana selecionada)
    overwrite_filled: bool = False


class SambaTestRequest(BaseModel):
    """Caminho informado pelo usuário para testar acesso ao .xlsx no servidor."""

    path: str
