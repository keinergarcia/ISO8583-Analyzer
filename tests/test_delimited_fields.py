# -*- coding: utf-8 -*-
"""Desglose de campos compuestos DE60 / DE61 / DE63.

Verifica que el valor original no se altere y que la interfaz muestre los
campos internos separados, numerados y con su conteo.
"""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QFrame, QLabel

import core.api as api
from core.delimited_fields import COMPOSITE_FIELDS, split_field
from tests.fixtures.frames import (
    FRAME_HYBRID,
    FRAME_POLARIS_0800,
    FRAME_POLARIS_0810,
    FRAME_PROMERICA_DE63,
)

PROFILE = "promerica"

# Trama enviada por el usuario: idéntica a la 0800 salvo DE11 y DE61, con el
# texto de aplicación encapsulado tras DE64 (34 bytes: 6 dentro + 28 después).
FRAME_USER_DE64 = (
    "00EA6000010001080020200000008000099300200000253030303134363235"
    "0167"
    "44415441464153547C504F537C4E4557504F537C4E4557393232307C57494649"
    "7C31302E3139372E372E3130357C34303A34353A64613A38313A36653A6430"
    "7C4E554C4C7C4833523030303230303031343632357C4E417C307C307C4E41"
    "7C39347C38337C302C302C302C307C307C4E417C506F6C6172697320436C6F"
    "75645F365F32325F31305F3236313230337C66623265633663333765626139"
    "6366397C31322E352E3132"
    "0022636F6D2E646F"
    "776E6C6F61646D616E616765722D362E32322E31302D323631323033"
)


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _fields(frame=FRAME_POLARIS_0800):
    result = api.decode(frame, profile_name=PROFILE).legacy
    return result, {f.number: f for f in result.fields}


# ------------------------------------------------------------------ core


def test_de60_lista_de_tres_campos_y_subcampos():
    _, fields = _fields(FRAME_PROMERICA_DE63)
    b = split_field(fields[60])
    assert b.kind == "list"
    assert b.count == 3
    assert [e.value for e in b.elements] == [
        "9220_9222428677_20250521_095832_148",
        "NEW9220",
        "9222428677",
    ]
    # El primer elemento muestra sus 5 subcampos sin alterar el valor.
    assert "Subcampos (5)" in b.elements[0].detail
    assert "20250521" in b.elements[0].detail


def test_de61_pipe_separa_todos_los_campos():
    _, fields = _fields()
    b = split_field(fields[61])
    assert b.kind == "pipe"
    assert b.count == 21
    assert b.elements[0].value == "DATAFAST"
    assert b.elements[5].note == "IP"
    assert b.elements[6].note == "MAC"
    assert b.elements[15].note == "4 valores"
    assert b.elements[-1].value == "12.5.12"


def test_de61_conserva_campos_vacios():
    _, fields = _fields(FRAME_POLARIS_0810)
    b = split_field(fields[61])
    assert b.count == 17
    assert b.elements[0].value == ""
    assert b.elements[0].note == "vacío"


def test_de63_json_aplana_registro_anidado():
    _, fields = _fields(FRAME_PROMERICA_DE63)
    b = split_field(fields[63])
    assert b.kind == "json"
    assert b.count == 5
    assert [e.value for e in b.elements] == [
        "GENERIC", "PROMERICA", "COMPRA_PAGO_RAPIDO", "MERCHANT_COPY", "V1",
    ]
    assert "registro anidado" in b.note


def test_de63_pipe_tambien_se_desglosa():
    _, fields = _fields(FRAME_POLARIS_0810)
    b = split_field(fields[63])
    assert b.kind == "pipe"
    assert b.count == 8
    assert b.elements[0].value == "all"
    assert b.elements[2].value.startswith("BIENVENUE AGENT POLARIS")


def test_campo_simple_no_se_desglosa():
    _, fields = _fields(FRAME_POLARIS_0800)
    b = split_field(fields[3])
    assert b.is_structured is False
    assert b.count == 0


def test_de60_texto_libre_no_se_desglosa():
    _, fields = _fields(FRAME_POLARIS_0810)
    b = split_field(fields[60])
    assert b.is_structured is False


def test_valor_original_intacto_tras_desglose():
    _, fields = _fields()
    antes = fields[61].value
    split_field(fields[61])
    assert fields[61].value == antes
    assert set(COMPOSITE_FIELDS) == {60, 61, 63}


# --------------------------------------------------------------------- UI


def _element_rows(card):
    return [w for w in card.findChildren(QFrame) if w.objectName() == "elementRow"]


def test_ui_muestra_tabla_de_campos_internos(qapp):
    from ui.main_window import MainWindow

    window = MainWindow()
    _, fields = _fields()
    card = window._field_card(fields[61])
    rows = _element_rows(card)
    assert len(rows) == 21
    # El valor principal sigue siendo el literal original.
    value_labels = [c for c in card.findChildren(QLabel)
                    if c.objectName() == "fieldValue"]
    assert len(value_labels) == 1
    assert value_labels[0].text() == fields[61].value


def test_ui_de63_muestra_cinco_campos_internos(qapp):
    from ui.main_window import MainWindow

    window = MainWindow()
    _, fields = _fields(FRAME_PROMERICA_DE63)
    card = window._field_card(fields[63])
    assert len(_element_rows(card)) == 5


