"""RÚIAN (otevřená data ČÚZK) – průzkum ArcGIS služby: vrstvy a pole stavebních objektů. Výstup docs/ruian/log.txt.
Spouští se v rámci scrape.yml, jen když existuje tools/ruian_todo (krok s continue-on-error, max 4 min)."""
import json
from pathlib import Path
import requests
OUT = Path("docs/ruian"); OUT.mkdir(parents=True, exist_ok=True)
log = []
for root in ["https://ags.cuzk.cz/arcgis/rest/services/RUIAN/Prohlizeci_sluzba_nad_daty_RUIAN/MapServer",
             "https://ags.cuzk.cz/arcgis/rest/services/RUIAN/Vyhledavaci_sluzba_nad_daty_RUIAN/MapServer"]:
    try:
        j = requests.get(root, params={"f": "json"}, timeout=30).json()
        log.append(f"== {root}")
        for L in j.get("layers", []):
            log.append(f"  {L.get('id')}: {L.get('name')}")
            if "stavebn" in (L.get("name") or "").lower() or "adresn" in (L.get("name") or "").lower():
                lj = requests.get(f"{root}/{L['id']}", params={"f": "json"}, timeout=30).json()
                log.append("     pole: " + ", ".join(f"{f['name']}({f.get('alias','')})" for f in lj.get("fields") or []))
    except Exception as e:
        log.append(f"{root} CHYBA {e!r}")
(OUT / "log.txt").write_text("\n".join(log), "utf-8")
print("\n".join(log))
