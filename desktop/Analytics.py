import sys
import requests
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QLabel, QWidget
from PyQt5.uic import loadUi
import pymysql
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

class Connection:
    def __init__(self, host, user, password, database):
        self.connection = pymysql.connect(host=host, user=user, password=password, database=database)

class Analytics(QMainWindow):
    def __init__(self, user_id):
        super(Analytics, self).__init__()
        loadUi("../ui_forms/Analytics.ui", self)
        self.user_id = user_id
        self.db = Connection(host="localhost", user="root", password="", database="Crypto")
        self.load_user_coins()

    def load_user_coins(self):
        cursor = self.db.connection.cursor(pymysql.cursors.DictCursor)
        sql = """
        SELECT Coins.name_coins, SUM(user_transactions.quantity_coins) as total_quantity
        FROM user_transactions
        JOIN Coins ON user_transactions.id_coins = Coins.id_coin
        WHERE user_transactions.id_users = %s
        GROUP BY Coins.name_coins
        """
        cursor.execute(sql, (self.user_id,))
        coins = cursor.fetchall()
        cursor.close()

        coin_names = [coin['name_coins'] for coin in coins]
        quantities = [coin['total_quantity'] for coin in coins]
        total = sum(quantities)
        percentages = [q / total * 100 for q in quantities]

        self.display_pie_chart(coin_names, percentages)

    def display_pie_chart(self, labels, sizes):
        figure, ax = plt.subplots()
        figure.patch.set_facecolor('none')  # Установка прозрачного фона для фигуры
        ax.set_facecolor('none')  # Установка прозрачного фона для оси

        ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90)
        ax.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle.

        canvas = FigureCanvas(figure)
        chart_layout = QHBoxLayout(self.findChild(QWidget, 'widget_2'))
        chart_layout.addWidget(canvas)

        labels_layout = QVBoxLayout()
        for label, size in zip(labels, sizes):
            coin_label = QLabel(f"{label}: {size:.1f}%")
            coin_label.setStyleSheet("background-color: rgba(225, 225, 225, 225);")
            labels_layout.addWidget(coin_label)
        chart_layout.addLayout(labels_layout)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    user_id = None  # Используйте реальный user_id пользователя после авторизации
    window = Analytics(user_id)
    window.show()
    sys.exit(app.exec())