def test_resultados_no_se_comprimen_al_decodificar(qapp):
    """Regresión visual: las tarjetas deben conservar su altura real."""
    from ui.main_window import MainWindow

    window = MainWindow()
    window.resize(1280, 820)
    window.show()
    window.input_edit.setPlainText(FRAME_POLARIS_0800)
    window._analyze()

    card = window.results_layout.itemAt(0).widget()
    assert card is not None
    assert card.height() > 60
    label = card.findChildren(QLabel)[0]
    assert label.height() > 0


# ------------------------------------------------- DE64 / payload / resumen


def test_de64_payload_pertenece_a_la_trama_actual():
    """El texto tras DE64 está físicamente en la trama, no es dato viejo."""
    result = api.decode(FRAME_USER_DE64, profile_name=PROFILE).legacy
    payload = result.trailing_payload
    assert payload is not None
    assert payload.status == "confirmed"
    assert payload.kind == "text"
    assert payload.declared_length == 34
    assert payload.available_length == 34
    assert payload.offset_hex == 404  # byte 202: después del prefijo 0x0022
    assert payload.preview == "com.downloadmanager-6.22.10-261203"

    de64 = next(f for f in result.fields if f.number == 64)
    assert de64.offset_hex == 400  # byte 200
    inside = (de64.offset_hex + len(de64.raw_hex) - payload.offset_hex) // 2
    assert inside == 6
    assert payload.available_length - inside == 28


def test_payload_cambia_con_la_trama_y_no_queda_cacheado():
    """Al decodificar otra trama, el texto posterior se recalcula."""
    old = "636F6D2E646F776E6C6F61646D616E616765722D362E32322E31302D323631323033"
    new = "636F6D2E646F776E6C6F61646D616E616765722D392E39392E39392D393939393939"
    assert old in FRAME_USER_DE64
    changed = FRAME_USER_DE64.replace(old, new)
    assert changed != FRAME_USER_DE64

    first = api.decode(FRAME_USER_DE64, profile_name=PROFILE).legacy
    second = api.decode(changed, profile_name=PROFILE).legacy
    assert first.trailing_payload.preview == "com.downloadmanager-6.22.10-261203"
    assert second.trailing_payload.preview == "com.downloadmanager-9.99.99-999999"


def test_ui_payload_de64_muestra_procedencia(qapp):
    from ui.main_window import MainWindow

    window = MainWindow()
    result = api.decode(FRAME_USER_DE64, profile_name=PROFILE).legacy
    window._build_results(result)

    texts = [label.text() for label in window.results_container.findChildren(QLabel)]
    assert "DE64 · byte 200" in texts
    assert "6 bytes dentro de DE64 + 28 bytes posteriores" in texts
    assert "com.downloadmanager-6.22.10-261203" in texts
    assert "Contenido reconstruido desde esta trama" in texts
    # También aparece junto al propio DE64, sin depender de la tarjeta aparte.
    assert "Payload interno (34 bytes)" in texts
    assert "6 bytes en este campo + 28 posteriores" in texts


def test_resumen_no_se_muestra_si_no_hay_datos(qapp):
    from ui.main_window import MainWindow

    window = MainWindow()
    result = api.decode(FRAME_USER_DE64, profile_name=PROFILE).legacy
    window._build_results(result)

    titles = [label.text() for label in window.results_container.findChildren(QLabel)
              if label.objectName() == "sectionTitle"]
    assert "Resumen de Transacción" not in titles


def test_resumen_se_muestra_si_hay_datos(qapp):
    from ui.main_window import MainWindow

    result = api.decode(FRAME_HYBRID).legacy
    window = MainWindow()
    window._build_results(result)

    titles = [label.text() for label in window.results_container.findChildren(QLabel)
              if label.objectName() == "sectionTitle"]
    assert "Resumen de Transacción" in titles


def test_longitud_contabiliza_el_payload_posterior(qapp):
    """234 bytes declarados = 206 de campos + 28 posteriores; sin falso error."""
    from ui.main_window import MainWindow

    result = api.decode(FRAME_USER_DE64, profile_name=PROFILE).legacy
    window = MainWindow()
    window._build_results(result)

    texts = [label.text() for label in window.results_container.findChildren(QLabel)]
    assert "Campos consumidos" in texts
    assert "206 bytes" in texts
    assert "Bytes posteriores" in texts
    assert "28 bytes" in texts
    assert "Total" in texts
    assert "234 bytes" in texts
    assert "✓ Longitud consistente: incluye 28 bytes posteriores" in texts
    assert "⚠ La longitud declarada no cubre el payload posterior" not in texts
    assert "⚠ No coincide con el contenido" not in texts


def test_desglose_es_plegable_y_empieza_cerrado(qapp):
    from ui.main_window import MainWindow
    from ui.widgets import CollapsibleSection

    _, fields = _fields()
    window = MainWindow()
    card = window._field_card(fields[61])
    sections = card.findChildren(CollapsibleSection)
    assert len(sections) == 1
    section = sections[0]
    assert section.collapsed is True
    assert section._content.isHidden()

    section.set_collapsed(False)
    assert section.collapsed is False
    assert not section._content.isHidden()
    assert "21 campos" in section._title.text()
    assert "«|»" in section._title.text()
