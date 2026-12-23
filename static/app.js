const MONTHS_PT = [
  "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
  "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
];

const WEEKDAYS_FULL_PT = [
  "SEGUNDA-FEIRA", "TERÇA-FEIRA", "QUARTA-FEIRA", "QUINTA-FEIRA",
  "SEXTA-FEIRA", "SÁBADO", "DOMINGO",
];

const WEEKDAYS_SHORT_PT = ["SEG", "TER", "QUA", "QUI", "SEX", "SÁB", "DOM"];

const SLOT_FIELDS = ["morning_pro", "morning_aux", "afternoon_pro", "afternoon_aux"];

const state = {
  config: null,
  monthData: null,
  prevMonthData: null,
  year: new Date().getFullYear(),
  month: new Date().getMonth() + 1,
  selectedDate: null,
  filter: "all",
  sideBySide: false,
  saveTimers: new Map(),
  toastTimer: null,
  teamDraft: [],
  settingsDraft: null,
  tiUnlocked: false,
  weekOptions: [],
  ac: {
    input: null,
    date: null,
    rowId: null,
    field: null,
    items: [],
    highlightIndex: 0,
  },
};

/* ---------- Utilidades ---------- */

function parseIsoDate(dateStr) {
  const [y, m, d] = dateStr.split("-").map(Number);
  return new Date(y, m - 1, d);
}

function getWeekdayIndex(dateStr) {
  const jsDay = parseIsoDate(dateStr).getDay();
  return (jsDay + 6) % 7;
}

function formatDateBr(dateStr) {
  const [y, m, d] = dateStr.split("-").map(Number);
  return `${d}/${m}/${y}`;
}

function formatDayMonthBr(dateStr) {
  const [, m, d] = dateStr.split("-").map(Number);
  return `${d}/${m}`;
}

function formatDayHeading(dateStr) {
  const wd = WEEKDAYS_FULL_PT[getWeekdayIndex(dateStr)];
  return `${wd} · ${formatDateBr(dateStr)}`;
}

function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function todayIso() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let detail = `Erro ${res.status}`;
    try {
      const body = await res.json();
      if (body.detail) detail = body.detail;
    } catch {
      // ignora erro de parse
    }
    throw new Error(detail);
  }
  return res.json();
}

function showFloatingToast(message, kind = "info") {
  const el = document.getElementById("floating-toast");
  el.textContent = message;
  el.className = "floating-toast";
  if (kind === "error") el.classList.add("is-error");
  if (kind === "success") el.classList.add("is-success");
  el.hidden = false;
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => {
    el.hidden = true;
  }, 4200);
}

function showBanner(message, kind = "success") {
  const banner = document.getElementById("toast-banner");
  if (!message) {
    banner.hidden = true;
    return;
  }
  banner.textContent = message;
  banner.className = `toast-banner ${kind === "error" ? "is-error" : "is-success"}`;
  banner.hidden = false;
}

function isDayCustomized(day) {
  if (!state.config || !day) return false;
  for (const sector of state.config.sectors) {
    if (sector.is_separator) continue;
    const row = day.rows?.[sector.id] || {};
    if (
      (row.morning_pro || "") !== (sector.default_morning_pro || "") ||
      (row.morning_aux || "") !== (sector.default_morning_aux || "") ||
      (row.afternoon_pro || "") !== (sector.default_afternoon_pro || "") ||
      (row.afternoon_aux || "") !== (sector.default_afternoon_aux || "")
    ) {
      return true;
    }
  }
  return false;
}

function getDayByDate(dateStr) {
  return state.monthData?.days?.find((d) => d.date === dateStr) || null;
}

function getPairedDayDate(leftDate) {
  const days = state.monthData?.days || [];
  const startIdx = days.findIndex((d) => d.date === leftDate);
  if (startIdx === -1) return null;
  for (let i = startIdx + 1; i < days.length; i++) {
    if (days[i].status === "active") return days[i].date;
  }
  return null;
}

/* ---------- Inicialização & Carga ---------- */

function initMonthYearSelects() {
  const monthSel = document.getElementById("select-month");
  const yearSel = document.getElementById("select-year");

  monthSel.innerHTML = MONTHS_PT.map(
    (label, idx) => `<option value="${idx + 1}">${label}</option>`
  ).join("");

  const currentYear = new Date().getFullYear();
  const years = [];
  for (let y = currentYear - 1; y <= currentYear + 3; y++) {
    years.push(`<option value="${y}">${y}</option>`);
  }
  yearSel.innerHTML = years.join("");

  monthSel.value = String(state.month);
  yearSel.value = String(state.year);

  monthSel.addEventListener("change", () => {
    loadMonth(Number(yearSel.value), Number(monthSel.value));
  });
  yearSel.addEventListener("change", () => {
    loadMonth(Number(yearSel.value), Number(monthSel.value));
  });
}

async function bootstrap() {
  initMonthYearSelects();
  bindGlobalEvents();
  try {
    state.config = await api("/api/config");
    await loadMonth(state.year, state.month);
  } catch (err) {
    showBanner(`Falha ao carregar dados locais: ${err.message}`, "error");
  }
}

async function loadMonth(year, month) {
  await flushPendingSaves();
  state.year = year;
  state.month = month;
  document.getElementById("select-month").value = String(month);
  document.getElementById("select-year").value = String(year);
  showBanner("");

  const data = await api(`/api/months/${year}/${month}`);
  state.monthData = data;
  state.prevMonthData = null;

  const today = todayIso();
  const hasToday = data.days.find((d) => d.date === today);
  if (hasToday) {
    state.selectedDate = hasToday.date;
  } else {
    const firstActive = data.days.find((d) => d.status === "active");
    state.selectedDate = firstActive ? firstActive.date : data.days[0]?.date || null;
  }

  renderAll();
}

/* ---------- Renderização ---------- */

function renderAll() {
  renderSyncStatus();
  renderMonthRail();
  renderEditorStage();
}

function renderSyncStatus() {
  const pill = document.getElementById("sync-status");
  const m = state.monthData;
  if (!m) return;

  const hasSamba = Boolean(state.config?.samba_xlsx_path?.trim());
  if (!hasSamba) {
    pill.className = "status-pill status-neutral";
    pill.textContent = "Salvo localmente";
    return;
  }

  if (m.last_synced_at && (!m.updated_at || m.last_synced_at >= m.updated_at)) {
    const timePart = m.last_synced_at.slice(11, 16);
    pill.className = "status-pill status-synced";
    pill.textContent = `Sincronizado às ${timePart}`;
    return;
  }

  pill.className = "status-pill status-pending";
  pill.textContent = m.last_synced_at
    ? "Alterações pendentes no servidor"
    : "Ainda não publicado no servidor";
}

