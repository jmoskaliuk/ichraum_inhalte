"""Schreibt die Pakete als lesbaren Text nach lesen/, damit vor der Freigabe zu sehen ist, was sich ändert.

Aufruf: python3 werkzeuge/lesefassung.py [--pruefen]
  --pruefen  schreibt nichts, sondern bricht ab, wenn lesen/ nicht genau zu den Paketen passt
"""
import json
import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
ZEICHNUNG = re.compile(r"M [-\d. MCLQZ]+|#[0-9A-Fa-f]{6}")


def zeilen(x, name="", tiefe=0):
    """Jeder Wert kommt vor, auch technische. Nur Zeichnungen und Farben fehlen, sie sind als Text nicht lesbar."""
    ein = "  " * tiefe
    if isinstance(x, dict):
        if name:
            yield f"{ein}- {name}:"
        for k, v in x.items():
            yield from zeilen(v, k, tiefe + bool(name))
    elif isinstance(x, list):
        if all(isinstance(v, (str, int, float)) for v in x):
            sichtbar = [str(v) for v in x if not ZEICHNUNG.fullmatch(str(v))]
            if sichtbar:
                yield f"{ein}- {name}: " + " | ".join(sichtbar)
        else:
            for nr, v in enumerate(x, 1):
                yield from zeilen(v, f"{name} {nr}", tiefe)
    elif not ZEICHNUNG.fullmatch(str(x)):
        yield f"{ein}- {name}: {x}"


def lesen():
    m = json.loads((WURZEL / "v1/manifest.roh.json").read_text(encoding="utf-8"))
    uebersicht = [f"# Serie {m['serie']}", "", f"Erstellt: {m['erstellt']}", "", "| Inhalt | Fassung | Zugang | Stand |", "|---|---|---|---|"]
    seiten = {}
    for e in m["inhalte"]:
        stand = "zurückgezogen" if e.get("zurueckgezogen") else "sichtbar"
        uebersicht.append(f"| [{e['id']}]({e['id']}.md) | {e['version']} | {e['zugang']} | {stand} |")
        for x, datei in ((e, e["id"]), (e.get("teil"), f"{e['id']}-freier-teil")):
            if x:
                paket = json.loads((WURZEL / "v1/pakete" / x["datei"]).read_text(encoding="utf-8"))
                seiten[f"{datei}.md"] = "\n".join([f"# {datei}", "", *zeilen(paket["inhalt"])]) + "\n"
    # Das ganze Verzeichnis, denn auch daraus zeigt die App Text, zum Beispiel die Vorschau gesperrter Inhalte.
    uebersicht += ["", "## Verzeichnis", ""]
    for nr, e in enumerate(m["inhalte"], 1):
        uebersicht += [*zeilen(e, f"{nr}. {e['id']}")]
    seiten["README.md"] = "\n".join(uebersicht) + "\n"
    return seiten


if __name__ == "__main__":
    ordner, soll = WURZEL / "lesen", lesen()
    if "--pruefen" in sys.argv:
        ist = {p.name: p.read_text(encoding="utf-8") for p in ordner.glob("*")}
        falsch = sorted(n for n in soll.keys() | ist.keys() if soll.get(n) != ist.get(n))
        if falsch:
            sys.exit(f"Lesefassung passt nicht zu den Paketen: {', '.join(falsch)}")
        print("Lesefassung und Pakete passen zusammen.")
    else:
        ordner.mkdir(exist_ok=True)
        for p in ordner.glob("*"):
            p.unlink()
        for name, t in soll.items():
            (ordner / name).write_text(t, encoding="utf-8")
