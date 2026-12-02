# Baan TXT Reader

A standalone Python library (no dependencies) for parsing Baan-generated industrial door configuration files (`tmpxxxxx.txt`). Used by [Configurator Debugger](https://github.com/Nejmak/ConfiguratorCalculations-web).

## Features

- **Orders and quotations**: Parses both order exports (`ID    Kont | …`, `Prod.obj.`) and quotation exports (`ID | …`, `Prod.nabídka`), including quotation lines wrapped in double quotes.
- **Global header**: Captures order metadata (customer, order number, dates, …). First occurrence wins.
- **Per-position headers**: Header fields as printed for each `Pozice`, including the per-position `Datum výroby` / `Datum dodání`.
- **Hierarchical grouping**: Organizes data by `Pozice` (position) and by configurator within a position (e.g. Doorleaf, Rails, Hardware).
- **ID-based mapping**: Maps characteristic IDs to their values. Handles both the standard 8-digit BaaN codes (e.g. `06280001`) and the short alphanumeric codes used by some door variants such as GT-R (e.g. `SLPP`, `ApUp`).
- **Option texts and file order**: Keeps the 5th column (option description), every value of codes that appear more than once, and all characteristic lines in file order.
- **BOM extraction**: Captures the bill-of-materials rows that follow a configurator's characteristics (material code, quantity, unit, weight, variant), plus the configurator's total weight.
- **Flexible input**: Accepts a path, raw `bytes`, or an open stream (e.g. an uploaded file).
- **Encoding**: Decodes the `windows-1250` encoding used by Baan.

## Installation

```bash
# Using uv (recommended)
uv add "git+https://github.com/ToorsCZ/baan-txt-reader.git"

# Using pip
pip install "git+https://github.com/ToorsCZ/baan-txt-reader.git"
```

## Usage

```python
from baan_txt_reader import BaanReader

reader = BaanReader()

# From a path …
data = reader.read(
    "\\\\TOCZ-FS2\\510-TOCZ\\300 Departments\\300 Technical Services\\Dokumentace B\\NACTENO\\TMP022812498.TXT"
)
# … or from bytes / a binary stream (e.g. a Flask upload)
# data = reader.read(request.files["file"].stream)

# 1. Global order info
print(f"Customer: {data['header'].get('Odběratel')}")

# 2. Per-position header (e.g. production date of position 10)
print(data["position_headers"]["10"].get("Datum výroby"))

# 3. A configurator inside a position
doorleaf = data["positions"].get("10", {}).get("Doorleaf (Indy)")
if doorleaf:
    print(f"Doorleaf ID: {doorleaf['id']}, Výr.obj.: {doorleaf['vyr_obj']}")
    print(f"Width: {doorleaf['characteristics'].get('06000020')} mm")

    # Option texts (5th column) and all characteristic lines in file order
    print(doorleaf["texts"].get("06000030"))
    for index, code, description, value, text in doorleaf["lines"]:
        print(index, code, description, value, text)

    # 4. BOM (bill of materials)
    for item in doorleaf["bom"]:
        print(f"  {item['code']}: {item['qty']} {item['unit']} ({item['weight']} kg)")
    print(f"Total weight: {doorleaf['bom_total_weight']} kg")
```

## Data Structure Example

Given a raw file section like:

```
Datum výroby |15.06.2026
Odběratel |001306|
Zakázka |603201|
Pozice |10
ID    Kont              |      010-528502|   |Doorleaf (Indy)
Výr.obj. |217751
 10|06000020|Šířka (mm)                    |    3000|*************************
 20|06000030|Výška (mm)                    |    2500|S-500 Tescedo
 30|06000390|Opakovaný kód                 |       1|
 40|06000390|Opakovaný kód                 |       2|
 T09-010-29-0022|      31,8500|m1 |Hmotnost  |    587,537     528502
Celkem  Hmotnost  |    993,857
```

`reader.read(...)` returns:

```json
{
  "header": {
    "Datum výroby": "15.06.2026",
    "Odběratel": "001306",
    "Zakázka": "603201"
  },
  "position_headers": {
    "10": {"Datum výroby": "15.06.2026", "…": "…"}
  },
  "positions": {
    "10": {
      "Doorleaf (Indy)": {
        "id": "010-528502",
        "vyr_obj": "217751",
        "header_lines": ["Odběratel |001306|", "Zakázka |603201|", "Pozice |10", "…"],
        "characteristics": {
          "06000020": "3000",
          "06000030": "2500",
          "06000390": "2"
        },
        "lines": [
          [10, "06000020", "Šířka (mm)", "3000", ""],
          [20, "06000030", "Výška (mm)", "2500", "S-500 Tescedo"],
          [30, "06000390", "Opakovaný kód", "1", ""],
          [40, "06000390", "Opakovaný kód", "2", ""]
        ],
        "texts": {"06000030": "S-500 Tescedo"},
        "all_values": {"06000390": ["1", "2"]},
        "bom": [
          {
            "code": "T09-010-29-0022",
            "qty": "31,8500",
            "unit": "m1",
            "weight": "587,537",
            "variant": "528502"
          }
        ],
        "bom_total_weight": "993,857"
      }
    }
  }
}
```

| Key | Meaning |
| --- | --- |
| `header` | Order-level fields, first occurrence wins. |
| `position_headers[pos]` | Header fields as printed for that position (first occurrence within the position), plus its `Datum výroby` / `Datum dodání`. |
| `id`, `vyr_obj` | Configurator identifier and its `Výr.obj.` (`None` for quotations). |
| `header_lines` | Raw header lines of the block, from `Odběratel` up to the first characteristic. |
| `characteristics` | `code → value`; for a repeated code the last value wins. |
| `lines` | `(index, code, description, value, text)` tuples in file order. |
| `texts` | `code → option text` (5th column), only non-empty ones. |
| `all_values` | `code → [values…]`, only for codes that appear more than once. |
| `bom`, `bom_total_weight` | BOM rows and the `Celkem Hmotnost` total (`None` if absent). |

Values are kept as strings as printed by Baan (decimal comma, `*` padding removed).

## Development

```bash
uv run python tests/test_reader.py   # self-check on a synthetic export
```