function renderMonthRail() {
  const listEl = document.getElementById("day-list");
  const summaryEl = document.getElementById("rail-summary");
  const days = state.monthData?.days || [];
  const conflicts = state.monthData?.conflicts || {};

  const activeCount = days.filter((d) => d.status === "active").length;
  const offCount = days.length - activeCount;
  const conflictDaysCount = days.filter((d) => (conflicts[d.date] || []).length > 0).length;

  summaryEl.textContent =
    `${activeCount} ativos · ${offCount} folgas` +
    (conflictDaysCount > 0 ? ` · ${conflictDaysCount} com aviso` : "");

  const filtered = days.filter((day) => {
    if (state.filter === "active") return day.status === "active";
    if (state.filter === "alerts") return (conflicts[day.date] || []).length > 0;
    return true;
  });

  if (filtered.length === 0) {
    listEl.innerHTML = `<div style="padding:14px 10px;color:#b4c0cc;font-size:0.8rem;">Nenhum dia neste filtro.</div>`;
    return;
  }

  // Calcula o número e intervalo de cada semana do mês para manter consistência com "Repetir semana"
  const monthWeeks = groupMonthIntoWeeks(state.monthData);
  const weekByDate = new Map();
  monthWeeks.forEach((w, idx) => {
    const startDay = Number(w.weekStart.split("-")[2]);
    const endDay = Number(w.weekEnd.split("-")[2]);
    const rangeLabel = startDay === endDay ? `${startDay}` : `${startDay} a ${endDay}`;
    const info = { num: idx + 1, label: `Semana ${idx + 1} (${rangeLabel})` };
    for (const d of days) {
      if (d.date >= w.weekStart && d.date <= w.weekEnd) {
        weekByDate.set(d.date, info);
      }
    }
  });

  let lastWeekNum = null;
  listEl.innerHTML = filtered
    .map((day) => {
      const dayNum = Number(day.date.split("-")[2]);
      const wdShort = WEEKDAYS_SHORT_PT[getWeekdayIndex(day.date)];
      const dayConflicts = conflicts[day.date] || [];
      const isSelected = day.date === state.selectedDate;
      const isOff = day.status === "off";
      const filled = !isOff && isDayCustomized(day);

      const weekInfo = weekByDate.get(day.date);
      let weekHeaderHtml = "";
      if (weekInfo && weekInfo.num !== lastWeekNum) {
        const isFirst = lastWeekNum === null;
        lastWeekNum = weekInfo.num;
        weekHeaderHtml = `<div class="week-divider ${isFirst ? "is-first" : ""}">${escapeHtml(weekInfo.label)}</div>`;
      }

      const classes = ["day-item"];
      if (isSelected) classes.push("is-selected");
      if (isOff) classes.push("is-off");

      let rightHtml = "";
      if (dayConflicts.length > 0) {
        rightHtml += `<span class="day-badge-alert" title="${dayConflicts.length} aviso(s)">!</span>`;
      }
      if (isOff) {
        rightHtml += `<span class="day-badge-off">${escapeHtml(day.note || "FOLGA")}</span>`;
      } else if (filled) {
        rightHtml += `<span class="day-status-icon is-filled" title="Preenchido" aria-label="Preenchido">&#10003;</span>`;
      } else {
        rightHtml += `<span class="day-status-icon" title="Em branco" aria-label="Em branco">&ndash;</span>`;
      }

      return `${weekHeaderHtml}
        <button type="button" class="${classes.join(" ")}" data-select-date="${day.date}">
          <span class="day-item-left">
            <span class="day-num">${dayNum}</span>
            <span class="day-wday">${wdShort}</span>
          </span>
          <span class="day-item-right">${rightHtml}</span>
        </button>
      `;
    })
    .join("");

  listEl.querySelector(".day-item.is-selected")?.scrollIntoView({ block: "nearest", inline: "center" });
}

function buildConflictCellSet(dateStr) {
  const list = state.monthData?.conflicts?.[dateStr] || [];
  const set = new Set();
  for (const item of list) {
    for (const c of item.cells || []) {
      set.add(`${c.row_id}:${c.field}`);
    }
  }
  return set;
}

function renderSheetCardHtml(day, isSecondary = false) {
  const sectors = state.config.sectors;
  const weekday = WEEKDAYS_FULL_PT[getWeekdayIndex(day.date)];
  const dateBr = formatDateBr(day.date);
  const conflictSet = buildConflictCellSet(day.date);
  const isOff = day.status === "off";

  const rowsHtml = sectors
    .map((sector) => {
      if (sector.is_separator) {
        return `
          <tr class="separator-row">
            <td class="separator-blank"></td>
            <td class="separator-blank"></td>
            <td class="separator-blank"></td>
            <td class="separator-blank"></td>
            <td class="separator-blank"></td>
          </tr>
        `;
      }

      const isLightSector = sector.dark_label === false || sector.label === "ESTERILIZAÇÃO";
      const slot = day.rows?.[sector.id] || {};
      const cellsHtml = SLOT_FIELDS.map((field) => {
        const val = slot[field] || "";
        const hasConflict = conflictSet.has(`${sector.id}:${field}`);
        return `
          <td class="slot-cell ${hasConflict ? "has-conflict" : ""}">
            <input
              type="text"
              class="slot-input"
              value="${escapeHtml(val)}"
              data-date="${day.date}"
              data-row-id="${sector.id}"
              data-field="${field}"
              autocomplete="off"
              spellcheck="false"
              ${isOff ? "disabled" : ""}
              aria-label="${escapeHtml(sector.label)} (${field})"
            />
            <button
              type="button"
              class="slot-clear-btn ${val ? "has-value" : ""}"
              tabindex="-1"
              title="Limpar célula"
              aria-label="Limpar célula"
              data-clear-cell="1"
              data-date="${day.date}"
              data-row-id="${sector.id}"
              data-field="${field}"
            >&times;</button>
          </td>
        `;
      }).join("");

      return `
        <tr>
          <th scope="row" class="sector-cell ${isLightSector ? "is-light-sector" : ""}" title="${escapeHtml(sector.label)}">${escapeHtml(sector.label)}</th>
          ${cellsHtml}
        </tr>
      `;
    })
    .join("");

  const offNotice = isOff
    ? `<div class="off-banner">
        <span>Dia marcado como <strong>Sem Expediente</strong>${day.note ? ` (${escapeHtml(day.note)})` : ""}. Não entra na folha impressa nem na aba do Excel.</span>
        ${isSecondary ? "" : `<button type="button" class="btn btn-sm btn-secondary" data-reactivate-date="${day.date}">Reativar dia</button>`}
      </div>`
    : "";

  return `
    <section class="sheet-card ${isOff ? "is-off-day" : ""}" data-sheet-date="${day.date}">
      ${offNotice}
      <table class="schedule-table">
        <colgroup>
          <col class="col-sector" />
          <col class="col-slot" />
          <col class="col-slot" />
          <col class="col-slot" />
          <col class="col-slot" />
        </colgroup>
        <thead>
          <tr>
            <th colspan="5" class="sheet-title-cell">${weekday}</th>
          </tr>
          <tr>
            <th colspan="5" class="sheet-date-cell">${dateBr}</th>
          </tr>
          <tr>
            <th class="sheet-colhead"></th>
            <th class="sheet-colhead">MANHÃ</th>
            <th class="sheet-colhead">AUXILIAR</th>
            <th class="sheet-colhead">TARDE</th>
            <th class="sheet-colhead">AUXILIAR</th>
          </tr>
        </thead>
        <tbody>
          ${rowsHtml}
        </tbody>
      </table>
    </section>
  `;
}

