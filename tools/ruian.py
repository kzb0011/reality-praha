"""RÚIAN (otevřená data ČÚZK): bytové domy v zadané části Prahy → docs/ruian/<cast>.csv
Jen adresy a počty bytů (žádné osobní údaje). Spouští se pushnutím změny tohoto souboru (workflow ruian.yml)."""
import io, re, sys, zipfile, collections
from datetime import date, timedelta
from pathlib import Path
import requests
from lxml import etree

CAST = "Stodůlky"          # část obce (Praha) – změnou a pushnutím se vygeneruje jiná
OBEC = "554782"            # Praha
MODE = "sample"            # "sample" = jen průzkum struktury, "csv" = výstup

OUT = Path("docs/ruian"); OUT.mkdir(parents=True, exist_ok=True)

def download():
    d = date.today().replace(day=1) - timedelta(days=1)
    for _ in range(4):
        url = f"https://vdp.cuzk.cz/vymenny_format/soucasna/{d:%Y%m%d}_OB_{OBEC}_UKSH.xml.zip"
        try:
            r = requests.get(url, timeout=300)
        except Exception as e:
            print(url, "CHYBA", repr(e)); d = d.replace(day=1) - timedelta(days=1); continue
        print(url, r.status_code, len(r.content))
        if r.ok and r.content[:2] == b"PK":
            return url, r.content
        d = d.replace(day=1) - timedelta(days=1)
    sys.exit("nenalezeno")

import traceback, atexit
LOG = []
_print = print
def print(*a):  # noqa: A001 – log i do souboru, ať je vidět bez přístupu k Actions
    LOG.append(" ".join(map(str, a))); _print(*a)
atexit.register(lambda: (OUT / "log.txt").write_text("\n".join(LOG), "utf-8"))
try:
    url, data = download()
except BaseException as e:
    print("CHYBA stahování:", repr(e), traceback.format_exc()); raise
z = zipfile.ZipFile(io.BytesIO(data)); name = z.namelist()[0]
raw = z.read(name)
if MODE == "sample":
    cnt = collections.Counter()
    for ev, el in etree.iterparse(io.BytesIO(raw), events=("start",)):
        cnt[etree.QName(el).localname] += 1
    txt = [url, name, f"{len(raw)} B", ""] + [f"{n:8} {t}" for t, n in cnt.most_common(150)]
    txt += ["", "---- začátek souboru ----", raw[:6000].decode("utf-8", "replace")]
    i = raw.find(b"StavebniObjekt>", 20000); i = raw.find(b"<vf:StavebniObjekt ", 0)
    txt += ["", "---- první StavebniObjekt ----", raw[i:i+4000].decode("utf-8", "replace")]
    i = raw.find(b"<vf:AdresniMisto ")
    txt += ["", "---- první AdresniMisto ----", raw[i:i+2500].decode("utf-8", "replace")]
    i = raw.find(b"<vf:CastObce ")
    txt += ["", "---- první CastObce ----", raw[i:i+1500].decode("utf-8", "replace")]
    i = raw.find(b"<vf:Ulice ")
    txt += ["", "---- první Ulice ----", raw[i:i+1200].decode("utf-8", "replace")]
    (OUT / "sample.txt").write_text("\n".join(txt), "utf-8")
