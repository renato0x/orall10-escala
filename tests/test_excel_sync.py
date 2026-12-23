"""Testes de publicação segura na planilha .xlsx do servidor Samba."""

from openpyxl import Workbook, load_workbook

from app.excel_sync import ExcelSyncError, check_samba_status, publish_month_to_xlsx
from app.models import SlotValue
from app.storage import load_config, load_or_create_month


def test_publish_preserves_historical_sheet_creates_backup_and_formats_tab(tmp_path, monkeypatch):
    monkeypatch.setenv("ORALL10_DATA_DIR", str(tmp_path / "app_data"))

    # Cria uma planilha existente simulando o histórico da clínica
    xlsx_path = tmp_path / "Escala_Historico.xlsx"
    wb_init = Workbook()
    hist_ws = wb_init.active
    hist_ws.title = "Historico"
    hist_ws["A1"] = "ESCALA ANTIGA 2024"
    hist_ws["B2"] = "=1+1"
    wb_init.save(xlsx_path)

    cfg = load_config()
    cfg.samba_xlsx_path = str(xlsx_path)

    month = load_or_create_month(2026, 12, cfg)
    d9 = next(d for d in month.days if d.date == "2026-12-09")
    d9.rows["orto_fundo_1"] = SlotValue(afternoon_pro="DRA. EXEMPLO A", afternoon_aux="AUX. EXEMPLO 1")
    d10 = next(d for d in month.days if d.date == "2026-12-10")
    d10.rows["cg_frente_1"] = SlotValue(
        morning_pro="DRA. EXEMPLO B",
        morning_aux="AUX. EXEMPLO 2",
        afternoon_pro="DRA. EXEMPLO B",
        afternoon_aux="AUX. EXEMPLO 3",
    )

    result = publish_month_to_xlsx(month, cfg)
    assert result["tab_name"] == "12-2026"
    assert result["pairs"] >= 1
    assert result["backup_path"] is not None

    # Confirma backup criado
    backups = list((tmp_path / "backups_orall10").glob("Escala_Historico_*.xlsx"))
    assert len(backups) == 1

    # Confirma aba histórica preservada e aba mensal gerada corretamente
    wb_out = load_workbook(xlsx_path)
    assert wb_out.sheetnames == ["Historico", "12-2026"]
    assert wb_out["Historico"]["A1"].value == "ESCALA ANTIGA 2024"
    assert wb_out["Historico"]["B2"].value == "=1+1"

    ws_dec = wb_out["12-2026"]
    assert ws_dec.page_setup.orientation == ws_dec.ORIENTATION_LANDSCAPE
    assert str(ws_dec.page_setup.paperSize) == str(ws_dec.PAPERSIZE_A4)
    assert len(ws_dec.row_breaks.brk) == result["pairs"] - 1

    all_values = [
        cell.value
        for row in ws_dec.iter_rows(values_only=False)
        for cell in row
        if cell.value is not None
    ]
    assert "9/12/2026" in all_values
    assert "10/12/2026" in all_values
    assert "DRA. EXEMPLO A" in all_values
    assert "DRA. EXEMPLO B" in all_values

    # Confirma fidelidade ao modelo oficial: linha separadora branca e ESTERILIZAÇÃO clara
    # Linha 1=dia semana, 2=data, 3=colunas, 4..7=ORTO FUNDO, 8=separador 1, 18=ESTERILIZAÇÃO
    assert ws_dec["A4"].fill.start_color.rgb.endswith("3B3E42")
    assert ws_dec["A8"].fill.start_color.rgb.endswith("FFFFFF")
    assert ws_dec["A18"].value == "ESTERILIZAÇÃO"
    assert ws_dec["A18"].fill.start_color.rgb.endswith("FFFFFF")

    # Re-publicar atualiza sem duplicar abas
    publish_month_to_xlsx(month, cfg)
    wb_re = load_workbook(xlsx_path)
    assert wb_re.sheetnames == ["Historico", "12-2026"]


def test_lock_file_blocks_publish_with_friendly_message(tmp_path, monkeypatch):
    monkeypatch.setenv("ORALL10_DATA_DIR", str(tmp_path / "app_data"))

    xlsx_path = tmp_path / "Escala.xlsx"
    Workbook().save(xlsx_path)
    lock_file = tmp_path / "~$Escala.xlsx"
    lock_file.write_text("locked", encoding="utf-8")

    status = check_samba_status(str(xlsx_path))
    assert status["ok"] is False
    assert status["locked"] is True
    assert "aberta no Excel" in status["message"]

    cfg = load_config()
    cfg.samba_xlsx_path = str(xlsx_path)
    month = load_or_create_month(2026, 12, cfg)

    try:
        publish_month_to_xlsx(month, cfg)
        assert False, "Era esperado ExcelSyncError quando há arquivo de bloqueio"
    except ExcelSyncError as exc:
        assert "aberta no Excel" in str(exc)