function renderEditorStage() {
  const day = getDayByDate(state.selectedDate);
  if (!day) return;

  const toggleBtn = document.getElementById("btn-toggle-off");
  const noteInput = document.getElementById("input-day-note");
  const isOff = day.status === "off";
  toggleBtn.textContent = isOff ? "Reativar dia" : "Marcar como Sem Expediente";
  toggleBtn.classList.toggle("is-active", isOff);
  noteInput.hidden = !isOff;
  noteInput.value = day.note || "";

  const viewBtn = document.getElementById("btn-view-mode");
  viewBtn.classList.toggle("is-active", state.sideBySide);

  const container = document.getElementById("sheets-container");
  container.classList.toggle("is-side-by-side", state.sideBySide);

  let html = renderSheetCardHtml(day, false);
  if (state.sideBySide) {
    const rightDate = getPairedDayDate(day.date);
    const rightDay = rightDate ? getDayByDate(rightDate) : null;
    if (rightDay) {
      html += renderSheetCardHtml(rightDay, true);
    }
  }
  container.innerHTML = html;

  renderConflictsPanel(day.date);
}

function renderConflictsPanel(dateStr) {
  const panel = document.getElementById("conflicts-panel");
  const listEl = document.getElementById("conflicts-list");
  const list = state.monthData?.conflicts?.[dateStr] || [];

  if (list.length === 0) {
    panel.hidden = true;
    listEl.innerHTML = "";
    return;
  }

  panel.hidden = false;
  listEl.innerHTML = list
    .map((c, idx) => {
      const firstCell = c.cells?.[0];
      return `
        <li>
          <button
            type="button"
            class="conflict-link"
            data-focus-date="${dateStr}"
            data-focus-row="${firstCell?.row_id || ""}"
            data-focus-field="${firstCell?.field || ""}"
            data-conflict-idx="${idx}"
          >${escapeHtml(c.message)}</button>
        </li>
      `;
    })
    .join("");
}

/* ---------- Persistência de Dia (Auto-save) ---------- */

function scheduleSaveDay(dateStr) {
  clearTimeout(state.saveTimers.get(dateStr));
  const timer = setTimeout(() => {
    persistDayNow(dateStr);
  }, 200);
  state.saveTimers.set(dateStr, timer);
}

async function flushPendingSaves() {
  const pendingDates = Array.from(state.saveTimers.keys());
  for (const dateStr of pendingDates) {
    clearTimeout(state.saveTimers.get(dateStr));
    state.saveTimers.delete(dateStr);
    await persistDayNow(dateStr);
  }
}

async function persistDayNow(dateStr) {
  state.saveTimers.delete(dateStr);
  const day = getDayByDate(dateStr);
  if (!day || !state.monthData) return;
  try {
    const updated = await api(
      `/api/months/${state.year}/${state.month}/days/${dateStr}`,
      {
        method: "PUT",
        body: JSON.stringify(day),
      }
    );
    state.monthData = updated;
    renderSyncStatus();
    renderMonthRail();
    refreshConflictHighlightsInDom();
    renderConflictsPanel(state.selectedDate);
  } catch (err) {
    showFloatingToast(`Erro ao salvar dia: ${err.message}`, "error");
  }
}

function refreshConflictHighlightsInDom() {
  document.querySelectorAll(".slot-input").forEach((input) => {
    const { date, rowId, field } = input.dataset;
    const conflictSet = buildConflictCellSet(date);
    const cell = input.closest(".slot-cell");
    if (cell) {
      cell.classList.toggle("has-conflict", conflictSet.has(`${rowId}:${field}`));
    }
  });
}

function setCellValue(dateStr, rowId, field, rawVal, immediate = false) {
  const upper = rawVal.toUpperCase();
  const day = getDayByDate(dateStr);
  if (!day) return;
  if (!day.rows[rowId]) {
    day.rows[rowId] = {
      morning_pro: "",
      morning_aux: "",
      afternoon_pro: "",
      afternoon_aux: "",
    };
  }
  day.rows[rowId][field] = upper;

  const input = document.querySelector(
    `.slot-input[data-date="${dateStr}"][data-row-id="${rowId}"][data-field="${field}"]`
  );
  if (input && input.value !== upper) {
    input.value = upper;
  }
  const clearBtn = input?.closest(".slot-cell")?.querySelector(".slot-clear-btn");
  if (clearBtn) {
    clearBtn.classList.toggle("has-value", Boolean(upper));
  }

  if (immediate) {
    persistDayNow(dateStr);
  } else {
    scheduleSaveDay(dateStr);
  }
}

/* ---------- Autocomplete Rápido por Papel ---------- */

function isAuxColumn(field) {
  return field === "morning_aux" || field === "afternoon_aux";
}

function buildAutocompleteItems(queryRaw, field) {
  const query = queryRaw.trim().toUpperCase();
  const targetRole = isAuxColumn(field) ? "auxiliar" : "profissional";
  const activePeople = (state.config?.people || []).filter((p) => p.active !== false);

  const primary = [];
  const secondary = [];

  for (const person of activePeople) {
    if (query && !person.name.includes(query)) continue;
    if (person.role === targetRole || person.role === "ambos") {
      primary.push({ ...person, group: "primary" });
    } else {
      secondary.push({ ...person, group: "secondary" });
    }
  }

  const items = [...primary, ...secondary];
  const exactExists = activePeople.some((p) => p.name === query);
  if (query && !exactExists) {
    items.push({
      type: "add_new",
      name: query,
      role: targetRole,
    });
  }
  return items;
}

