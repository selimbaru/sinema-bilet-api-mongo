import api_service
from db import database


def vizyondaki_filmleri_getir():
    filmler = database.vizyondaki_filmleri_getir()
    return {"filmler": filmler}


def vizyonda_olmayan_filmleri_getir():
    return {"filmler": database.vizyonda_olmayan_filmleri_getir()}


def film_ekle(film_adi: str):
    film_bilgisi = api_service.film_bilgisi_getir(film_adi)

    if not film_bilgisi:
        return {"mesaj": "Böyle bir film bulunamadı"}

    mevcut = database.film_bul(film_bilgisi["Başlık"])
    if mevcut:
        return {"mesaj": "Bu film zaten kayıtlı", "film_id": mevcut["id"]}

    film_id = database.film_ekle(film_bilgisi)

    if film_id:
        return {
            "mesaj": "Film başarıyla eklendi",
            "film_id": film_id,
            "film": film_bilgisi,
        }
    return {"mesaj": "Film kaydedilirken bir hata oluştu"}
