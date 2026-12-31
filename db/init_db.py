

from db.database import indeksleri_olustur


if __name__ == "__main__":
    if indeksleri_olustur():
        print("MongoDB indeksleri başarıyla oluşturuldu.")
    else:
        print("MongoDB indeksleri oluşturulurken bir hata oluştu.")