function openAutocomplete(inputEl) {
  const { date, rowId, field } = inputEl.dataset;
  const items = buildAutocompleteItems(inputEl.value, field);
  state.ac = {
    input: inputEl,
    date,
    rowId,
    field,
    items,
    highlightIndex: 0,
  };
  renderAutocomplete();
}

function renderAutocomplete() {
  const pop = document.getElementById("autocomplete-popover");
  const { input, field, items, highlightIndex } = state.ac;
  if (!input || items.length === 0) {
    pop.hidden = true;
    return;
  }

  const isAux = isAuxColumn(field);
  const primaryTitle = isAux ? "Auxiliares" : "Profissionais";
  const secondaryTitle = isAux ? "Outros (Profissionais)" : "Outros (Auxiliares)";

  let renderedPrimaryHeader = false;
  let renderedSecondaryHeader = false;
  const chunks = [];

  items.forEach((item, idx) => {
    if (item.type === "add_new") {
      const roleLabel = item.role === "auxiliar" ? "Auxiliar" : "Profissional";
      chunks.push(`
        <button type="button" class="ac-option ac-add-new ${idx === highlightIndex ? "is-highlighted" : ""}" data-ac-idx="${idx}">
          <span>+ Adicionar "${escapeHtml(item.name)}"</span>
          <span class="ac-role-tag">${roleLabel}</span>
        </button>
      `);
      return;
    }

    if (item.group === "primary" && !renderedPrimaryHeader) {
      renderedPrimaryHeader = true;
      chunks.push(`<div class="ac-group-label">${primaryTitle}</div>`);
    } else if (item.group === "secondary" && !renderedSecondaryHeader) {
      renderedSecondaryHeader = true;
      chunks.push(`<div class="ac-group-label">${secondaryTitle}</div>`);
    }

    chunks.push(`
      <button type="button" class="ac-option ${idx === highlightIndex ? "is-highlighted" : ""}" data-ac-idx="${idx}">
        <span>${escapeHtml(item.name)}</span>
      </button>
    `);
  });

  pop.innerHTML = chunks.join("");
  pop.hidden = false;

  const rect = input.getBoundingClientRect();
  const popHeight = Math.min(280, pop.scrollHeight || 220);
  const spaceBelow = window.innerHeight - rect.bottom;
  const top = spaceBelow >= popHeight + 8
    ? rect.bottom + 4
    : Math.max(8, rect.top - popHeight - 4);
  const left = Math.min(rect.left, window.innerWidth - 260);

  pop.style.top = `${top}px`;
  pop.style.left = `${Math.max(8, left)}px`;
  pop.style.width = `${Math.max(rect.width, 210)}px`;

  const highlighted = pop.querySelector(".is-highlighted");
  highlighted?.scrollIntoView({ block: "nearest" });
}

function closeAutocomplete() {
  state.ac.input = null;
  document.getElementById("autocomplete-popover").hidden = true;
}

async function selectAutocompleteItem(idx) {
  const item = state.ac.items[idx];
  if (!item || !state.ac.input) return;

  const { input, date, rowId, field } = state.ac;
  if (item.type === "add_new") {
    try {
      state.config = await api("/api/people", {
        method: "POST",
        body: JSON.stringify({ name: item.name, role: item.role, active: true }),
      });
      showFloatingToast(`"${item.name}" adicionado à equipe.`, "success");
    } catch (err) {
      showFloatingToast(err.message, "error");
    }
  }

  setCellValue(date, rowId, field, item.name, true);
  closeAutocomplete();
  focusNextSlot(input);
}

function focusNextSlot(currentInput) {
  const inputs = Array.from(document.querySelectorAll(".slot-input:not(:disabled)"));
  const idx = inputs.indexOf(currentInput);
  if (idx >= 0 && idx + 1 < inputs.length) {
    inputs[idx + 1].focus();
    inputs[idx + 1].select();
  }
}

/* ---------- Cópia e Repetição de Semanas ---------- */

async function copyPreviousDay() {
  if (!state.selectedDate || !state.monthData) return;
  const days = state.monthData.days;
  const currentIdx = days.findIndex((d) => d.date === state.selectedDate);
  if (currentIdx <= 0) {
    showFloatingToast("Não há dia anterior neste mês para copiar.", "error");
    return;
  }

  let prevDay = null;
  for (let i = currentIdx - 1; i >= 0; i--) {
    if (days[i].status === "active") {
      prevDay = days[i];
      break;
    }
  }
  if (!prevDay) {
    showFloatingToast("Nenhum dia ativo anterior encontrado neste mês.", "error");
    return;
  }

  const updated = await api(`/api/months/${state.year}/${state.month}/copy-day`, {
    method: "POST",
    body: JSON.stringify({
      mode: "single",
      source_date: prevDay.date,
      target_date: state.selectedDate,
    }),
  });
  state.monthData = updated;
  renderAll();
  showFloatingToast(`Escala copiada de ${formatDateBr(prevDay.date)}.`, "success");
}

function openCopyFromDialog() {
  const select = document.getElementById("select-copy-source");
  const candidates = (state.monthData?.days || []).filter(
    (d) => d.date !== state.selectedDate && d.status === "active"
  );
  if (candidates.length === 0) {
    showFloatingToast("Não há outros dias ativos neste mês.", "error");
    return;
  }

  select.innerHTML = candidates
    .map((d) => {
      const filled = isDayCustomized(d) ? " (preenchido)" : "";
      return `<option value="${d.date}">${formatDayHeading(d.date)}${filled}</option>`;
    })
    .join("");
  document.getElementById("dialog-copy-from").showModal();
}

function groupMonthIntoWeeks(monthSchedule) {
  const weeks = [];
  let current = [];
  for (const day of monthSchedule.days || []) {
    if (current.length > 0 && getWeekdayIndex(day.date) === 0) {
      weeks.push(current);
      current = [];
    }
    current.push(day);
  }
  if (current.length > 0) weeks.push(current);

  return weeks.map((weekDays, idx) => {
    const activeDays = weekDays.filter((d) => d.status === "active");
    const filledDays = activeDays.filter((d) => isDayCustomized(d));
    const first = weekDays[0].date;
    const last = weekDays[weekDays.length - 1].date;
    return {
      sourceYear: monthSchedule.year,
      sourceMonth: monthSchedule.month,
      weekStart: first,
      weekEnd: last,
      label: `Semana ${idx + 1} (${formatDayMonthBr(first)} a ${formatDayMonthBr(last)}) - ${filledDays.length} de ${activeDays.length} dias preenchidos`,
      filledDays,
      filledCount: filledDays.length,
    };
  });
}

