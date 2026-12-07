"""RÚIAN (otevřená data ČÚZK, ArcGIS služba): bytové domy v části Prahy → docs/ruian/<cast>.csv
Jen budovy a adresy + počet bytů (žádné osobní údaje). Spouští se v rámci scrape.yml, jen když existuje tools/ruian_todo."""
import csv, json, unicodedata
from pathlib import Path
import requests
CAST = "Stodůlky"
ROOT = "https://ags.cuzk.cz/arcgis/rest/services/RUIAN/Prohlizeci_sluzba_nad_daty_RUIAN/MapServer"
OUT = Path("docs/ruian"); OUT.mkdir(parents=True, exist_ok=True)
log = []

def q(layer, where, fields, extra=None):
    rows, off = [], 0
    while True:
        p = {"where": where, "outFields": fields, "returnGeometry": "false", "f": "json",
             "resultOffset": off, "resultRecordCount": 1000, **(extra or {})}
        j = requests.get(f"{ROOT}/{layer}/query", params=p, timeout=60).json()
        if "error" in j:
            raise RuntimeError(f"vrstva {layer}: {j['error']}")
        feats = [f["attributes"] for f in j.get("features", [])]
        rows += feats
        if not j.get("exceededTransferLimit") or not feats:
            return rows
        off += len(feats)

try:
    co = q(11, f"nazev='{CAST}'", "*")
    log.append(f"část obce: {co}")
    kod = co[0]["kod"]
    so = q(3, f"castobce={kod} AND pocetbytu>=1", "kod,cisladomovni,pocetbytu,pocetpodlazi,dokonceni,vybavenivytahemkod")
    log.append(f"budov s byty: {len(so)}")
    adr = {}
    kody = [s["kod"] for s in so]
    for i in range(0, len(kody), 200):
        for a in q(1, "stavebniobjekt IN (" + ",".join(map(str, kody[i:i+200])) + ")", "stavebniobjekt,adresa,psc"):
            adr.setdefault(a["stavebniobjekt"], []).append(a.get("adresa") or "")
    so.sort(key=lambda s: -(s.get("pocetbytu") or 0))
    slug = unicodedata.normalize("NFKD", CAST).encode("ascii", "ignore").decode().lower().replace(" ", "-")
    with open(OUT / f"{slug}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["adresa", "počet bytů", "podlaží", "dokončeno", "výtah", "č. p."])
        for s in so:
            d = s.get("dokonceni")
            rok = __import__("datetime").datetime.utcfromtimestamp(d / 1000).year if isinstance(d, (int, float)) else ""
            w.writerow([" | ".join(sorted(set(adr.get(s["kod"], [])))), s.get("pocetbytu"), s.get("pocetpodlazi") or "",
                        rok, "ano" if s.get("vybavenivytahemkod") == 1 else "", s.get("cisladomovni")])
    log.append(f"zapsáno {slug}.csv, bytů celkem {sum(s.get('pocetbytu') or 0 for s in so)}")
except Exception as e:
    log.append(f"CHYBA {e!r}")
(OUT / "log.txt").write_text("\n".join(map(str, log)), "utf-8")
print("\n".join(map(str, log)))
