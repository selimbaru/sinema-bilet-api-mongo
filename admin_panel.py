import requests
from PyQt6.QtCore import QDate, Qt, QTime
from PyQt6.QtWidgets import (
    QCheckBox, QDateEdit, QDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton,
    QTimeEdit, QVBoxLayout,
)


class AdminPanel(QDialog):
    def __init__(self, api_url, parent=None):
        super().__init__(parent)
        self.api_url = api_url
        self.setWindowTitle("Yönetim Paneli")
        self.resize(560, 560)

        self.txt_film = QLineEdit()
        self.txt_film.setPlaceholderText("Film adı (ör. Inception)")
        btn_film = QPushButton("Film Ekle")
        btn_film.setAutoDefault(False)
        btn_film.clicked.connect(self.film_ekle)
        self.txt_film.returnPressed.connect(self.film_ekle)

        ust = QHBoxLayout()
        ust.addWidget(self.txt_film)
        ust.addWidget(btn_film)

        self.chk_tumu = QCheckBox("Vizyondakileri de göster")
        self.chk_tumu.toggled.connect(lambda _: self.listeyi_yukle())
        self.liste = QListWidget()

        self.txt_salon = QLineEdit("1")
        self.tarih = QDateEdit(QDate.currentDate())
        self.tarih.setDisplayFormat("dd.MM.yyyy")
        self.tarih.setCalendarPopup(True)
        self.saat = QTimeEdit(QTime(20, 0))
        self.saat.setDisplayFormat("HH:mm")

        form = QFormLayout()
        form.addRow("Salon:", self.txt_salon)
        form.addRow("Tarih:", self.tarih)
        form.addRow("Saat:", self.saat)

        btn_seans = QPushButton("Seçili Filme Seans Ekle")
        btn_seans.setAutoDefault(False)
        btn_seans.clicked.connect(self.seans_ekle)

        ana = QVBoxLayout(self)
        ana.addLayout(ust)
        ana.addWidget(QLabel("Kayıtlı filmler (vizyonda olmayanlar)"))
        ana.addWidget(self.chk_tumu)
        ana.addWidget(self.liste)
        ana.addLayout(form)
        ana.addWidget(btn_seans)

        self.listeyi_yukle()

    def _istek(self, metot, yol, **kwargs):
        try:
            res = requests.request(metot, f"{self.api_url}{yol}", timeout=20, **kwargs)
            res.raise_for_status()
            return res.json()
        except (requests.RequestException, ValueError):
            QMessageBox.critical(self, "Hata", "İşlem yapılamadı. sinema_log.txt dosyasına bakın.")
            return None

    def listeyi_yukle(self, secilecek_id=None):
        self.liste.clear()
        yollar = ["/filmler/vizyonda-olmayan"]
        if self.chk_tumu.isChecked():
            yollar.append("/filmler/vizyon")
        for yol in yollar:
            veri = self._istek("GET", yol)
            if veri is None:
                return
            for film in veri.get("filmler", []):
                item = QListWidgetItem(f"{film.get('baslik')} ({film.get('yil')})")
                item.setData(Qt.ItemDataRole.UserRole, film["id"])
                self.liste.addItem(item)
                if film["id"] == secilecek_id:
                    self.liste.setCurrentItem(item)

    def film_ekle(self):
        ad = self.txt_film.text().strip()
        if not ad:
            return
        veri = self._istek("POST", "/film/ekle", params={"film_adi": ad})
        if veri is None:
            return
        QMessageBox.information(self, "Film", veri.get("mesaj", ""))
        if veri.get("film_id"):
            self.txt_film.clear()
            self.listeyi_yukle(veri["film_id"])

    def seans_ekle(self):
        item = self.liste.currentItem()
        salon = self.txt_salon.text().strip()
        if not item or not salon:
            QMessageBox.warning(self, "Uyarı", "Listeden bir film seçin ve salon yazın.")
            return
        veri = self._istek("POST", "/seans/ekle", params={
            "film_id": item.data(Qt.ItemDataRole.UserRole),
            "salon_adi": salon,
            "tarih": self.tarih.date().toString("dd.MM.yyyy"),
            "seans_saati": self.saat.time().toString("HH:mm"),
        })
        if veri is None:
            return
        QMessageBox.information(self, "Seans", veri.get("mesaj", ""))
        self.listeyi_yukle()
