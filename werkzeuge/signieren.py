"""Unterschreibt das Verzeichnis der Inhalte. Nur was so unterschrieben ist, nimmt die App an.

Aufruf: ICHRAUM_SCHLUESSEL=… python3 werkzeuge/signieren.py ORDNER NAME [LETZTES_MANIFEST]
  ORDNER            v1-Ordner aus inhalte_bauen.py mit manifest.roh.json und pakete/
  NAME              Name des Schlüssels, wie er in Marke.swift steht, zum Beispiel k1
                    oder --pruefen: prüft nur, braucht keinen Schlüssel und ändert nichts
  LETZTES_MANIFEST  das zuletzt veröffentlichte manifest.json; das neue muss eine höhere Serie haben

Der geheime Schlüssel (Ed25519, 32 Bytes als Base64) kommt nur aus der Umgebung und wird nie ausgegeben oder gespeichert.
Braucht das Paket „cryptography“. Absichtlich ohne Bezug zum Rest des Repos, damit es dort laufen kann, wo der Schlüssel liegt.
"""
import base64
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def pruefe(ordner, daten, vorher):
    m = json.loads(daten)
    pakete = {p.name for p in (ordner / "pakete").iterdir()}
    ids = [e["id"] for e in m["inhalte"]]
    assert len(ids) == len(set(ids)), "eine Kennung kommt doppelt vor"
    for e in m["inhalte"]:
        for x in filter(None, [e, e.get("teil")]):
            assert re.fullmatch(r"[a-z]{2,30}-\d{1,6}-[0-9a-f]{16}\.json", x["datei"]), f"unerwarteter Name {x['datei']}"
            assert hashlib.sha256((ordner / "pakete" / x["datei"]).read_bytes()).hexdigest() == x["sha256"], f"{x['datei']} passt nicht zum Verzeichnis"
            assert x["datei"].endswith(f"-{x['sha256'][:16]}.json"), f"{x['datei']} trägt eine andere Prüfsumme im Namen"
            pakete.discard(x["datei"])
            p = json.loads((ordner / "pakete" / x["datei"]).read_bytes())
            assert all(p[k] == e[k] for k in ("id", "version", "format")), f"{x['datei']} gehört nicht zu {e['id']}, Fassung {e['version']}"
            assert (x is not e) == p.get("teil", False), f"{x['datei']}: freier Teil und ganzer Inhalt sind vertauscht"
            for k, v in e.get("vorschau", {}).items():
                assert p["inhalt"][e["art"]][k] == v, f"{e['id']}: „{k}“ steht im Verzeichnis anders als im Paket"
    assert not pakete, f"nicht im Verzeichnis: {sorted(pakete)}"
    assert m["serie"] > (json.loads(base64.b64decode(json.loads(vorher.read_text())["daten"]))["serie"] if vorher else 0), "die Serie muss steigen"
    return m


if __name__ == "__main__":
    ordner, name = Path(sys.argv[1]), sys.argv[2]
    daten = (ordner / "manifest.roh.json").read_bytes()
    try:
        m = pruefe(ordner, daten, Path(sys.argv[3]) if len(sys.argv) > 3 else None)
    except AssertionError as e:
        sys.exit(f"Nicht unterschrieben: {e}")
    if name == "--pruefen":
        sys.exit(print(f"In Ordnung: Serie {m['serie']}, {len(m['inhalte'])} Inhalte"))
    schluessel = Ed25519PrivateKey.from_private_bytes(base64.b64decode(os.environ["ICHRAUM_SCHLUESSEL"], validate=True))
    b64 = lambda b: base64.b64encode(b).decode()
    (ordner / "manifest.json").write_text(json.dumps({"schluessel": name, "signatur": b64(schluessel.sign(daten)), "daten": b64(daten)}), encoding="utf-8")
    (ordner / "manifest.roh.json").unlink()
    print(f"Unterschrieben mit {name}: Serie {m['serie']}, " + ", ".join(f"{e['id']} {e['version']}" for e in m["inhalte"]))
