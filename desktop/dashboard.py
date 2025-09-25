import sys
import requests
import numpy as np
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QMessageBox, QVBoxLayout, QWidget, QHBoxLayout, QScrollArea
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
from PyQt5.uic import loadUi
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from Balance import Dashboard
from Tranzactions import Tranzactions
from Analytics import  Analytics
from Assets import  Assets

class DynamicMplCanvas(FigureCanvas):
    """A dynamic canvas to update the graph live."""

    def __init__(self, data, parent=None, width=5, height=4, dpi=100):
        fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = fig.add_subplot(111)
        FigureCanvas.__init__(self, fig)
        self.setParent(parent)
        self.plot_data(data)

    def plot_data(self, data):
        self.axes.clear()
        self.axes.plot(data, '-')
        self.axes.set_xticks([])
        self.axes.set_yticks([])
        self.draw()

class PriceQuotation(QMainWindow):
    def __init__(self, user_id):
        super(PriceQuotation, self).__init__()
        self.user_id = user_id
        loadUi("../ui_forms/untitled.ui", self)
        self.scrollArea = self.findChild(QScrollArea, 'scrollArea')
        self.scrollWidgetContents = self.scrollArea.widget()
        self.initUI()
        self.loadBitcoinPrices()
        self.pushButton.clicked.connect(self.show_add_transaction_window)
        self.pushButton_5.clicked.connect(self.show_add_transaction)
        self.pushButton_3.clicked.connect(self.show_add_analyticks)
        self.pushButton_4.clicked.connect(self.show_add_assets)





    def initUI(self):
        self.vLayout = QVBoxLayout(self.scrollWidgetContents)
        self.scrollWidgetContents.setLayout(self.vLayout)

    def loadBitcoinPrices(self):
        try:
            coin_ids = "bitcoin,ethereum,tether,binancecoin,solana,usd-coin,xrp,dogecoin,ton,cardano,shiba-inu,avalanche,polkadot"
            url = f"https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids={coin_ids}&order=market_cap_desc&per_page=13&page=1&sparkline=true"
            response = requests.get(url)
            data = response.json()

            if not isinstance(data, list):
                raise ValueError("Ошибка в полученных данных, ожидался список объектов. Полученные данные: {}".format(data))

            for coin in data:
                self.displayCoinData(coin)

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def displayCoinData(self, coin):
        try:
            hLayout = QHBoxLayout()
            pixmap = QPixmap()
            pixmap.loadFromData(requests.get(coin['image']).content)
            label_img = QLabel()
            label_img.setPixmap(pixmap.scaled(30, 30, Qt.KeepAspectRatio))

            label_price = QLabel(f"${coin['current_price']:,}")
            label_change = QLabel(f"{coin['price_change_percentage_24h']:.2f}%")
            label_change.setStyleSheet("color: green;" if coin['price_change_percentage_24h'] > 0 else "color: red;")

            price_data = coin['sparkline_in_7d']['price']
            mpl_canvas = DynamicMplCanvas(price_data, self, width=2, height=1, dpi=100)

            hLayout.addWidget(label_img)
            hLayout.addWidget(label_price)
            hLayout.addWidget(label_change)
            hLayout.addWidget(mpl_canvas)

            row = QWidget()
            row.setLayout(hLayout)
            self.vLayout.addWidget(row)

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def show_add_transaction_window(self):
        try:
            self.add_transaction_window = Dashboard(self.user_id)
            self.add_transaction_window.show()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {e}")

    def show_add_transaction(self):
        try:
            self.add_transaction_window = Tranzactions(self.user_id)
            self.add_transaction_window.show()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {e}")

    def show_add_analyticks(self):
        try:
            self.add_transaction_window = Analytics(self.user_id)
            self.add_transaction_window.show()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {e}")
    def show_add_assets(self):
        try:
            self.add_transaction_window = Assets(self.user_id)
            self.add_transaction_window.show()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {e}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PriceQuotation()
    window.show()
    sys.exit(app.exec())
