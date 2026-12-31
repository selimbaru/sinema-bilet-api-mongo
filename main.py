from contextlib import asynccontextmanager
from pathlib import Path

from bson import json_util
from fastapi import FastAPI

from db import database
from services import movie_service, session_service, ticket_service, user_service


def ornek_veri_yukle():
    dosya = Path(__file__).with_name("veri.json")
    db = database.veritabani_al()
    if not dosya.exists() or db.filmler.count_documents({}) > 0:
        return
    veri = json_util.loads(dosya.read_text(encoding="utf-8"))
    for ad, belgeler in veri.items():
        if belgeler:
            db[ad].insert_many(belgeler)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if database.indeksleri_olustur():
        ornek_veri_yukle()
    yield


app = FastAPI(title="sinema_calısması (MongoDB)", lifespan=lifespan)


@app.get("/")
def ana_sayfa():
    return {"mesaj": "API sorunsuz calısıyor"}


@app.get("/filmler/vizyon")
def vizyondaki_filmleri_getir():
    return movie_service.vizyondaki_filmleri_getir()


@app.get("/filmler/vizyonda-olmayan")
def vizyonda_olmayan_filmleri_getir():
    return movie_service.vizyonda_olmayan_filmleri_getir()


@app.post("/film/ekle")
def film_ekle(film_adi: str):
    return movie_service.film_ekle(film_adi)


@app.get("/filmler/{film_id}/seanslar")
def filmin_seanslarini_getir(film_id: str):
    return session_service.filmin_seanslarini_getir(film_id)


@app.get("/seanslar/{seans_id}/koltuklar")
def koltuklari_getir(seans_id: str):
    return session_service.koltuklari_getir(seans_id)


@app.post("/bilet/al")
def bilet_al(kullanici_id: str, seans_id: str, koltuk_no: str):
    return ticket_service.bilet_al(kullanici_id, seans_id, koltuk_no)


@app.get("/kullanicilar/{kullanici_id}/biletler")
def biletleri_gor(kullanici_id: str):
    return ticket_service.biletleri_gor(kullanici_id)


@app.delete("/kullanicilar/{kullanici_id}/biletler/{bilet_id}")
def bilet_sil(kullanici_id: str, bilet_id: str):
    return ticket_service.bilet_sil(kullanici_id, bilet_id)


@app.post("/giris_yap")
def giris_yap(email: str, sifre: str):
    return user_service.giris_yap(email, sifre)


@app.post("/seans/ekle")
def seans_ekle(film_id: str, salon_adi: str, tarih: str, seans_saati: str):
    return session_service.seans_ekle(film_id, salon_adi, tarih, seans_saati)


@app.post("/kayit_ol")
def kayit_ol(ad_soyad: str, email: str, sifre: str):
    return user_service.kayit_ol(ad_soyad, email, sifre)