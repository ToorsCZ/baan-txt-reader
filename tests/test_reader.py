"""Self-check on a synthetic Baan export. Run: uv run python tests/test_reader.py"""

from baan_txt_reader import BaanReader

ORDER = """\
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
 50|    SLPP|GT-R kód                      |       X|
 T09-010-29-0022|      31,8500|m1 |Hmotnost  |    587,537     528502
Celkem  Hmotnost  |    993,857
Datum výroby |22.06.2026
Odběratel |001306|
Pozice |20
ID    Kont              |      4*6950*04|   |Lanko (Indy)
 10|06280001|Délka                         |    6950|
"""

QUOTE = """\
Odběratel |001306|
Pozice |10
ID          |  Q-1  |  |  Nabídka
    3 |  00000004 | Popis        |   EN |
"  557 |  09003015 | Ridici jednotka  |  936-010 | NG 601; XF"
"""


def test_order():
    d = BaanReader().read(ORDER.encode("windows-1250"))
    assert d["header"] == {"Datum výroby": "15.06.2026", "Odběratel": "001306", "Zakázka": "603201"}
    assert d["position_headers"]["20"]["Datum výroby"] == "22.06.2026"
    leaf = d["positions"]["10"]["Doorleaf (Indy)"]
    assert leaf["id"] == "010-528502" and leaf["vyr_obj"] == "217751"
    assert leaf["characteristics"] == {"06000020": "3000", "06000030": "2500", "06000390": "2", "SLPP": "X"}
    assert leaf["texts"] == {"06000030": "S-500 Tescedo"}
    assert leaf["all_values"] == {"06000390": ["1", "2"]}
    assert leaf["lines"][0] == (10, "06000020", "Šířka (mm)", "3000", "")
    assert leaf["header_lines"][0].startswith("Odběratel")
    assert leaf["bom"] == [{"code": "T09-010-29-0022", "qty": "31,8500", "unit": "m1",
                            "weight": "587,537", "variant": "528502"}]
    assert leaf["bom_total_weight"] == "993,857"
    assert d["positions"]["20"]["Lanko (Indy)"]["characteristics"] == {"06280001": "6950"}


def test_quotation():
    d = BaanReader().read(QUOTE.encode("windows-1250"))
    q = d["positions"]["10"]["Nabídka"]
    assert q["id"] == "Q-1" and q["vyr_obj"] is None
    assert q["characteristics"] == {"00000004": "EN", "09003015": "936-010"}
    assert q["texts"] == {"09003015": "NG 601; XF"}


if __name__ == "__main__":
    test_order()
    test_quotation()
    print("ok")
