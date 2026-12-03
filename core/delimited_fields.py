# -*- coding: utf-8 -*-
"""Descomposición visual de campos compuestos (DE60, DE61 y DE63).

Muchas redes empaquetan varios datos dentro de un mismo Data Element usando
delimitadores: ``|`` para campos operativos (DE61), comas/corchetes para
listas (DE60) o JSON (DE63). Esta capa NO modifica el valor decodificado ni
el parser: solo ofrece una vista estructurada para presentarlo separado,
con el número de elementos que llegaron.

Reglas deterministas (sin heurísticas ambiguas):
- DE63 (o cualquier campo) con JSON/lista válido: cada elemento de la lista
  es un campo; los objetos se muestran como JSON compacto.
- Valor con ``|``: se separa por tubería (se conservan los vacíos como «—»).
- Valor entre corchetes o con comas: se separa por comas de nivel superior.
- DE60 sin comas pero con guiones bajos: se separa por ``_`` (subcampos).
- Cualquier otro contenido: no se descompone.
"""

from dataclasses import dataclass, field
import json
import re
from typing import Any, List, Optional

#: Campos que se muestran desglosados en la interfaz.
COMPOSITE_FIELDS = (60, 61, 63)

_IPV4_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
_MAC_RE = re.compile(r"^[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TIME_RE = re.compile(r"^\d{2}:\d{2}:\d{2}$")
_NUMBER_RE = re.compile(r"^-?\d+(?:[.,]\d+)?$")


@dataclass
class FieldElement:
    """Un elemento (campo interno) de un campo compuesto."""

    index: int
    value: str
    note: str = ""
    detail: str = ""


@dataclass
class FieldBreakdown:
    """Resultado del desglose de un campo compuesto."""

    number: int
    kind: str = ""                 # json | pipe | list | segments | ""
    delimiter: str = ""            # | , _ JSON
    elements: List[FieldElement] = field(default_factory=list)
    note: str = ""

    @property
    def count(self) -> int:
        return len(self.elements)

    @property
    def is_structured(self) -> bool:
        """True si merece mostrarse como tabla de campos separados."""
        if not self.elements:
            return False
        return self.kind == "json" or self.count >= 2


def split_field(field_or_value, number=None) -> FieldBreakdown:
    """Devuelve el desglose de un campo (objeto Field o valor suelto).

    ``number`` solo es necesario cuando se pasa un valor suelto.
    """
    if hasattr(field_or_value, "value"):
        value = field_or_value.value or ""
        number = getattr(field_or_value, "number", number)
    else:
        value = field_or_value or ""
    try:
        number = int(number or 0)
    except (TypeError, ValueError):
        number = 0
    value = str(value)
    if number not in COMPOSITE_FIELDS or not value.strip():
        return FieldBreakdown(number=number)

    # 1. JSON / lista estructural (DE63).
    parsed = _try_json(value)
    if isinstance(parsed, list):
        elements, note = _json_elements(parsed, number)
        if elements:
            return FieldBreakdown(number, "json", "JSON", elements, note)
    if isinstance(parsed, dict):
        elements = [
            FieldElement(i, f"{key}: {_json_text(val)}", "clave")
            for i, (key, val) in enumerate(parsed.items(), start=1)
        ]
        return FieldBreakdown(number, "json", "JSON", elements,
                              f"{len(elements)} claves")

    # 2. Tubería (DE61/DE62 operativos).
    if "|" in value:
        parts = value.split("|")
        if len(parts) >= 2:
            return FieldBreakdown(
                number, "pipe", "|", _elements(parts, number),
                _count_note(parts),
            )

    # 3. Lista entre corchetes o separada por comas (DE60).
    candidate = value.strip()
    if candidate.startswith("[") and candidate.endswith("]"):
        candidate = candidate[1:-1]
        parts = _split_top_level(candidate, ",")
        if len(parts) >= 2:
            return FieldBreakdown(
                number, "list", ",", _elements(parts, number),
                _count_note(parts),
            )
    elif "," in value:
        parts = _split_top_level(value, ",")
        if len(parts) >= 2:
            return FieldBreakdown(
                number, "list", ",", _elements(parts, number),
                _count_note(parts),
            )

    # 4. Subcampos con guion bajo (solo DE60, p. ej. 9220_9222..._fecha_hora).
    if number == 60 and value.count("_") >= 2:
        parts = [p for p in value.split("_")]
        if len(parts) >= 3:
            return FieldBreakdown(
                number, "segments", "_", _elements(parts, number),
                _count_note(parts),
            )

    return FieldBreakdown(number=number)


# --------------------------------------------------------------- internals
def _try_json(value: str) -> Optional[Any]:
    stripped = value.strip()
    if not stripped or stripped[0] not in "[{":
        return None
    try:
        return json.loads(stripped)
    except (ValueError, TypeError):
        return None


def _json_text(item: Any) -> str:
    if isinstance(item, str):
        return item
    return json.dumps(item, ensure_ascii=False, separators=(",", ":"))


def _json_elements(parsed: List[Any], number: int):
    """Convierte una lista JSON en elementos, aplanando un registro anidado."""
    note = ""
    items = parsed
    # DE63 suele llegar como [[valor1, valor2, ...]] (un registro).
    if len(parsed) == 1 and isinstance(parsed[0], list):
        inner = parsed[0]
        if len(inner) >= 2:
            items = inner
            note = f"1 registro anidado · {len(inner)} valores"
    elements = [
        FieldElement(i, _json_text(item),
                     _note_for(_json_text(item)), _detail_for(_json_text(item), number))
        for i, item in enumerate(items, start=1)
    ]
    if not elements:
        return [], note
    return elements, note or _count_note([e.value for e in elements])


def _elements(parts: List[str], number: int) -> List[FieldElement]:
    elements = []
    for i, raw in enumerate(parts, start=1):
        text = raw.strip()
        elements.append(
            FieldElement(i, text, _note_for(text), _detail_for(text, number))
        )
    return elements


def _count_note(parts: List[str]) -> str:
    empty = sum(1 for p in parts if not p.strip())
    if empty:
        return f"{empty} campo(s) vacío(s)"
    return ""


def _note_for(text: str) -> str:
    if not text:
        return "vacío"
    upper = text.upper()
    if upper in ("NA", "NULL", "N/A", "NONE"):
        return "sin dato"
    if _IPV4_RE.match(text):
        return "IP"
    if _MAC_RE.match(text):
        return "MAC"
    if text.startswith(("http://", "https://")):
        return "URL"
    if _DATE_RE.match(text):
        return "fecha"
    if _TIME_RE.match(text):
        return "hora"
    if re.fullmatch(r"\d+(?:,\d+)+", text):
        return f"{text.count(',') + 1} valores"
    if _NUMBER_RE.match(text):
        return "numérico"
    return ""


def _detail_for(text: str, number: int) -> str:
    """Detalle de subcampos para valores con guiones bajos (solo DE60)."""
    if number != 60 or text.count("_") < 2:
        return ""
    parts = [p for p in text.split("_")]
    if len(parts) < 3:
        return ""
    return "Subcampos ({}) · {}".format(
        len(parts), "  ·  ".join(f"{i}: {p}" for i, p in enumerate(parts, start=1))
    )


def _split_top_level(text: str, delimiter: str) -> List[str]:
    """Separa por ``delimiter`` ignorando comas dentro de corchetes o comillas."""
    parts: List[str] = []
    buf: List[str] = []
    depth = 0
    quote = ""
    escaped = False
    for ch in text:
        if quote:
            buf.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = ""
            continue
        if ch in "\"'":
            quote = ch
            buf.append(ch)
        elif ch in "[{(":
            depth += 1
            buf.append(ch)
        elif ch in "]})":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch == delimiter and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return parts
