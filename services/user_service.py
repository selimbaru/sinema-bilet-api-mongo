import os

from db import database


def kayit_ol(ad_soyad: str, email: str, sifre: str):
    sonuc = database.kullanici_ekle(ad_soyad, email, sifre)

    if sonuc.get("basarili"):
        return {
            "mesaj": "Başarıyla kayıt olundu",
            "kullanici_id": sonuc["id"],
        }
    return {
        "durum": "Hata",
        "mesaj": sonuc.get("hata", "Kayıt sırasında bir hata oluştu"),
    }


def giris_yap(email: str, sifre: str):
    giris = database.kullanici_giris_yap(email, sifre)

    if giris:
        return {
            "mesaj": f"Hoşgeldiniz {giris['ad_soyad']}",
            "kullanici_id": giris["id"],
            "durum": giris["ad_soyad"],
            "admin": email.lower() == os.getenv("ADMIN_EMAIL", "").strip().lower(),
        }
    return {
        "durum": "Hata",
        "mesaj": "E-posta veya şifre hatalı!",
    }
