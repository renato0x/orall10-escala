"""Detecção de conflitos não-bloqueantes na escala diária."""

from __future__ import annotations

import re
from collections import defaultdict

from .models import ConflictCell, ConflictItem, DaySchedule, SectorRowConfig

_TIME_RANGE_RE = re.compile(r"\d{1,2}:\d{2}")


def _is_assignable_person(name: str, sector_labels: set[str]) -> bool:
    """Ignora células vazias, horários (ex.: 08:00 AS 13:12) e rótulos de setor (ESTERILIZAÇÃO)."""
    if not name:
        return False
    if name in sector_labels:
        return False
    if _TIME_RANGE_RE.search(name):
        return False
    return True


def detect_day_conflicts(
    day: DaySchedule,
    sectors: list[SectorRowConfig],
) -> list[ConflictItem]:
    """Detecta conflitos por turno sem impedir o salvamento.

    Regras alinhadas ao fluxo real da clínica:
    - Mesma pessoa em setores diferentes no mesmo turno -> alerta (`cross_sector`).
    - Mesmo profissional (coluna Manhã/Tarde) em 2+ posições no mesmo turno -> alerta (`duplicate_pro`).
    - Mesma auxiliar em 2 cadeiras do mesmo setor e turno -> válido (sem alerta).
    """
    if day.status != "active":
        return []

    sector_by_id = {s.id: s for s in sectors if not s.is_separator}
    sector_labels = {s.label for s in sector_by_id.values() if s.label}
    conflicts: list[ConflictItem] = []

    shift_specs = (
        ("MANHÃ", "morning_pro", "morning_aux"),
        ("TARDE", "afternoon_pro", "afternoon_aux"),
    )

    for shift_label, pro_field, aux_field in shift_specs:
        person_sectors: dict[str, set[str]] = defaultdict(set)
        person_cells: dict[str, list[ConflictCell]] = defaultdict(list)
        pro_cells: dict[str, list[ConflictCell]] = defaultdict(list)

        for sector in sectors:
            if sector.is_separator:
                continue
            slot = day.rows.get(sector.id)
            if not slot:
                continue

            pro_name = getattr(slot, pro_field)
            aux_name = getattr(slot, aux_field)

            if _is_assignable_person(pro_name, sector_labels):
                cell = ConflictCell(row_id=sector.id, field=pro_field)
                person_sectors[pro_name].add(sector.label)
                person_cells[pro_name].append(cell)
                pro_cells[pro_name].append(cell)

            if _is_assignable_person(aux_name, sector_labels):
                cell = ConflictCell(row_id=sector.id, field=aux_field)
                person_sectors[aux_name].add(sector.label)
                person_cells[aux_name].append(cell)

        cross_sector_people: set[str] = set()
        for name, involved_sectors in person_sectors.items():
            if len(involved_sectors) > 1:
                cross_sector_people.add(name)
                ordered_sectors = ", ".join(sorted(involved_sectors))
                conflicts.append(
                    ConflictItem(
                        shift=shift_label,
                        kind="cross_sector",
                        person=name,
                        message=(
                            f"{name} está em {len(involved_sectors)} setores "
                            f"no turno da {shift_label}: {ordered_sectors}."
                        ),
                        cells=person_cells[name],
                    )
                )

        for name, cells in pro_cells.items():
            if len(cells) > 1 and name not in cross_sector_people:
                conflicts.append(
                    ConflictItem(
                        shift=shift_label,
                        kind="duplicate_pro",
                        person=name,
                        message=(
                            f"{name} aparece em {len(cells)} posições de atendimento "
                            f"no turno da {shift_label}."
                        ),
                        cells=cells,
                    )
                )

    return conflicts
