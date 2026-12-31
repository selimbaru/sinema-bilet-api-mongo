import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from bson import ObjectId
from dotenv import load_dotenv
from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

env_yolu = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(env_yolu)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "sinema_db")

_client: Optional[MongoClient] = None
_db = None


def veritabani_al():
    global _client, _db
    if _db is not None:
        return _db
    try:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        _db = _client[MONGO_DB_NAME]
        return _db
    except PyMongoError as hata:
        print(f"Veritabanı bağlantı hatası: {hata}")
        return None


def veritabani_ayarla(db):
    global _db
    _db = db


def indeksleri_olustur() -> bool:

    db = veritabani_al()
    if db is None:
        return False
    try:
        db.kullanicilar.create_index("email", unique=True, name="unique_kullanici_email")
        db.biletler.create_index(
            [("seans_id", ASCENDING), ("koltuk_no", ASCENDING)],
            unique=True,
            name="unique_koltuk_seans",
        )
        db.seanslar.create_index("film_id", name="idx_seans_film_id")
        db.biletler.create_index("kullanici_id", name="idx_bilet_kullanici_id")
        return True
    except PyMongoError as hata:
        print(f"İndeks oluşturma hatası: {hata}")
        return False


def _object_id_cevir(deger: str) -> Optional[ObjectId]:
    if isinstance(deger, ObjectId):
        return deger
    if isinstance(deger, str) and ObjectId.is_valid(deger):
        return ObjectId(deger)
    return None


def _belge_cevir(belge: Optional[dict]) -> Optional[dict]:
    if not belge:
        return None
    sonuc = {}
    for anahtar, deger in belge.items():
        yeni_anahtar = "id" if anahtar == "_id" else anahtar
        if isinstance(deger, ObjectId):
            sonuc[yeni_anahtar] = str(deger)
        elif isinstance(deger, datetime):
            sonuc[yeni_anahtar] = deger.isoformat()
        else:
            sonuc[yeni_anahtar] = deger
    return sonuc


def film_ekle(film: dict) -> Optional[str]:
    db = veritabani_al()
    if db is None:
        return None
    belge = {
        "baslik": film.get("Başlık"),
        "afis_url": film.get("Afiş"),
        "imdb_puani": film.get("Puan"),
        "tur": film.get("Tür"),
        "yil": film.get("Yıl"),
        "yas": film.get("Yaş"),
        "sure": film.get("Süre"),
        "yonetmen": film.get("Yönetmen"),
        "oyuncular": film.get("Oyuncular"),
        "ozet": film.get("Konu"),
    }
    try:
        sonuc = db.filmler.insert_one(belge)
        return str(sonuc.inserted_id)
    except PyMongoError as hata:
        print(f"Film ekleme hatası: {hata}")
        return None


def vizyondaki_filmleri_getir() -> list[dict]:
    db = veritabani_al()
    if db is None:
        return []
    try:
        seans_film_idleri = db.seanslar.distinct("film_id")
        if not seans_film_idleri:
            return []
        filmler = db.filmler.find({"_id": {"$in": seans_film_idleri}})
        return [_belge_cevir(film) for film in filmler]
    except PyMongoError as hata:
        print(f"Vizyondaki filmleri getirme hatası: {hata}")
        return []


def vizyonda_olmayan_filmleri_getir() -> list[dict]:
    db = veritabani_al()
    if db is None:
        return []
    try:
        seans_film_idleri = db.seanslar.distinct("film_id")
        filmler = db.filmler.find({"_id": {"$nin": seans_film_idleri}})
        return [_belge_cevir(film) for film in filmler]
    except PyMongoError as hata:
        print(f"Filmleri getirme hatası: {hata}")
        return []


def film_bul(baslik: str) -> Optional[dict]:
    db = veritabani_al()
    if db is None:
        return None
    try:
        return _belge_cevir(db.filmler.find_one({"baslik": baslik}))
    except PyMongoError as hata:
        print(f"Film arama hatası: {hata}")
        return None


def seans_ekle(film_id: str, salon_adi: str, tarih: str, seans_saati: str) -> dict:
    db = veritabani_al()
    if db is None:
        return {"basarili": False, "hata": "Veritabanı bağlantısı kurulamadı"}

    film_oid = _object_id_cevir(film_id)
    if film_oid is None:
        return {"basarili": False, "hata": "Geçersiz film_id formatı"}

    try:
        if db.filmler.find_one({"_id": film_oid}, {"_id": 1}) is None:
            return {"basarili": False, "hata": "Belirtilen film bulunamadı"}

        sonuc = db.seanslar.insert_one(
            {
                "film_id": film_oid,
                "salon_adi": salon_adi,
                "tarih": tarih,
                "seans_saati": seans_saati,
            }
        )
        return {"basarili": True, "id": str(sonuc.inserted_id)}
    except PyMongoError as hata:
        print(f"Seans ekleme hatası: {hata}")
        return {"basarili": False, "hata": "Seans eklenirken bir veritabanı hatası oluştu"}


def filmin_seanslarini_getir(film_id: str) -> list[dict]:
    db = veritabani_al()
    if db is None:
        return []

    film_oid = _object_id_cevir(film_id)
    if film_oid is None:
        return []

    try:
        seanslar = db.seanslar.find({"film_id": film_oid})
        return [_belge_cevir(seans) for seans in seanslar]
    except PyMongoError as hata:
        print(f"Seansları getirme hatası: {hata}")
        return []


