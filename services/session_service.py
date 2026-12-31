from db import database


def filmin_seanslarini_getir(film_id: str):
    seanslar = database.filmin_seanslarini_getir(film_id)
    return {"seanslar": seanslar}


def koltuklari_getir(seans_id: str):
    koltuklar = database.dolu_koltuklari_getir(seans_id)
    return {"dolu_koltuklar": koltuklar}


def seans_ekle(film_id: str, salon_adi: str, tarih: str, seans_saati: str):
    sonuc = database.seans_ekle(film_id, salon_adi, tarih, seans_saati)

    if sonuc.get("basarili"):
        return {
            "mesaj": "Seans başarıyla eklendi",
            "seans_id": sonuc["id"],
        }
    return {"mesaj": sonuc.get("hata", "Bir hata oluştu")}
