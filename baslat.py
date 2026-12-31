import os
import sys
import threading
import time
from pathlib import Path

from dotenv import load_dotenv

# exe çalışırken .env dosyası exe'nin yanından okunur
if getattr(sys, "frozen", False):
    klasor = Path(sys.executable).resolve().parent
else:
    klasor = Path(__file__).resolve().parent
load_dotenv(klasor / ".env")

if sys.stdout is None or sys.stderr is None:
    sys.stdout = sys.stderr = open(klasor / "sinema_log.txt", "w", encoding="utf-8", buffering=1)

import uvicorn
from PyQt6.QtWidgets import QApplication, QMessageBox

from main import app as api
from ui_app import SinemaApp
 

def calistir():
    qt = QApplication(sys.argv)

    sunucu = uvicorn.Server(uvicorn.Config(api, host="127.0.0.1", port=8000))
    is_parcacigi = threading.Thread(target=sunucu.run, daemon=True)
    is_parcacigi.start()

    bitis = time.time() + 20
    while not sunucu.started and is_parcacigi.is_alive() and time.time() < bitis:
        time.sleep(0.1)

    if not sunucu.started:
        QMessageBox.critical(None, "Hata", "API başlatılamadı. 8000 portu dolu olabilir.")
        return 1

    pencere = SinemaApp()
    pencere.showMaximized()
    kod = qt.exec()
    sunucu.should_exit = True
    is_parcacigi.join(timeout=5)
    return kod


if __name__ == "__main__":
    sys.exit(calistir())