def dolu_koltuklari_getir(seans_id: str) -> list[str]:
    db = veritabani_al()
    if db is None:
        return []

    seans_oid = _object_id_cevir(seans_id)
    if seans_oid is None:
        return []

    try:
        biletler = db.biletler.find({"seans_id": seans_oid}, {"_id": 0, "koltuk_no": 1})
        return [bilet["koltuk_no"] for bilet in biletler]
    except PyMongoError as hata:
        print(f"Dolu koltukları getirme hatası: {hata}")
        return []


def bilet_al(kullanici_id: str, seans_id: str, koltuk_no: str) -> dict:
    db = veritabani_al()
    if db is None:
        return {"basarili": False, "hata": "Veritabanı bağlantısı kurulamadı"}

    kullanici_oid = _object_id_cevir(kullanici_id)
    seans_oid = _object_id_cevir(seans_id)
    if kullanici_oid is None or seans_oid is None:
        return {"basarili": False, "hata": "Geçersiz kullanici_id veya seans_id formatı"}

    try:
        if db.kullanicilar.find_one({"_id": kullanici_oid}, {"_id": 1}) is None:
            return {"basarili": False, "hata": "Kullanıcı bulunamadı"}
        if db.seanslar.find_one({"_id": seans_oid}, {"_id": 1}) is None:
            return {"basarili": False, "hata": "Seans bulunamadı"}

        sonuc = db.biletler.insert_one(
            {
                "seans_id": seans_oid,
                "kullanici_id": kullanici_oid,
                "koltuk_no": koltuk_no,
                "alinis_tarihi": datetime.now(timezone.utc),
            }
        )
        return {"basarili": True, "bilet_id": str(sonuc.inserted_id)}
    except DuplicateKeyError:
        return {"basarili": False, "hata": "Bu koltuk zaten dolu"}
    except PyMongoError as hata:
        print(f"Bilet alma hatası: {hata}")
        return {"basarili": False, "hata": "Bilet alınırken bir veritabanı hatası oluştu"}


def kullanici_ekle(ad_soyad: str, email: str, sifre: str) -> dict:
    db = veritabani_al()
    if db is None:
        return {"basarili": False, "hata": "Veritabanı bağlantısı kurulamadı"}
    try:
        sonuc = db.kullanicilar.insert_one(
            {
                "ad_soyad": ad_soyad,
                "email": email,
                "sifre": sifre,
            }
        )
        return {"basarili": True, "id": str(sonuc.inserted_id)}
    except DuplicateKeyError:
        return {"basarili": False, "hata": "Bu e-posta adresi zaten kayıtlı"}
    except PyMongoError as hata:
        print(f"Kullanıcı ekleme hatası: {hata}")
        return {"basarili": False, "hata": "Kayıt sırasında bir veritabanı hatası oluştu"}


def kullanici_biletlerini_getir(kullanici_id: str) -> list[dict]:
    db = veritabani_al()
    if db is None:
        return []

    kullanici_oid = _object_id_cevir(kullanici_id)
    if kullanici_oid is None:
        return []

    pipeline = [
        {"$match": {"kullanici_id": kullanici_oid}},
        {
            "$lookup": {
                "from": "seanslar",
                "localField": "seans_id",
                "foreignField": "_id",
                "as": "seans",
            }
        },
        {"$unwind": "$seans"},
        {
            "$lookup": {
                "from": "filmler",
                "localField": "seans.film_id",
                "foreignField": "_id",
                "as": "film",
            }
        },
        {"$unwind": "$film"},
        {
            "$project": {
                "_id": 0,
                "bilet_id": "$_id",
                "baslik": "$film.baslik",
                "salon_adi": "$seans.salon_adi",
                "tarih": "$seans.tarih",
                "seans_saati": "$seans.seans_saati",
                "koltuk_no": "$koltuk_no",
                "alinis_tarihi": "$alinis_tarihi",
            }
        },
    ]

    try:
        sonuclar = list(db.biletler.aggregate(pipeline))
        return [_belge_cevir(bilet) for bilet in sonuclar]
    except PyMongoError as hata:
        print(f"Kullanıcı biletlerini getirme hatası: {hata}")
        return []


def bilet_iptal_et(kullanici_id: str, bilet_id: str) -> bool:
    db = veritabani_al()
    if db is None:
        return False

    kullanici_oid = _object_id_cevir(kullanici_id)
    bilet_oid = _object_id_cevir(bilet_id)
    if kullanici_oid is None or bilet_oid is None:
        return False

    try:
        sonuc = db.biletler.delete_one({"_id": bilet_oid, "kullanici_id": kullanici_oid})
        return sonuc.deleted_count > 0
    except PyMongoError as hata:
        print(f"Bilet iptal hatası: {hata}")
        return False


def kullanici_giris_yap(email: str, sifre: str) -> Optional[dict]:
    db = veritabani_al()
    if db is None:
        return None
    try:
        kullanici = db.kullanicilar.find_one(
            {"email": email, "sifre": sifre},
            {"ad_soyad": 1, "email": 1},
        )
        return _belge_cevir(kullanici)
    except PyMongoError as hata:
        print(f"Giriş hatası: {hata}")
        return None
