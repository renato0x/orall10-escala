"""Publicação segura da escala mensal na planilha .xlsx do servidor Samba."""

from __future__ import annotations

import datetime as dt
import os
import shutil
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.pagebreak import Break

from .models import AppConfig, DaySchedule, MonthSchedule, SectorRowConfig, SlotValue

WEEKDAY_NAMES_PT = (
    "SEGUNDA-FEIRA",
    "TERÇA-FEIRA",
    "QUARTA-FEIRA",
    "QUINTA-FEIRA",
    "SEXTA-FEIRA",
    "SÁBADO",
    "DOMINGO",
)

MONTH_ABBR_PT = (
    "",
    "JAN",
    "FEV",
    "MAR",
    "ABR",
    "MAI",
    "JUN",
    "JUL",
    "AGO",
    "SET",
    "OUT",
    "NOV",
    "DEZ",
)

_THIN_SIDE = Side(style="thin", color="1F242B")
_BORDER_ALL = Border(left=_THIN_SIDE, right=_THIN_SIDE, top=_THIN_SIDE, bottom=_THIN_SIDE)

_FILL_TITLE = PatternFill(start_color="D9DEE4", end_color="D9DEE4", fill_type="solid")
_FILL_DARK = PatternFill(start_color="3B3E42", end_color="3B3E42", fill_type="solid")
_FILL_WHITE = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

_FONT_WEEKDAY = Font(name="Calibri", size=14, bold=True, color="111418")
_FONT_DATE = Font(name="Calibri", size=12, bold=True, color="111418")
_FONT_DARK_HEADER = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
_FONT_CELL = Font(name="Calibri", size=10, bold=False, color="111418")

_ALIGN_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_ALIGN_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)


class ExcelSyncError(RuntimeError):
    """Erro amigável durante verificação ou gravação no servidor Samba."""


def format_tab_name(year: int, month: int, tab_format: str = "MM-YYYY") -> str:
    """Formata o nome da aba mensal respeitando o limite de 31 caracteres do Excel."""
    if tab_format == "MMM-YYYY":
        return f"{MONTH_ABBR_PT[month]}-{year}"
    return f"{month:02d}-{year}"


def format_pt_date(date_str: str) -> tuple[str, str]:
    """Retorna (DIA_SEMANA_MAIUSCULO, D/M/AAAA) sem zeros à esquerda, igual à foto."""
    parsed = dt.date.fromisoformat(date_str)
    weekday = WEEKDAY_NAMES_PT[parsed.weekday()]
    formatted = f"{parsed.day}/{parsed.month}/{parsed.year}"
    return weekday, formatted


def check_samba_status(path_str: str) -> dict:
    """Verifica acesso, existência e possível bloqueio pelo Excel no caminho informado."""
    cleaned = (path_str or "").strip()
    if not cleaned:
        return {
            "ok": False,
            "exists": False,
            "locked": False,
            "can_create": False,
            "message": "Nenhum caminho de planilha .xlsx configurado.",
        }

    target = Path(cleaned)
    if target.suffix.lower() != ".xlsx":
        return {
            "ok": False,
            "exists": target.exists(),
            "locked": False,
            "can_create": False,
            "message": "O caminho precisa apontar para um arquivo .xlsx.",
        }

    parent = target.parent
    if not parent.exists() or not parent.is_dir():
        return {
            "ok": False,
            "exists": False,
            "locked": False,
            "can_create": False,
            "message": f"Pasta não encontrada ou servidor inacessível: {parent}",
        }

    lock_file = parent / f"~${target.name}"
    if lock_file.exists():
        return {
            "ok": False,
            "exists": target.exists(),
            "locked": True,
            "can_create": False,
            "message": (
                f"A planilha '{target.name}' parece estar aberta no Excel em outro "
                "computador. Peça para fechá-la antes de salvar no servidor."
            ),
        }

    if target.exists():
        try:
            with open(target, "r+b"):
                pass
        except PermissionError:
            return {
                "ok": False,
                "exists": True,
                "locked": True,
                "can_create": False,
                "message": (
                    f"Sem permissão de escrita ou arquivo '{target.name}' em uso por "
                    "outro computador."
                ),
            }
        except OSError as exc:
            return {
                "ok": False,
                "exists": True,
                "locked": False,
                "can_create": False,
                "message": f"Erro ao acessar '{target.name}': {exc}",
            }
        return {
            "ok": True,
            "exists": True,
            "locked": False,
            "can_create": True,
            "message": "Planilha acessível e pronta para atualização segura.",
        }

    return {
        "ok": True,
        "exists": False,
        "locked": False,
        "can_create": True,
        "message": "Pasta acessível. O arquivo .xlsx será criado ao publicar pela primeira vez.",
    }