function updateRepeatWeekPreview() {
  const idx = Number(document.getElementById("select-source-week").value);
  const opt = state.weekOptions[idx];
  const out = document.getElementById("repeat-week-preview");
  if (!opt) {
    out.textContent = "";
    return;
  }
  if (opt.filledCount === 0) {
    out.textContent = "Atenção: esta semana ainda está vazia. Preencha pelo menos alguns dias dela antes de repetir.";
    out.className = "help-text is-err";
    return;
  }
  const dayNames = opt.filledDays.map((d) => WEEKDAYS_SHORT_PT[getWeekdayIndex(d.date)]).join(", ");
  out.textContent = `Dias que serão replicados: ${dayNames}.`;
  out.className = "help-text is-ok";
}

async function openRepeatWeekDialog() {
  await flushPendingSaves();
  const options = groupMonthIntoWeeks(state.monthData);

  // Carrega mês anterior para oferecer a última semana preenchida caso este mês esteja vazio
  let prevYear = state.year;
  let prevMonth = state.month - 1;
  if (prevMonth < 1) {
    prevMonth = 12;
    prevYear -= 1;
  }
  try {
    const prevData = await api(`/api/months/${prevYear}/${prevMonth}`);
    const prevWeeks = groupMonthIntoWeeks(prevData).filter((w) => w.filledCount > 0);
    if (prevWeeks.length > 0) {
      const lastPrev = prevWeeks[prevWeeks.length - 1];
      lastPrev.label = `Mês anterior (${MONTHS_PT[prevMonth - 1]}: ${formatDayMonthBr(lastPrev.weekStart)} a ${formatDayMonthBr(lastPrev.weekEnd)}) - ${lastPrev.filledCount} dias preenchidos`;
      options.push(lastPrev);
    }
  } catch {
    // ignora se mês anterior não existir
  }

  state.weekOptions = options;
  const sel = document.getElementById("select-source-week");
  sel.innerHTML = options
    .map((opt, idx) => `<option value="${idx}">${escapeHtml(opt.label)}</option>`)
    .join("");

  // Pré-seleciona a melhor semana: a do dia selecionado se preenchida, senão a primeira preenchida
  let bestIdx = options.findIndex(
    (o) => o.sourceMonth === state.month && state.selectedDate >= o.weekStart && state.selectedDate <= o.weekEnd && o.filledCount > 0
  );
  if (bestIdx === -1) {
    bestIdx = options.findIndex((o) => o.filledCount > 0);
  }
  if (bestIdx === -1) bestIdx = 0;

  sel.value = String(bestIdx);
  document.getElementById("chk-overwrite-filled").checked = false;
  updateRepeatWeekPreview();
  document.getElementById("dialog-repeat-week").showModal();
}

async function clearSelectedDay() {
  const day = getDayByDate(state.selectedDate);
  if (!day || !state.config) return;
  for (const sector of state.config.sectors) {
    if (sector.is_separator) continue;
    day.rows[sector.id] = {
      morning_pro: sector.default_morning_pro || "",
      morning_aux: sector.default_morning_aux || "",
      afternoon_pro: sector.default_afternoon_pro || "",
      afternoon_aux: sector.default_afternoon_aux || "",
    };
  }
  await persistDayNow(day.date);
  renderEditorStage();
  showFloatingToast("Dia restaurado para os valores padrão.", "info");
}

