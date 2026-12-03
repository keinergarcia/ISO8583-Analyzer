# ISO8583 Analyzer

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-6.11-41CD52?logo=qt&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D6?logo=windows&logoColor=white)
![ISO 8583](https://img.shields.io/badge/ISO-8583-1f6feb)

Aplicación de escritorio para **Windows** que analiza, valida e interpreta mensajes **ISO 8583** utilizados en sistemas financieros y transacciones electrónicas. Está pensada para equipos de **QA**, **desarrollo**, **integración** y **soporte**.

Todo el análisis se realiza localmente: la aplicación no envía las tramas a ningún servicio externo.

---

## Descarga

| Plataforma | Descarga |
|---|---|
| Windows 10/11 (64-bit) | [ISO8583 Analyzer.exe](https://github.com/keinergarcia/ISO8583-Analyzer/releases/download/v1.0.0/ISO8583.Analyzer.exe) |

**Última versión:** [v1.0.0](https://github.com/keinergarcia/ISO8583-Analyzer/releases/tag/v1.0.0)

No requiere instalación. Descarga el ejecutable y ábrelo. La aplicación crea su historial en una carpeta `history/` junto al `.exe`.

> Es una aplicación de escritorio. **No es un APK de Android.**

---

## Características

### Análisis y decodificación
- Detección automática de **longitud, TPDU, MTI, bitmap primario/secundario** y codificación **BCD/ASCII**.
- Decodificación de los **128 Data Elements (DE)** con tipo, longitud, valor y bytes en bruto.
- Interpretación de **EMV (Campo 55)** mediante BER-TLV: criptograma, AIP, ATC, moneda, tipo de transacción, entre otros.
- Organización automática de la trama HEX al pegarla, sin botones adicionales.
- Contabilización clara de la longitud: campos consumidos, bytes posteriores y total.

### Campos compuestos
- **DE60, DE61 y DE63** se muestran separados por su delimitador (`|`, comas o JSON).
- Cada desglose indica el **número de campos** y se puede **plegar o desplegar** para ahorrar espacio.
- Notas automáticas por elemento: IP, MAC, fecha, hora, valores vacíos, etc.
- **DE64** reconstruye el payload encapsulado e indica su procedencia exacta dentro de la trama.
- El **Resumen de Transacción** solo aparece cuando hay monto, moneda, fecha u hora que mostrar.

### Validación
- HEX inválido o con caracteres no permitidos.
- Longitudes inconsistentes, bitmap inválido y campos incompletos.
- Verificación de payloads posteriores y datos encapsulados.
- Hallazgos clasificados como errores, advertencias e información.

### Productividad
- **Preparador de Tramas** para extraer el HEX real desde hexdumps, offsets y columnas ASCII.
- **Formato** estilo visor hexadecimal (HEX/ASCII/binario/BCD).
- **Conversores** HEX ⇄ ASCII, BCD ⇄ Decimal, HEX ⇄ Decimal, HEX ⇄ Binario y utilidades de espacios.
- **Historial** de los últimos análisis con recarga en un clic.
- **Exportación** del análisis completo a **TXT** y **JSON**.
- **Perfiles configurables** por entidad mediante JSON (incluye perfil Promerica).
- **Centro de Referencia** con fichas de campos, MTI, monedas y códigos de respuesta.

### Interfaz
- Tema oscuro, tipografía monoespaciada para datos y diseño adaptado a escritorio.
- Pestañas: **Análisis · Historial · Conversores · Formato · Preparador · Referencia**.
- Botones de ejemplo básico y ejemplo EMV para empezar sin datos propios.

---

## Uso rápido

1. Abre la aplicación.
2. Pega la trama ISO 8583 en hexadecimal (con o sin espacios). El HEX se organiza automáticamente.
3. Pulsa **Analizar**.
4. Revisa las secciones del resultado y despliega los campos compuestos que necesites.
5. Usa **Historial**, **Conversores**, **Formato** o **Preparador** según tu flujo de trabajo.

También puedes probar con los botones **Ejemplo básico** y **Ejemplo EMV**.

---

## Requisitos

**Ejecutable:** Windows 10/11 de 64 bits.

**Código fuente:**
- Python 3.13 o superior.
- Dependencias de `requirements.txt`:

```bash
pip install -r requirements.txt
```

---

## Instalación desde código

```bash
git clone https://github.com/keinergarcia/ISO8583-Analyzer.git
cd ISO8583-Analyzer

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python main.py
```

En Linux/macOS, la activación del entorno cambia a `source .venv/bin/activate`.

---

## Generar el ejecutable

El proyecto incluye una especificación de PyInstaller lista para usar:

```bash
python -m PyInstaller ISO8583_Analyzer.spec --noconfirm --clean
```

El resultado es un único archivo:

```text
dist/ISO8583 Analyzer.exe
```

La especificación incluye los iconos, perfiles, datos de referencia, `fields.json` y `currencies.json`. El historial y los plugins no se empaquetan: se generan o agregan en tiempo de ejecución.

---

## Pruebas

```bash
python -m pytest -q
```

El proyecto cuenta actualmente con **325 pruebas automatizadas** que cubren parser, validaciones, perfiles, EMV, conversores, exportación, interfaz y tramas reales.

---

## Estructura del proyecto

```text
ISO8583-Analyzer/
├── app.py                     # Punto de entrada (tema, icono y ventana)
├── main.py                    # Acceso directo para desarrollo
├── core/                      # Motor de análisis, sin dependencias de UI
│   ├── api.py                 # API pública
│   ├── parser.py              # Parser ISO 8583
│   ├── delimited_fields.py    # Desglose de DE60/DE61/DE63
│   ├── frame_prep.py          # Preparador de tramas
│   ├── emv.py                 # Decodificador EMV / BER-TLV
│   ├── validation/            # Reglas y motor de validación
│   ├── protocols/iso8583/     # Implementación del protocolo
│   ├── profiles/specs/        # Perfiles por entidad (JSON)
│   └── reference/data/        # Campos, MTI, monedas y códigos
├── ui/                        # Interfaz gráfica (PySide6)
│   ├── main_window.py
│   ├── widgets.py
│   ├── styles.py
│   └── panels/
├── tests/                     # Pruebas con pytest
├── assets/                    # Iconos
├── fields.json                # Diccionario de Data Elements
├── currencies.json            # Monedas ISO 4217
├── ISO8583_Analyzer.spec      # Configuración de PyInstaller
└── requirements.txt
```

Directorios generados en tiempo de ejecución: `history/` (historial local) y `dist/` (ejecutable).

---

## Personalización

- **Campos:** edita `fields.json` para ajustar nombres, descripciones y categorías de los Data Elements.
- **Monedas:** edita `currencies.json` para códigos ISO 4217 y minor units.
- **Perfiles:** agrega especificaciones en `core/profiles/specs/` siguiendo el formato de `promerica.json`.
- **Referencia:** amplía las tablas de `core/reference/data/` (MTI, códigos de respuesta, tags EMV, etc.).

Reinicia la aplicación después de modificar estos archivos.

---

## Privacidad

- El procesamiento es **100% local**.
- La aplicación no realiza llamadas de red ni envía tramas a terceros.
- El historial se guarda en `history/history.json`, junto al ejecutable o al proyecto.
- Puedes borrar ese archivo o usar **Limpiar historial** dentro de la aplicación.

---

## Hoja de ruta

- Comparador de dos tramas ISO 8583.
- Constructor visual de mensajes.
- Visualizador gráfico del bitmap.
- Exportación a Excel y PDF.
- Integración con capturas de red y archivos de log.
- Soporte para nuevas variantes y perfiles ISO 8583.

---

## Autor

Desarrollado por **Keiner García** ([@keinergarcia](https://github.com/keinergarcia)), también conocido como **el Chivalez**.

Repositorio: [github.com/keinergarcia/ISO8583-Analyzer](https://github.com/keinergarcia/ISO8583-Analyzer)
