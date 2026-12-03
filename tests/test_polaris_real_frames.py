# -*- coding: utf-8 -*-
"""Tests de regresión con dos tramas reales Polaris/Promerica.

Cubren dos casos que el motor no resolvía:

- 0800 TX (consulta): longitud 00EA + TPDU, campos [3, 11, 41, 61, 64]. El
  DE64 es un MAC fixed de 8 bytes cuyo prefijo interno (0x0022 = 34) declara
  un payload de texto que continúa tras el campo. No debe quedar nada "sin
  analizar".
- 0810 RX (respuesta): la trama NO lleva campo de longitud (empieza en el
  TPDU), y el prefijo de DE63 es un entero binario big-endian (0x0085 = 133),
  no un BCD de 4 dígitos (85). Debe consumirse la trama completa.
"""

import core.api as api
from core.validation import SEVERITY_WARNING, validate_result
from tests.fixtures.frames import FRAME_POLARIS_0800, FRAME_POLARIS_0810

PROMERICA_PROFILE = "promerica"


def _fields(result):
    return {f.number: f for f in result.fields}


def test_pick_profile_selects_promerica_for_polaris_frames():
    assert api.pick_profile(FRAME_POLARIS_0800) == PROMERICA_PROFILE
    assert api.pick_profile(FRAME_POLARIS_0810) == PROMERICA_PROFILE


# ---------------------------------------------------------------------------
# 0800 TX (consulta)
# ---------------------------------------------------------------------------

def test_polaris_0800_headers_and_fields():
    r = api.decode(FRAME_POLARIS_0800, profile_name=PROMERICA_PROFILE).legacy
    assert r.mti.hex == "0800"
    assert r.mti_offset_bytes == 7
    assert r.tpdu.hex == "6000010001"
    assert r.length_hex == "00ea"
    assert r.length_value == 234
    assert r.active_fields == [3, 11, 41, 61, 64]
    assert not r.errors

    fields = _fields(r)
    assert fields[3].value == "930020"
    assert fields[11].value == "000002"
    assert fields[41].value == "00014625"
    assert fields[61].length_digits == 167
    assert fields[61].value.endswith("12.5.12")


def test_polaris_0800_de64_text_payload_confirmed():
    r = api.decode(FRAME_POLARIS_0800, profile_name=PROMERICA_PROFILE).legacy
    de64 = _fields(r)[64]
    assert de64.length_type == "fixed"
    assert de64.length_digits == 8
    assert de64.raw_hex == "0022636F6D2E646F"

    tp = r.trailing_payload
    assert tp is not None
    assert tp.status == "confirmed"
    assert tp.kind == "text"
    assert tp.declared_length == 34
    assert tp.available_length == 34
    assert tp.preview == "com.downloadmanager-6.22.10-261203"

    assert not any("sin analizar" in w for w in r.warnings)
    assert any("payload propietario encapsulado tras DE64" in w
               for w in r.warnings)


def test_polaris_0800_validation_explains_trailing_data():
    r = api.decode(FRAME_POLARIS_0800, profile_name=PROMERICA_PROFILE).legacy
    vr = validate_result(r)
    codes = [f.code for f in vr.findings]
    assert "TRAILING_DATA_EXPLAINED" in codes
    assert "TRAILING_DATA" not in [
        f.code for f in vr.findings if f.severity == SEVERITY_WARNING
    ]
    info = next(f for f in vr.findings if f.code == "TRAILING_DATA_EXPLAINED")
    assert "34" in info.value
    assert "com.downloadmanager" in info.value


# ---------------------------------------------------------------------------
# 0810 RX (respuesta, sin campo de longitud)
# ---------------------------------------------------------------------------

def test_polaris_0810_has_no_length_field():
    r = api.decode(FRAME_POLARIS_0810, profile_name=PROMERICA_PROFILE).legacy
    assert r.mti.hex == "0810"
    assert r.mti_offset_bytes == 5
    assert r.tpdu.hex == "6000010001"
    assert r.length_hex == ""
    assert r.length_value == 0
    assert r.declared_hex == 0
    assert not r.errors


def test_polaris_0810_fields_consume_whole_frame():
    r = api.decode(FRAME_POLARIS_0810, profile_name=PROMERICA_PROFILE).legacy
    assert r.active_fields == [3, 11, 39, 41, 60, 61, 63]

    fields = _fields(r)
    assert fields[3].value == "930020"
    assert fields[11].value == "000003"
    assert fields[39].value == "00"
    assert fields[41].value == "00014625"
    assert fields[60].value == (
        "ACTUALIZACION DECLINADA - APLICACION NO DESPLEGADA EN EL GRUPO"
    )
    assert fields[60].length_digits == 62
    assert fields[61].value == (
        "|186.154.93.81|8013|NA|192.168.0.10|5020|DEFAULT_GROUP|"
        "NA|NA|NA|NA|NA|NA|NA|NA|NA|NA"
    )
    assert fields[61].length_digits == 84
    assert fields[63].length_digits == 133
    assert fields[63].value.endswith("|N|NA|60,1|0|")

    # La trama completa queda consumida: no hay bytes sin analizar.
    assert r.consumed_hex == len(FRAME_POLARIS_0810)
    assert not any("sin analizar" in w for w in r.warnings)


def test_polaris_0810_de63_binary_prefix_explained():
    r = api.decode(FRAME_POLARIS_0810, profile_name=PROMERICA_PROFILE).legacy
    de63 = _fields(r)[63]
    assert "binario big-endian" in de63.note
    assert "0x0085" in de63.note
    assert "133" in de63.note
    assert any("binario big-endian" in w for w in r.warnings)
