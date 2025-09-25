import sys
import pymysql
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QHBoxLayout, QWidget, QScrollArea, QPushButton, QComboBox, QFrame
from PyQt5.QtCore import Qt
from PyQt5.uic import loadUi
from EditTranzaction import EditTranzactions  # Импортируем окно редактирования

class Tranzactions(QMainWindow):
    def __init__(self, user_id):
        super(Tranzactions, self).__init__()
        loadUi("../ui_forms/Tranzactions.ui", self)
        self.user_id = user_id  # Сохраняем user_id
        self.scrollArea = self.findChild(QScrollArea, 'scrollArea')
        self.scrollWidgetContents = self.scrollArea.findChild(QWidget, 'scrollAreaWidgetContents')
        self.comboBox = self.findChild(QComboBox, 'comboBox')
        self.comboBox_2 = self.findChild(QComboBox, 'comboBox_2')
        self.comboBox_3 = self.findChild(QComboBox, 'comboBox_3')
        self.pushButton = self.findChild(QPushButton, 'pushButton')
        self.pushButton.clicked.connect(self.load_filtered_transactions)
        self.db = pymysql.connect(host='localhost', user='root', password='', db='Crypto', charset='utf8mb4',
                                  cursorclass=pymysql.cursors.DictCursor)
        self.load_coins()
        self.load_transaction_types()
        self.load_transaction_dates()
        self.load_user_transactions()

    def load_coins(self):
        cursor = self.db.cursor()
        sql = "SELECT id_coin, name_coins FROM Coins"
        cursor.execute(sql)
        coins = cursor.fetchall()
        self.comboBox.addItem("Все", None)
        for coin in coins:
            self.comboBox.addItem(coin['name_coins'], coin['id_coin'])
        cursor.close()

    def load_transaction_types(self):
        self.comboBox_2.addItem("Все", None)
        self.comboBox_2.addItem("Покупка", "buy")
        self.comboBox_2.addItem("Продажа", "sell")

    def load_transaction_dates(self):
        cursor = self.db.cursor()
        sql = "SELECT DISTINCT DATE(timestamp) as date FROM coin_prices ORDER BY date DESC"
        cursor.execute(sql)
        dates = cursor.fetchall()
        self.comboBox_3.addItem("Все", None)
        for date in dates:
            self.comboBox_3.addItem(str(date['date']))
        cursor.close()

    def load_user_transactions(self):
        cursor = self.db.cursor()
        sql = """
        SELECT ut.*, c.name_coins, cp.price as current_price, cs.AVG, DATE(cp.timestamp) as date
        FROM user_transactions ut
        JOIN Coins c ON ut.id_coins = c.id_coin
        JOIN coin_prices cp ON cp.id_coin = ut.id_coins
        JOIN Course cs ON c.id_course = cs.id_course
        WHERE ut.id_users = %s
        ORDER BY date DESC
        """
        cursor.execute(sql, (self.user_id,))
        transactions = cursor.fetchall()
        cursor.close()

        self.display_transactions(transactions)

    def load_filtered_transactions(self):
        transaction_type = self.comboBox_2.currentData()
        coin_id = self.comboBox.currentData()
        date = self.comboBox_3.currentText()

        cursor = self.db.cursor()

        sql = """
        SELECT ut.*, c.name_coins, cp.price as current_price, cs.AVG, DATE(cp.timestamp) as date
        FROM user_transactions ut
        JOIN Coins c ON ut.id_coins = c.id_coin
        JOIN coin_prices cp ON cp.id_coin = ut.id_coins
        JOIN Course cs ON c.id_course = cs.id_course
        WHERE ut.id_users = %s
        """
        params = [self.user_id]

        if transaction_type:
            if transaction_type == "buy":
                sql += " AND ut.price > 0"
            elif transaction_type == "sell":
                sql += " AND ut.price <= 0"

        if coin_id is not None:
            sql += " AND ut.id_coins = %s"
            params.append(coin_id)

        if date != "Все":
            sql += " AND DATE(cp.timestamp) = %s"
            params.append(date)

        sql += " ORDER BY date DESC"

        print("SQL Query:", sql)  # Отладочное сообщение
        print("Params:", params)  # Отладочное сообщение

        cursor.execute(sql, tuple(params))
        transactions = cursor.fetchall()
        cursor.close()

        print("Transactions:", transactions)  # Отладочное сообщение

        self.display_transactions(transactions)

    def display_transactions(self, transactions):
        layout = QVBoxLayout(self.scrollWidgetContents)
        for i in reversed(range(layout.count())):
            widget_to_remove = layout.itemAt(i).widget()
            layout.removeWidget(widget_to_remove)
            widget_to_remove.setParent(None)

        current_date = None
        for transaction in transactions:
            date = transaction['date']
            if date != current_date:
                current_date = date
                date_label = QLabel(f"Дата: {current_date.strftime('%B %d')}")
                date_label.setStyleSheet("font-weight: bold; font-size: 14px;")
                layout.addWidget(date_label)

            p_l = (transaction['current_price'] - transaction['AVG']) * transaction['quantity_coins']
            color = "green" if p_l > 0 else "red"
            p_l = abs(p_l)

            transaction_layout = QHBoxLayout()
            label = QLabel(
                f"Тип: {'Покупка' if transaction['price'] > 0 else 'Продажа'} Монета: {transaction['name_coins']} Цена: {transaction['current_price']}$ P/L: ")
            p_l_label = QLabel(f"{p_l}$")
            p_l_label.setStyleSheet(f"color: {color}")

            transaction_layout.addWidget(label)
            transaction_layout.addWidget(p_l_label)
            transaction_widget = QWidget()
            transaction_widget.setLayout(transaction_layout)
            transaction_widget.mousePressEvent = lambda event, trans=transaction: self.open_edit_window(trans)

            layout.addWidget(transaction_widget)

            # Добавляем разделительную линию
            line = QFrame()
            line.setFrameShape(QFrame.HLine)
            line.setFrameShadow(QFrame.Sunken)
            layout.addWidget(line)

        self.scrollWidgetContents.setLayout(layout)

    def open_edit_window(self, transaction):
        self.edit_window = EditTranzactions(transaction)
        self.edit_window.show()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    user_id = None  # Переменная для хранения user_id
    window = Tranzactions(user_id)
    window.show()
    sys.exit(app.exec())