def _create_backup(target: Path, max_backups: int = 30) -> Path | None:
    """Cria backup timestampado antes de modificar o .xlsx existente."""
    if not target.exists():
        return None
    backup_dir = target.parent / "backups_orall10"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{target.stem}_{stamp}{target.suffix}"
    shutil.copy2(target, backup_path)

    existing = sorted(
        backup_dir.glob(f"{target.stem}_*{target.suffix}"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for old_file in existing[max_backups:]:
        try:
            old_file.unlink()
        except OSError:
            pass
    return backup_path


def _write_day_block(
    ws,
    start_row: int,
    start_col: int,
    day: DaySchedule,
    sectors: list[SectorRowConfig],
) -> int:
    """Escreve um bloco diário (5 colunas) e retorna a última linha preenchida."""
    weekday_label, date_label = format_pt_date(day.date)
    end_col = start_col + 4

    # Linha 1: Dia da semana mesclado
    ws.merge_cells(
        start_row=start_row,
        start_column=start_col,
        end_row=start_row,
        end_column=end_col,
    )
    for col in range(start_col, end_col + 1):
        cell = ws.cell(row=start_row, column=col)
        cell.fill = _FILL_TITLE
        cell.border = _BORDER_ALL
    title_cell = ws.cell(row=start_row, column=start_col, value=weekday_label)
    title_cell.font = _FONT_WEEKDAY
    title_cell.alignment = _ALIGN_CENTER
    ws.row_dimensions[start_row].height = 24

    # Linha 2: Data mesclada
    date_row = start_row + 1
    ws.merge_cells(
        start_row=date_row,
        start_column=start_col,
        end_row=date_row,
        end_column=end_col,
    )
    for col in range(start_col, end_col + 1):
        cell = ws.cell(row=date_row, column=col)
        cell.fill = _FILL_TITLE
        cell.border = _BORDER_ALL
    date_cell = ws.cell(row=date_row, column=start_col, value=date_label)
    date_cell.font = _FONT_DATE
    date_cell.alignment = _ALIGN_CENTER
    ws.row_dimensions[date_row].height = 20

    # Linha 3: Cabeçalhos das colunas
    header_row = start_row + 2
    headers = ("", "MANHÃ", "AUXILIAR", "TARDE", "AUXILIAR")
    for offset, label in enumerate(headers):
        cell = ws.cell(row=header_row, column=start_col + offset, value=label)
        cell.fill = _FILL_DARK
        cell.font = _FONT_DARK_HEADER
        cell.alignment = _ALIGN_CENTER
        cell.border = _BORDER_ALL
    ws.row_dimensions[header_row].height = 18

    # Linhas de setor + separadores (fiel ao modelo oficial da clínica)
    cursor = header_row + 1
    for sector in sectors:
        if sector.is_separator:
            for offset in range(5):
                blank = ws.cell(row=cursor, column=start_col + offset, value="")
                blank.fill = _FILL_WHITE
                blank.border = _BORDER_ALL
            ws.row_dimensions[cursor].height = 11
        else:
            use_dark = sector.dark_label and sector.label != "ESTERILIZAÇÃO"
            sector_cell = ws.cell(
                row=cursor,
                column=start_col,
                value=sector.label,
            )
            sector_cell.fill = _FILL_DARK if use_dark else _FILL_WHITE
            sector_cell.font = _FONT_DARK_HEADER if use_dark else _FONT_CELL
            sector_cell.alignment = _ALIGN_LEFT
            sector_cell.border = _BORDER_ALL

            slot = day.rows.get(sector.id, SlotValue())
            values = (
                slot.morning_pro,
                slot.morning_aux,
                slot.afternoon_pro,
                slot.afternoon_aux,
            )
            for offset, val in enumerate(values, start=1):
                data_cell = ws.cell(row=cursor, column=start_col + offset, value=val)
                data_cell.fill = _FILL_WHITE
                data_cell.font = _FONT_CELL
                data_cell.alignment = _ALIGN_CENTER
                data_cell.border = _BORDER_ALL
            ws.row_dimensions[cursor].height = 18

        cursor += 1

    return cursor - 1


def _configure_sheet_print(ws) -> None:
    """Ajusta larguras e configuração A4 paisagem do Excel."""
    col_widths = {
        1: 17,
        2: 14,
        3: 14,
        4: 14,
        5: 14,
        6: 3.5,
        7: 17,
        8: 14,
        9: 14,
        10: 14,
        11: 14,
    }
    for col_idx, width in col_widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.views.sheetView[0].showGridLines = False
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_margins.left = 0.25
    ws.page_margins.right = 0.25
    ws.page_margins.top = 0.3
    ws.page_margins.bottom = 0.3


def publish_month_to_xlsx(month_schedule: MonthSchedule, config: AppConfig) -> dict:
    """Grava a aba mensal no .xlsx do servidor preservando todas as outras abas."""
    status = check_samba_status(config.samba_xlsx_path)
    if not status["ok"]:
        raise ExcelSyncError(status["message"])

    target = Path(config.samba_xlsx_path.strip())
    backup_path = _create_backup(target)

    try:
        wb = load_workbook(target) if target.exists() else Workbook()
    except Exception as exc:
        raise ExcelSyncError(
            f"Não foi possível abrir a planilha '{target.name}': {exc}"
        ) from exc

    tab_name = format_tab_name(
        month_schedule.year, month_schedule.month, config.tab_format
    )

    insert_index = None
    if tab_name in wb.sheetnames:
        insert_index = wb.sheetnames.index(tab_name)
        del wb[tab_name]
    elif len(wb.sheetnames) == 1 and wb.active.title == "Sheet" and wb.active.max_row == 1 and wb.active["A1"].value is None:
        # Remove planilha padrão vazia se o arquivo acabou de ser criado
        del wb["Sheet"]

    ws = wb.create_sheet(title=tab_name, index=insert_index)
    _configure_sheet_print(ws)

    active_days = sorted(
        (d for d in month_schedule.days if d.status == "active"),
        key=lambda d: d.date,
    )

    row_cursor = 1
    pair_count = 0
    for idx in range(0, len(active_days), 2):
        left_day = active_days[idx]
        right_day = active_days[idx + 1] if idx + 1 < len(active_days) else None

        end_row = _write_day_block(ws, row_cursor, 1, left_day, config.sectors)
        if right_day is not None:
            end_row = max(
                end_row,
                _write_day_block(ws, row_cursor, 7, right_day, config.sectors),
            )

        pair_count += 1
        has_more_pairs = idx + 2 < len(active_days)
        if has_more_pairs:
            ws.row_breaks.append(Break(id=end_row))
            ws.row_dimensions[end_row + 1].height = 12
            row_cursor = end_row + 2
        else:
            row_cursor = end_row + 1

    tmp_path = target.with_name(f".{target.stem}_orall10_tmp_{os.getpid()}{target.suffix}")
    try:
        wb.save(tmp_path)
        os.replace(tmp_path, target)
    except PermissionError as exc:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise ExcelSyncError(
            f"O arquivo '{target.name}' foi bloqueado durante a gravação. "
            "Verifique se ninguém o abriu no Excel."
        ) from exc
    except Exception as exc:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise ExcelSyncError(f"Falha ao salvar '{target.name}': {exc}") from exc

    return {
        "tab_name": tab_name,
        "active_days": len(active_days),
        "pairs": pair_count,
        "backup_path": str(backup_path) if backup_path else None,
        "target_path": str(target),
    }
