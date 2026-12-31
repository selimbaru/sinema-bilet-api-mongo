from pathlib import Path
import sys
import requests
from PyQt6 import uic
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QLineEdit,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
)

from admin_panel import AdminPanel

API_URL = "http://127.0.0.1:8000"

SEAT_FREE_STYLE = """
QPushButton {
    background-color: #e2e8f0;
    color: #0f172a;
    border: 1.5px solid #cbd5e1;
    border-radius: 8px;
    font-weight: bold;
    font-size: 14px;
    padding: 0px;
}
QPushButton:hover {
    background-color: #dbeafe;
    border: 2px solid #026cdf;
}
"""

SEAT_SELECTED_STYLE = """
QPushButton {
    background-color: #facc15;
    color: #0f172a;
    border: 2px solid #ca8a04;
    border-radius: 8px;
    font-weight: bold;
    font-size: 14px;
    padding: 0px;
}
"""

SEAT_FULL_STYLE = """
QPushButton {
    background-color: #dc2626;
    color: #ffffff;
    border: 1.5px solid #991b1b;
    border-radius: 8px;
    font-weight: bold;
    font-size: 14px;
    padding: 0px;
}
"""


class SinemaApp(QMainWindow):
    def __init__(self):
        super().__init__()
        ui_yolu = Path(__file__).resolve().parent / "sinema_ui.ui"
        uic.loadUi(str(ui_yolu), self)

        self.kullanici_id = None
        self.kullanici_adi = ""
        self.tum_filmler = []
        self.filmler = []
        self.seanslar = []
        self.secili_seans = None
        self.secili_koltuk = None
        self.koltuk_butonlari = {}
        self.mevcut_afis_pixmap = None

        self.lbl_secili_koltuk = self.lbl_koltuk_bilgi
        self.koltuk_layout = self.widget_koltuklar.layout()
        self.koltuk_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Sadece admine görünen buton
        self.btn_admin = QPushButton("Yönetim")
        self.btn_admin.setMinimumHeight(36)
        self.btn_admin.setStyleSheet(
            "background-color: #facc15; color: #0f172a; border: none;"
            "border-radius: 8px; padding: 0px 14px; font-weight: bold;"
        )
        yerlesim = self.btn_cikis.parentWidget().layout()
        yerlesim.insertWidget(yerlesim.indexOf(self.btn_cikis), self.btn_admin)
        self.btn_admin.hide()
        self.btn_admin.clicked.connect(self.admin_paneli_ac)

        # Başlangıçta giriş ekranını aç
        self.stackedWidget.setCurrentIndex(0)

        # Sinyal bağlantıları
        self.btn_giris.clicked.connect(self.giris_yap)
        self.btn_kayit.clicked.connect(self.kayit_ol)

        self.btn_yenile.clicked.connect(self.filmleri_yukle)
        self.btn_biletlerim.clicked.connect(self.biletlerime_git)
        self.btn_cikis.clicked.connect(self.cikis_yap)
        self.txt_arama.textChanged.connect(self.filmleri_filtrele)
        self.list_filmler.currentRowChanged.connect(self.film_secildi)
        self.btn_koltuk_sec.clicked.connect(self.koltuk_ekranina_git)

        self.btn_geri.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(1))
        self.btn_bilet_al.clicked.connect(self.bilet_al)

        self.btn_bilet_iptal.clicked.connect(self.bilet_iptal)
        self.btn_bilet_geri.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(1))

    def _afis_olcekle(self):
        if self.mevcut_afis_pixmap and not self.mevcut_afis_pixmap.isNull():
            self.lbl_afis.setPixmap(
                self.mevcut_afis_pixmap.scaled(
                    self.lbl_afis.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

    def _durum_yaz(self, mesaj: str, hata: bool = True):
        renk = "#dc2626" if hata else "#16a34a"
        self.lbl_durum.setStyleSheet(f"color: {renk}; font-weight: bold;")
        self.lbl_durum.setText(mesaj)

    def kayit_ol(self):
        ad_soyad = self.txt_ad_soyad.text().strip()
        email = self.txt_email.text().strip()
        sifre = self.txt_sifre.text().strip()

        if not ad_soyad or not email or not sifre:
            self._durum_yaz("Kayıt için ad soyad, e-posta ve şifre gerekli.")
            return

        try:
            res = requests.post(
                f"{API_URL}/kayit_ol",
                params={"ad_soyad": ad_soyad, "email": email, "sifre": sifre},
                timeout=8,
            )
            veri = res.json()
            if veri.get("durum") == "Hata":
                self._durum_yaz(veri.get("mesaj", "Kayıt başarısız."))
            else:
                self._durum_yaz("Kayıt başarılı! Şimdi giriş yapabilirsin.", hata=False)
        except requests.RequestException:
            self._durum_yaz("API'ye bağlanılamadı. Uvicorn çalışıyor mu?")

    def giris_yap(self):
        email = self.txt_email.text().strip()
        sifre = self.txt_sifre.text().strip()

        if not email or not sifre:
            self._durum_yaz("E-posta ve şifre girin.")
            return

        try:
            res = requests.post(
                f"{API_URL}/giris_yap",
                params={"email": email, "sifre": sifre},
                timeout=8,
            )
            veri = res.json()
            if veri.get("durum") == "Hata" or not veri.get("kullanici_id"):
                self._durum_yaz(veri.get("mesaj", "E-posta veya şifre hatalı!"))
                return

            self.kullanici_id = veri["kullanici_id"]
            self.kullanici_adi = veri.get("durum", "")
            self.lbl_kullanici.setText(f"Merhaba, {self.kullanici_adi}" if self.kullanici_adi else "")
            self.btn_admin.setVisible(bool(veri.get("admin")))
            self._durum_yaz("")
            self.stackedWidget.setCurrentIndex(1)
            self.filmleri_yukle()
        except requests.RequestException:
            self._durum_yaz("API'ye bağlanılamadı. Uvicorn çalışıyor mu?")

    def cikis_yap(self):
        onay = QMessageBox.question(
            self,
            "Çıkış Yap",
            "Hesabınızdan çıkış yapmak istiyor musunuz?",
        )
        if onay != QMessageBox.StandardButton.Yes:
            return

        self.kullanici_id = None
        self.kullanici_adi = ""
        self.lbl_kullanici.setText("")
        self.txt_sifre.clear()
        self.txt_arama.clear()
        self.secili_seans = None
        self.secili_koltuk = None
        self._durum_yaz("")
        self.stackedWidget.setCurrentIndex(0)


    def admin_paneli_ac(self):
        AdminPanel(API_URL, self).exec()
        self.filmleri_yukle()

    def filmleri_yukle(self):
        self.txt_arama.clear()
        self.tum_filmler = []
        try:
            res = requests.get(f"{API_URL}/filmler/vizyon", timeout=8)
            self.tum_filmler = res.json().get("filmler", [])
            self.filmleri_filtrele("")
        except requests.RequestException:
            QMessageBox.critical(self, "Bağlantı Hatası", "API'ye bağlanılamadı. Uvicorn açık mı?")

    def filmleri_filtrele(self, arama: str):
        sorgu = arama.strip().lower()
        self.list_filmler.clear()
        self.cmb_seanslar.clear()
        self.txt_film_detay.clear()
        self.mevcut_afis_pixmap = None
        self.lbl_afis.setText("Film seçin")

        if not sorgu:
            self.filmler = list(self.tum_filmler)
        else:
            self.filmler = [
                f for f in self.tum_filmler
                if sorgu in str(f.get("baslik", "")).lower()
                or sorgu in str(f.get("tur", "")).lower()
                or sorgu in str(f.get("yonetmen", "")).lower()
            ]

        for film in self.filmler:
            baslik = film.get("baslik", "İsimsiz Film")
            puan = film.get("imdb_puani", "-")
            yil = film.get("yil", "-")
            tur = film.get("tur", "")
            self.list_filmler.addItem(f"{baslik}   •   ★ {puan}   •   {yil}   •   {tur}")

        if self.filmler:
            self.list_filmler.setCurrentRow(0)
        else:
            self.txt_film_detay.setHtml(
                "<h2 style='color:#f8fafc;'>Film bulunamadı</h2>"
                "<p style='color:#94a3b8;'>Farklı bir arama deneyin veya seans ekleyin.</p>"
            )

    def film_secildi(self, index: int):
        if index < 0 or index >= len(self.filmler):
            return

        film = self.filmler[index]
        detay_html = f"""
        <div style='color:#f8fafc;'>
            <p style='color:#38bdf8; font-size:12px; font-weight:bold; letter-spacing:2px; margin-bottom:4px;'>VİZYONDA</p>
            <h1 style='color:#ffffff; font-size:30px; margin:0 0 8px 0;'>{film.get('baslik', '')}</h1>
            <p style='color:#facc15; font-size:14px; margin:0 0 12px 0;'>
                <b>★ IMDb {film.get('imdb_puani', '-')}</b>
                &nbsp;&nbsp;|&nbsp;&nbsp; {film.get('yil', '-')}
                &nbsp;&nbsp;|&nbsp;&nbsp; {film.get('sure', '-')}
                &nbsp;&nbsp;|&nbsp;&nbsp; {film.get('tur', '-')}
            </p>
            <p style='color:#e2e8f0; font-size:14px; line-height:1.5; margin:0 0 14px 0;'>{film.get('ozet', '')}</p>
            <p style='color:#94a3b8; font-size:13px; margin:0;'>
                <b style='color:#cbd5e1;'>Yönetmen:</b> {film.get('yonetmen', '-')}<br>
                <b style='color:#cbd5e1;'>Oyuncular:</b> {film.get('oyuncular', '-')}
            </p>
        </div>
        """
        self.txt_film_detay.setHtml(detay_html)
        self.afis_goster(film.get("afis_url"))
        self.seanslari_yukle(film["id"])

    def afis_goster(self, afis_url: str):
        if not afis_url or afis_url == "N/A":
            self.mevcut_afis_pixmap = None
            self.lbl_afis.setText("Afiş yok")
            return
        try:
            res = requests.get(afis_url, timeout=6)
            if res.status_code == 200:
                pixmap = QPixmap()
                pixmap.loadFromData(res.content)
                self.mevcut_afis_pixmap = pixmap
                self._afis_olcekle()
            else:
                self.mevcut_afis_pixmap = None
                self.lbl_afis.setText("Afiş yüklenemedi")
        except requests.RequestException:
            self.mevcut_afis_pixmap = None
            self.lbl_afis.setText("Afiş yüklenemedi")

    def seanslari_yukle(self, film_id: str):
        self.cmb_seanslar.clear()
        self.seanslar = []
        try:
            res = requests.get(f"{API_URL}/filmler/{film_id}/seanslar", timeout=8)
            self.seanslar = res.json().get("seanslar", [])
            for s in self.seanslar:
                metin = f"Salon {s.get('salon_adi', '')}  —  {s.get('tarih', '')}  {s.get('seans_saati', '')}"
                self.cmb_seanslar.addItem(metin)
        except requests.RequestException:
            pass


    def koltuk_ekranina_git(self):
        secim = self.cmb_seanslar.currentIndex()
        if secim < 0 or secim >= len(self.seanslar):
            QMessageBox.warning(self, "Uyarı", "Lütfen önce bir seans seçin.")
            return

        self.secili_seans = self.seanslar[secim]
        self.secili_koltuk = None
        self.lbl_secili_koltuk.setText("Boş: Gri  |  Seçili: Sarı  |  Dolu: Kırmızı")
        self.koltuklari_ciz(self.secili_seans["id"])
        self.stackedWidget.setCurrentIndex(2)

    def koltuklari_ciz(self, seans_id: str):
        while self.koltuk_layout.count():
            item = self.koltuk_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.koltuk_butonlari = {}

        dolu_koltuklar = set()
        try:
            res = requests.get(f"{API_URL}/seanslar/{seans_id}/koltuklar", timeout=8)
            dolu_koltuklar = set(res.json().get("dolu_koltuklar", []))
        except requests.RequestException:
            QMessageBox.warning(self, "Uyarı", "Dolu koltuk bilgisi alınamadı.")

        siralar = ["A", "B", "C", "D"]
        sutun_sayisi = 6

        for r, sira in enumerate(siralar):
            for c in range(sutun_sayisi):
                koltuk_no = f"{sira}{c + 1}"
                btn = QPushButton(koltuk_no)
                btn.setFixedSize(72, 56)

                if koltuk_no in dolu_koltuklar:
                    btn.setEnabled(False)
                    btn.setStyleSheet(SEAT_FULL_STYLE)
                else:
                    btn.setStyleSheet(SEAT_FREE_STYLE)
                    btn.clicked.connect(lambda checked=False, k=koltuk_no: self.koltuk_tiklandi(k))

                self.koltuk_butonlari[koltuk_no] = btn
                self.koltuk_layout.addWidget(btn, r, c)

    def koltuk_tiklandi(self, koltuk_no: str):
        if self.secili_koltuk and self.secili_koltuk in self.koltuk_butonlari:
            self.koltuk_butonlari[self.secili_koltuk].setStyleSheet(SEAT_FREE_STYLE)

        if self.secili_koltuk == koltuk_no:
            self.secili_koltuk = None
            self.lbl_secili_koltuk.setText("Boş: Gri  |  Seçili: Sarı  |  Dolu: Kırmızı")
            return

        self.secili_koltuk = koltuk_no
        self.koltuk_butonlari[koltuk_no].setStyleSheet(SEAT_SELECTED_STYLE)
        self.lbl_secili_koltuk.setText(f"Seçili Koltuk: {koltuk_no}")

    def bilet_al(self):
        if not self.secili_seans or not self.secili_koltuk:
            QMessageBox.warning(self, "Uyarı", "Lütfen bir koltuk seçin.")
            return

        try:
            res = requests.post(
                f"{API_URL}/bilet/al",
                params={
                    "kullanici_id": self.kullanici_id,
                    "seans_id": self.secili_seans["id"],
                    "koltuk_no": self.secili_koltuk,
                },
                timeout=8,
            )
            veri = res.json()
            if veri.get("durum") == "başarılı":
                QMessageBox.information(
                    self,
                    "Başarılı",
                    f"{self.secili_koltuk} numaralı koltuk için biletiniz alındı!",
                )
                self.secili_koltuk = None
                self.lbl_secili_koltuk.setText("Boş: Gri  |  Seçili: Sarı  |  Dolu: Kırmızı")
                self.koltuklari_ciz(self.secili_seans["id"])
            else:
                QMessageBox.warning(self, "Hata", veri.get("mesaj", "Bilet alınamadı."))
        except requests.RequestException:
            QMessageBox.critical(self, "Bağlantı Hatası", "API'ye bağlanılamadı.")


    def biletlerime_git(self):
        self.biletleri_yukle()
        self.stackedWidget.setCurrentIndex(3)

    def biletleri_yukle(self):
        self.list_biletler.clear()
        if not self.kullanici_id:
            return
        try:
            res = requests.get(f"{API_URL}/kullanicilar/{self.kullanici_id}/biletler", timeout=8)
            biletler = res.json().get("biletler", [])
            for b in biletler:
                metin = (
                    f"{b.get('baslik', '')}   |   Salon: {b.get('salon_adi', '')}   |   "
                    f"{b.get('tarih', '')} {b.get('seans_saati', '')}   |   Koltuk: {b.get('koltuk_no', '')}"
                )
                item = QListWidgetItem(metin)
                item.setData(Qt.ItemDataRole.UserRole, b.get("bilet_id"))
                self.list_biletler.addItem(item)
        except requests.RequestException:
            QMessageBox.critical(self, "Bağlantı Hatası", "Biletler yüklenemedi.")

    def bilet_iptal(self):
        item = self.list_biletler.currentItem()
        if not item:
            QMessageBox.warning(self, "Uyarı", "Lütfen iptal etmek istediğiniz bileti seçin.")
            return

        bilet_id = item.data(Qt.ItemDataRole.UserRole)
        onay = QMessageBox.question(
            self,
            "Bilet İptali",
            "Seçili bileti iptal etmek istediğinize emin misiniz?",
        )
        if onay != QMessageBox.StandardButton.Yes:
            return

        try:
            res = requests.delete(
                f"{API_URL}/kullanicilar/{self.kullanici_id}/biletler/{bilet_id}",
                timeout=8,
            )
            veri = res.json()
            if veri.get("durum") == "Başarılı":
                QMessageBox.information(self, "Başarılı", "Bilet iptal edildi.")
                self.biletleri_yukle()
            else:
                QMessageBox.warning(self, "Hata", veri.get("mesaj", "Bilet iptal edilemedi."))
        except requests.RequestException:
            QMessageBox.critical(self, "Bağlantı Hatası", "API'ye bağlanılamadı.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    pencere = SinemaApp()
    pencere.showMaximized()
    sys.exit(app.exec())