async function publishToSamba() {
  await flushPendingSaves();
  if (!state.config?.samba_xlsx_path?.trim()) {
    showBanner("Peça ao suporte de TI para configurar o caminho da planilha .xlsx em Config. TI.", "error");
    openSettingsDialog("samba");
    return;
  }

  const btn = document.getElementById("btn-publish-samba");
  btn.disabled = true;
  const origHtml = btn.innerHTML;
  btn.textContent = "Salvando no servidor...";

  try {
    const result = await api(`/api/months/${state.year}/${state.month}/publish`, {
      method: "POST",
    });
    state.monthData.last_synced_at = result.last_synced_at;
    renderSyncStatus();
    showBanner(
      `Aba "${result.tab_name}" gravada com sucesso (${result.active_days} dias em ${result.pairs} folhas A4) e backup automático criado.`,
      "success"
    );
    showFloatingToast(`Planilha atualizada: aba ${result.tab_name}.`, "success");
  } catch (err) {
    showBanner(err.message, "error");
    showFloatingToast(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = origHtml;
  }
}

/* ---------- Impressão A4 Paisagem ---------- */

function buildPrintTableHtml(day) {
  if (!day) return "<div></div>";
  const weekday = WEEKDAYS_FULL_PT[getWeekdayIndex(day.date)];
  const dateBr = formatDateBr(day.date);

  const rowsHtml = state.config.sectors
    .map((sector) => {
      if (sector.is_separator) {
        return `
          <tr class="p-sep">
            <td></td><td></td><td></td><td></td><td></td>
          </tr>
        `;
      }
      const isLightSector = sector.dark_label === false || sector.label === "ESTERILIZAÇÃO";
      const slot = day.rows?.[sector.id] || {};
      return `
        <tr>
          <td class="p-sector ${isLightSector ? "is-light-sector" : ""}">${escapeHtml(sector.label)}</td>
          <td>${escapeHtml(slot.morning_pro || "")}</td>
          <td>${escapeHtml(slot.morning_aux || "")}</td>
          <td>${escapeHtml(slot.afternoon_pro || "")}</td>
          <td>${escapeHtml(slot.afternoon_aux || "")}</td>
        </tr>
      `;
    })
    .join("");

  return `
    <table class="print-table">
      <thead>
        <tr><th colspan="5" class="p-title">${weekday}</th></tr>
        <tr><th colspan="5" class="p-date">${dateBr}</th></tr>
        <tr>
          <th class="p-colhead"></th>
          <th class="p-colhead">MANHÃ</th>
          <th class="p-colhead">AUXILIAR</th>
          <th class="p-colhead">TARDE</th>
          <th class="p-colhead">AUXILIAR</th>
        </tr>
      </thead>
      <tbody>${rowsHtml}</tbody>
    </table>
  `;
}

function renderPrintPreview() {
  const leftDate = document.getElementById("select-print-left").value;
  const rightDate = document.getElementById("select-print-right").value;
  const leftDay = getDayByDate(leftDate);
  const rightDay = rightDate ? getDayByDate(rightDate) : null;

  const html = `
    <div class="print-sheet-pair">
      ${buildPrintTableHtml(leftDay)}
      ${buildPrintTableHtml(rightDay)}
    </div>
  `;
  document.getElementById("print-preview-frame").innerHTML = html;
  document.getElementById("print-area").innerHTML = html;
}

function selectDefaultPrintPair() {
  const activeDays = (state.monthData?.days || []).filter((d) => d.status === "active");
  if (activeDays.length === 0) return;

  const today = todayIso();
  let leftIdx = activeDays.findIndex((d) => d.date >= today);
  if (leftIdx === -1) {
    leftIdx = activeDays.findIndex((d) => d.date === state.selectedDate);
  }
  if (leftIdx === -1) leftIdx = 0;

  const leftSel = document.getElementById("select-print-left");
  const rightSel = document.getElementById("select-print-right");
  leftSel.value = activeDays[leftIdx].date;
  rightSel.value = activeDays[leftIdx + 1] ? activeDays[leftIdx + 1].date : "";
  renderPrintPreview();
}

function openPrintDialog() {
  const activeDays = (state.monthData?.days || []).filter((d) => d.status === "active");
  if (activeDays.length === 0) {
    showFloatingToast("Não há dias ativos neste mês para imprimir.", "error");
    return;
  }

  const optionsHtml = activeDays
    .map((d) => `<option value="${d.date}">${formatDayHeading(d.date)}</option>`)
    .join("");

  const leftSel = document.getElementById("select-print-left");
  const rightSel = document.getElementById("select-print-right");
  leftSel.innerHTML = optionsHtml;
  rightSel.innerHTML = `<option value="">(Nenhum, apenas 1 dia)</option>${optionsHtml}`;

  selectDefaultPrintPair();
  document.getElementById("dialog-print").showModal();
}

/* ---------- Equipe da Clínica (acesso diário livre) ---------- */

function openTeamDialog() {
  state.teamDraft = structuredClone(state.config.people || []);
  document.getElementById("team-new-name").value = "";
  document.getElementById("team-people-search").value = "";
  renderTeamPeople();
  document.getElementById("dialog-team").showModal();
}

function renderTeamPeople() {
  const listEl = document.getElementById("team-people-list");
  const query = document.getElementById("team-people-search").value.trim().toUpperCase();
  const people = state.teamDraft
    .filter((p) => !query || p.name.includes(query))
    .sort((a, b) => a.name.localeCompare(b.name, "pt-BR"));

  if (people.length === 0) {
    listEl.innerHTML = `<p class="help-text">Nenhum nome cadastrado ainda. Adicione acima os profissionais e auxiliares da clínica.</p>`;
    return;
  }

  listEl.innerHTML = people
    .map((person) => {
      const idx = state.teamDraft.indexOf(person);
      return `
        <div class="settings-row">
          <strong>${escapeHtml(person.name)}</strong>
          <select class="input-field" data-team-role="${idx}" aria-label="Função de ${escapeHtml(person.name)}">
            <option value="auxiliar" ${person.role === "auxiliar" ? "selected" : ""}>Auxiliar</option>
            <option value="profissional" ${person.role === "profissional" ? "selected" : ""}>Profissional</option>
            <option value="ambos" ${person.role === "ambos" ? "selected" : ""}>Ambos</option>
          </select>
          <button type="button" class="btn btn-sm btn-danger-ghost" data-remove-team="${idx}">Remover</button>
        </div>
      `;
    })
    .join("");
}

async function saveTeamDialog() {
  try {
    const nextConfig = {
      ...state.config,
      people: state.teamDraft,
    };
    state.config = await api("/api/config", {
      method: "PUT",
      body: JSON.stringify(nextConfig),
    });
    document.getElementById("dialog-team").close();
    showFloatingToast("Equipe atualizada.", "success");
  } catch (err) {
    showFloatingToast(err.message, "error");
  }
}

/* ---------- Configurações Técnicas de TI (protegido contra alteração acidental) ---------- */

function setTiLockState(unlocked) {
  state.tiUnlocked = unlocked;
  const banner = document.getElementById("ti-lock-banner");
  const unlockBtn = document.getElementById("btn-unlock-ti");
  const saveBtn = document.getElementById("btn-save-settings");

  banner.classList.toggle("is-unlocked", unlocked);
  unlockBtn.textContent = unlocked ? "Bloquear novamente" : "Desbloquear ajustes de TI";
  saveBtn.disabled = !unlocked;

  banner.querySelector("span").textContent = unlocked
    ? "Edição de TI liberada. Atenção ao alterar o caminho único do Samba ou os setores."
    : "Protegido contra alterações acidentais. A clínica usa um único arquivo .xlsx no Samba e uma grade fixa de setores.";

  document.querySelectorAll("#dialog-settings .tab-panel").forEach((panel) => {
    panel.classList.toggle("is-locked", !unlocked);
  });
}

function openSettingsDialog(initialTab = "samba") {
  state.settingsDraft = structuredClone(state.config);
  document.getElementById("cfg-samba-path").value = state.settingsDraft.samba_xlsx_path || "";
  document.getElementById("cfg-tab-format").value = state.settingsDraft.tab_format || "MM-YYYY";
  document.getElementById("cfg-include-saturday").checked = Boolean(
    state.settingsDraft.include_saturday_by_default
  );
  document.getElementById("samba-test-result").textContent = "";
  document.getElementById("samba-test-result").className = "help-text";

  switchSettingsTab(initialTab);
  renderSettingsSectors();
  setTiLockState(false);
  document.getElementById("dialog-settings").showModal();
}

function switchSettingsTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    const active = btn.dataset.tab === tabName;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-selected", String(active));
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("is-active", panel.dataset.tabPanel === tabName);
  });
}

function renderSettingsSectors() {
  const listEl = document.getElementById("cfg-sectors-list");
  listEl.innerHTML = state.settingsDraft.sectors
    .map((sec, idx) => {
      if (sec.is_separator) {
        return `
          <div class="sector-cfg-row is-sep">
            <span>Linha separadora em branco</span>
            <button type="button" class="btn btn-sm btn-danger-ghost" data-remove-sector="${idx}">Remover</button>
          </div>
        `;
      }
      return `
        <div class="sector-cfg-row">
          <input type="text" class="input-field" value="${escapeHtml(sec.label)}" data-sector-label="${idx}" aria-label="Nome do setor ${idx + 1}" placeholder="Nome do setor" />
          <input type="text" class="input-field" value="${escapeHtml(sec.default_morning_pro || "")}" data-sector-def-m="${idx}" aria-label="Padrão manhã de ${escapeHtml(sec.label)}" placeholder="Padrão Manhã (opcional)" />
          <input type="text" class="input-field" value="${escapeHtml(sec.default_afternoon_pro || "")}" data-sector-def-t="${idx}" aria-label="Padrão tarde de ${escapeHtml(sec.label)}" placeholder="Padrão Tarde (opcional)" />
          <button type="button" class="btn btn-sm btn-danger-ghost" data-remove-sector="${idx}">Remover</button>
        </div>
      `;
    })
    .join("");
}

