from pathlib import Path
from bson import json_util
from db import database

db = database.veritabani_al()
veri = {ad: list(db[ad].find()) for ad in ("filmler", "seanslar")}
Path(__file__).with_name("veri.json").write_text(json_util.dumps(veri), encoding="utf-8")
print({ad: len(liste) for ad, liste in veri.items()})

