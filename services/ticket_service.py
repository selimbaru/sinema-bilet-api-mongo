from db import database


def bilet_al(kullanici_id: str, seans_id: str, koltuk_no: str):
    sonuc = database.bilet_al(
        kullanici_id=kullanici_id,
        seans_id=seans_id,
        koltuk_no=koltuk_no,
    )
    if sonuc.get("basarili"):
        return {
            "durum": "başarılı",
            "mesaj": "Bilet başarıyla kesildi",
            "detay": {
                "bilet_id": sonuc["bilet_id"],
                "kullanici_id": kullanici_id,
                "seans_id": seans_id,
                "koltuk_no": koltuk_no,
            },
        }
    return {
        "durum": "Hata",
        "mesaj": sonuc.get("hata", "Bir hata oluştu"),
    }


def biletleri_gor(kullanici_id: str):
    biletler = database.kullanici_biletlerini_getir(kullanici_id)
    return {"biletler": biletler}


def bilet_sil(kullanici_id: str, bilet_id: str):
    silindi = database.bilet_iptal_et(kullanici_id, bilet_id)

    if silindi:
        return {
            "durum": "Başarılı",
            "mesaj": f"{bilet_id} numaralı bilet silindi",
        }
    return {
        "durum": "Hata",
        "mesaj": "Bilet bulunamadı veya silinemedi",
    }