async function saveSettingsDialog() {
  if (!state.tiUnlocked) return;
  state.settingsDraft.samba_xlsx_path = document.getElementById("cfg-samba-path").value.trim();
  state.settingsDraft.tab_format = document.getElementById("cfg-tab-format").value;
  state.settingsDraft.include_saturday_by_default =
    document.getElementById("cfg-include-saturday").checked;
  state.settingsDraft.people = state.config.people;

  try {
    state.config = await api("/api/config", {
      method: "PUT",
      body: JSON.stringify(state.settingsDraft),
    });
    document.getElementById("dialog-settings").close();
    await loadMonth(state.year, state.month);
    showFloatingToast("Configurações de TI salvas.", "success");
  } catch (err) {
    showFloatingToast(err.message, "error");
  }
}

/* ---------- Eventos ---------- */

function bindGlobalEvents() {
  document.getElementById("btn-prev-month").addEventListener("click", () => {
    let m = state.month - 1;
    let y = state.year;
    if (m < 1) {
      m = 12;
      y -= 1;
    }
    loadMonth(y, m);
  });

  document.getElementById("btn-next-month").addEventListener("click", () => {
    let m = state.month + 1;
    let y = state.year;
    if (m > 12) {
      m = 1;
      y += 1;
    }
    loadMonth(y, m);
  });

  document.querySelectorAll(".filter-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      state.filter = chip.dataset.filter;
      document.querySelectorAll(".filter-chip").forEach((c) => {
        c.classList.toggle("is-active", c === chip);
      });
      renderMonthRail();
    });
  });

  document.getElementById("day-list").addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-select-date]");
    if (!btn) return;
    await flushPendingSaves();
    state.selectedDate = btn.dataset.selectDate;
    renderMonthRail();
    renderEditorStage();
  });

  const sheetsContainer = document.getElementById("sheets-container");

  sheetsContainer.addEventListener("focusin", (e) => {
    const input = e.target.closest(".slot-input");
    if (input) {
      openAutocomplete(input);
    }
  });

  sheetsContainer.addEventListener("input", (e) => {
    const input = e.target.closest(".slot-input");
    if (!input) return;
    const { date, rowId, field } = input.dataset;
    const pos = input.selectionStart;
    setCellValue(date, rowId, field, input.value, false);
    if (pos !== null) {
      try {
        input.setSelectionRange(pos, pos);
      } catch {
        // ignora se não suportado
      }
    }
    openAutocomplete(input);
  });

  sheetsContainer.addEventListener("keydown", (e) => {
    const input = e.target.closest(".slot-input");
    if (!input) return;
    const pop = document.getElementById("autocomplete-popover");
    const isOpen = !pop.hidden;

    if (e.key === "ArrowDown" && isOpen) {
      e.preventDefault();
      state.ac.highlightIndex =
        (state.ac.highlightIndex + 1) % state.ac.items.length;
      renderAutocomplete();
      return;
    }

    if (e.key === "ArrowUp" && isOpen) {
      e.preventDefault();
      state.ac.highlightIndex =
        (state.ac.highlightIndex - 1 + state.ac.items.length) %
        state.ac.items.length;
      renderAutocomplete();
      return;
    }

    if (e.key === "Enter") {
      e.preventDefault();
      if (isOpen && state.ac.items.length > 0 && input.value.trim() !== "") {
        selectAutocompleteItem(state.ac.highlightIndex);
      } else {
        closeAutocomplete();
        focusNextSlot(input);
      }
      return;
    }

    if (e.key === "Escape" && isOpen) {
      e.preventDefault();
      closeAutocomplete();
      return;
    }

    if (e.key === "Tab") {
      closeAutocomplete();
    }
  });

  sheetsContainer.addEventListener("focusout", () => {
    setTimeout(() => {
      if (!document.activeElement?.closest(".slot-input")) {
        closeAutocomplete();
      }
    }, 120);
  });

  sheetsContainer.addEventListener("click", (e) => {
    const clearBtn = e.target.closest("[data-clear-cell]");
    if (clearBtn) {
      const { date, rowId, field } = clearBtn.dataset;
      setCellValue(date, rowId, field, "", true);
      return;
    }
    const reactivateBtn = e.target.closest("[data-reactivate-date]");
    if (reactivateBtn) {
      const day = getDayByDate(reactivateBtn.dataset.reactivateDate);
      if (day) {
        day.status = "active";
        day.note = "";
        persistDayNow(day.date).then(() => renderEditorStage());
      }
    }
  });

  document.getElementById("autocomplete-popover").addEventListener("mousedown", (e) => {
    const opt = e.target.closest("[data-ac-idx]");
    if (!opt) return;
    e.preventDefault();
    selectAutocompleteItem(Number(opt.dataset.acIdx));
  });

  document.getElementById("conflicts-list").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-focus-row]");
    if (!btn) return;
    const { focusDate, focusRow, focusField } = btn.dataset;
    const target = document.querySelector(
      `.slot-input[data-date="${focusDate}"][data-row-id="${focusRow}"][data-field="${focusField}"]`
    );
    target?.focus();
    target?.select();
  });

  document.getElementById("btn-toggle-off").addEventListener("click", async () => {
    const day = getDayByDate(state.selectedDate);
    if (!day) return;
    day.status = day.status === "off" ? "active" : "off";
    if (day.status === "active") day.note = "";
    await persistDayNow(day.date);
    renderEditorStage();
  });

  document.getElementById("input-day-note").addEventListener("input", (e) => {
    const day = getDayByDate(state.selectedDate);
    if (!day) return;
    day.note = e.target.value;
    scheduleSaveDay(day.date);
  });

  document.getElementById("btn-view-mode").addEventListener("click", () => {
    state.sideBySide = !state.sideBySide;
    renderEditorStage();
  });

  document.getElementById("btn-copy-prev").addEventListener("click", copyPreviousDay);
  document.getElementById("btn-copy-from").addEventListener("click", openCopyFromDialog);
  document.getElementById("btn-clear-day").addEventListener("click", clearSelectedDay);

  document.getElementById("btn-confirm-copy-from").addEventListener("click", async () => {
    const sourceDate = document.getElementById("select-copy-source").value;
    if (!sourceDate || !state.selectedDate) return;
    const updated = await api(`/api/months/${state.year}/${state.month}/copy-day`, {
      method: "POST",
      body: JSON.stringify({
        mode: "single",
        source_date: sourceDate,
        target_date: state.selectedDate,
      }),
    });
    state.monthData = updated;
    document.getElementById("dialog-copy-from").close();
    renderAll();
    showFloatingToast(`Escala copiada de ${formatDateBr(sourceDate)}.`, "success");
  });

  // Repetir semana no mês
  document.getElementById("btn-repeat-week").addEventListener("click", openRepeatWeekDialog);
  document.getElementById("select-source-week").addEventListener("change", updateRepeatWeekPreview);
  document.getElementById("btn-confirm-repeat-week").addEventListener("click", async () => {
    const opt = state.weekOptions[Number(document.getElementById("select-source-week").value)];
    if (!opt || opt.filledCount === 0) {
      showFloatingToast("Escolha uma semana que já tenha dias preenchidos.", "error");
      return;
    }
    const overwrite = document.getElementById("chk-overwrite-filled").checked;
    try {
      const updated = await api(`/api/months/${state.year}/${state.month}/repeat-week`, {
        method: "POST",
        body: JSON.stringify({
          source_year: opt.sourceYear,
          source_month: opt.sourceMonth,
          week_start_date: opt.weekStart,
          week_end_date: opt.weekEnd,
          overwrite_filled: overwrite,
        }),
      });
      const count = updated.applied_count ?? 0;
      state.monthData = updated;
      document.getElementById("dialog-repeat-week").close();
      renderAll();
      showFloatingToast(`Semana replicada em ${count} dia(s) do mês.`, "success");
    } catch (err) {
      showFloatingToast(err.message, "error");
    }
  });

  // Barra superior
  document.getElementById("btn-open-team").addEventListener("click", openTeamDialog);
  document.getElementById("btn-publish-samba").addEventListener("click", publishToSamba);
  document.getElementById("btn-open-print").addEventListener("click", openPrintDialog);
  document.getElementById("btn-open-settings").addEventListener("click", () => openSettingsDialog("samba"));

  document.getElementById("select-print-left").addEventListener("change", renderPrintPreview);
  document.getElementById("select-print-right").addEventListener("change", renderPrintPreview);
  document.getElementById("btn-print-today-pair").addEventListener("click", selectDefaultPrintPair);
  document.getElementById("btn-execute-print").addEventListener("click", () => {
    renderPrintPreview();
    window.print();
  });

  document.querySelectorAll("[data-close-dialog]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById(btn.dataset.closeDialog).close();
    });
  });

  // Equipe
  document.getElementById("btn-add-person-team").addEventListener("click", () => {
    const nameInput = document.getElementById("team-new-name");
    const roleSel = document.getElementById("team-new-role");
    const name = nameInput.value.trim().toUpperCase();
    if (!name) return;
    if (state.teamDraft.some((p) => p.name === name)) {
      showFloatingToast(`"${name}" já está na equipe.`, "error");
      return;
    }
    state.teamDraft.push({ name, role: roleSel.value, active: true });
    nameInput.value = "";
    renderTeamPeople();
  });

  document.getElementById("team-people-search").addEventListener("input", renderTeamPeople);

  document.getElementById("team-people-list").addEventListener("change", (e) => {
    const roleSel = e.target.closest("[data-team-role]");
    if (!roleSel) return;
    state.teamDraft[Number(roleSel.dataset.teamRole)].role = roleSel.value;
  });

  document.getElementById("team-people-list").addEventListener("click", (e) => {
    const remBtn = e.target.closest("[data-remove-team]");
    if (!remBtn) return;
    state.teamDraft.splice(Number(remBtn.dataset.removeTeam), 1);
    renderTeamPeople();
  });

  document.getElementById("btn-save-team").addEventListener("click", saveTeamDialog);

  // Configurações de TI
  document.getElementById("btn-unlock-ti").addEventListener("click", () => {
    setTiLockState(!state.tiUnlocked);
  });

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchSettingsTab(btn.dataset.tab));
  });

  document.getElementById("btn-test-samba").addEventListener("click", async () => {
    const path = document.getElementById("cfg-samba-path").value.trim();
    const out = document.getElementById("samba-test-result");
    out.textContent = "Verificando acesso...";
    out.className = "help-text";
    try {
      const res = await api("/api/samba/test", {
        method: "POST",
        body: JSON.stringify({ path }),
      });
      out.textContent = res.message;
      out.className = `help-text ${res.ok ? "is-ok" : "is-err"}`;
    } catch (err) {
      out.textContent = err.message;
      out.className = "help-text is-err";
    }
  });

  document.getElementById("cfg-sectors-list").addEventListener("input", (e) => {
    const labelEl = e.target.closest("[data-sector-label]");
    if (labelEl) {
      state.settingsDraft.sectors[Number(labelEl.dataset.sectorLabel)].label =
        labelEl.value.toUpperCase();
    }
    const defMEl = e.target.closest("[data-sector-def-m]");
    if (defMEl) {
      state.settingsDraft.sectors[Number(defMEl.dataset.sectorDefM)].default_morning_pro =
        defMEl.value.toUpperCase();
    }
    const defTEl = e.target.closest("[data-sector-def-t]");
    if (defTEl) {
      state.settingsDraft.sectors[Number(defTEl.dataset.sectorDefT)].default_afternoon_pro =
        defTEl.value.toUpperCase();
    }
  });

  document.getElementById("cfg-sectors-list").addEventListener("click", (e) => {
    const remBtn = e.target.closest("[data-remove-sector]");
    if (!remBtn) return;
    state.settingsDraft.sectors.splice(Number(remBtn.dataset.removeSector), 1);
    renderSettingsSectors();
  });

  document.getElementById("btn-add-sector-row").addEventListener("click", () => {
    state.settingsDraft.sectors.push({
      id: `setor_${Date.now()}`,
      label: "NOVO SETOR",
      is_separator: false,
      default_morning_pro: "",
      default_morning_aux: "",
      default_afternoon_pro: "",
      default_afternoon_aux: "",
    });
    renderSettingsSectors();
  });

  document.getElementById("btn-add-separator-row").addEventListener("click", () => {
    state.settingsDraft.sectors.push({
      id: `sep_${Date.now()}`,
      label: "",
      is_separator: true,
      default_morning_pro: "",
      default_morning_aux: "",
      default_afternoon_pro: "",
      default_afternoon_aux: "",
    });
    renderSettingsSectors();
  });

  document.getElementById("btn-save-settings").addEventListener("click", saveSettingsDialog);
}

bootstrap();
