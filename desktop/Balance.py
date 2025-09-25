import sys
import requests
import pymysql
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QWidget, QMessageBox
from PyQt5.QtCore import QThread, pyqtSignal, QTimer
from PyQt5.uic import loadUi
from AddTranzactions import AddTranzactions
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

class Connection:
    def __init__(self, host, user, password, database):
        self.connection = pymysql.connect(host=host, user=user, password=password, database=database)

class UpdateThread(QThread):
    finished = pyqtSignal(str)
    update_data = pyqtSignal(object)

    def __init__(self, db, user_id):
        super().__init__()
        self.db = db
        self.user_id = user_id

    def run(self):
        try:
            cursor = self.db.connection.cursor(pymysql.cursors.DictCursor)
            sql = """
            SELECT DISTINCT Coins.id_coin, Coins.name_coins, Coins.id_course
            FROM user_transactions
            JOIN Coins ON user_transactions.id_coins = Coins.id_coin
            WHERE user_transactions.id_users = %s
            """
            cursor.execute(sql, (self.user_id,))
            coins = cursor.fetchall()

            for coin in coins:
                coin_id = coin['id_coin']
                coin_name = coin['name_coins'].lower()
                id_course = coin['id_course']
                url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_name}&vs_currencies=usd"
                response = requests.get(url)
                price_data = response.json()
                current_price = price_data.get(coin_name, {}).get('usd')

                if current_price is None:
                    print(f"API не вернул цену для {coin_name}")
                    continue

                print(f"Обновляем цену для {coin_name}: {current_price}$")
                update_sql = "UPDATE Course SET purchase_price = %s WHERE id_course = %s"
                cursor.execute(update_sql, (f"{current_price}$", id_course))

            self.db.connection.commit()
            cursor.close()
            self.finished.emit("Обновление завершено успешно")
        except Exception as e:
            self.finished.emit(f"Ошибка: {e}")

class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = fig.add_subplot(111)
        super(MplCanvas, self).__init__(fig)
        self.setParent(parent)

    def plot(self, data, color):
        self.axes.clear()
        self.axes.plot(data, color=color)
        self.draw()

class Dashboard(QMainWindow):
    def __init__(self, user_id):
        super(Dashboard, self).__init__()
        loadUi("../ui_forms/Balance.ui", self)
        self.user_id = user_id
        self.db = Connection(host="localhost", user="root", password="", database="Crypto")
        self.balance_label = QLabel()  # Создаем QLabel для отображения баланса
        self.load_user_balance()
        self.load_user_transactions()
        self.init_price_updater()
        self.pushButton.clicked.connect(self.start_update)
        self.update_thread = UpdateThread(self.db, self.user_id)
        self.update_thread.finished.connect(self.update_status)
        self.pushButton_2.clicked.connect(self.show_add_transaction_window)

        # Создание графика
        self.canvas = MplCanvas(self, width=5, height=4, dpi=100)
        layout = QVBoxLayout(self.findChild(QWidget, 'widget_4'))
        layout.addWidget(self.canvas)

    def load_user_balance(self):
        cursor = self.db.connection.cursor(pymysql.cursors.DictCursor)
        sql = "SELECT balance FROM Wallet_users WHERE id_users = %s"
        cursor.execute(sql, (self.user_id,))
        result = cursor.fetchone()
        if result:
            # Очищаем предыдущие виджеты из layout
            balance_widget = self.findChild(QWidget, 'widget_2')
            layout = balance_widget.layout()
            if layout is None:
                layout = QVBoxLayout(balance_widget)
                balance_widget.setLayout(layout)
            else:
                for i in reversed(range(layout.count())):
                    layout.itemAt(i).widget().setParent(None)

            # Добавляем новый QLabel с обновленным балансом
            self.balance_label.setText(f"Баланс: {result['balance']}$")
            self.balance_label.setStyleSheet("font-size: 16pt; font-family: 'Segoe UI Variable Small Semibol';")
            layout.addWidget(self.balance_label)

    def load_user_transactions(self):
        widget = self.findChild(QWidget, 'widget_3')
        if widget:
            layout = widget.layout()
            if not layout:
                layout = QVBoxLayout(widget)
            for i in reversed(range(layout.count())):
                widget_to_remove = layout.itemAt(i).widget()
                layout.removeWidget(widget_to_remove)
                widget_to_remove.setParent(None)

            cursor = self.db.connection.cursor(pymysql.cursors.DictCursor)
            sql = """
            SELECT Coins.name_coins, user_transactions.quantity_coins, Course.purchase_price, Course.profit, Course.loss 
            FROM user_transactions
            JOIN Coins ON user_transactions.id_coins = Coins.id_coin
            JOIN Course ON Coins.id_course = Course.id_course
            WHERE user_transactions.id_users = %s
            """
            cursor.execute(sql, (self.user_id,))
            results = cursor.fetchall()

            for transaction in results:
                label = QLabel(
                    f"{transaction['name_coins']}: {transaction['quantity_coins']} монет по цене {transaction['purchase_price']}, Прибыль: {transaction['profit']}$, Убыток: {transaction['loss']}$")
                label.setStyleSheet("font-size: 8pt; font-family: 'Segoe UI Variable Small Semibol';")
                layout.addWidget(label)
                self.plot_transaction(transaction)
        else:
            print("Widget 'widget_3' not found!")

    def plot_transaction(self, transaction):
        try:
            coin_name = transaction['name_coins'].lower()
            url = f"https://api.coingecko.com/api/v3/coins/{coin_name}/market_chart?vs_currency=usd&days=7"
            response = requests.get(url)
            data = response.json()
            prices = [price[1] for price in data['prices']]
            color = 'green' if prices[-1] >= prices[0] else 'red'
            self.canvas.plot(prices, color=color)
        except Exception as e:
            print(f"Ошибка при построении графика: {e}")

    def init_price_updater(self):
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_prices)
        self.timer.start(30000)

    def update_prices(self):
        self.start_update()

    def start_update(self):
        if not self.update_thread.isRunning():
            self.update_thread.start()

    def update_status(self, message):
        print(message)
        self.load_user_transactions()
        self.load_user_balance()  # Добавляем вызов для обновления баланса

    def show_add_transaction_window(self):
        self.add_transaction_window = AddTranzactions()
        self.add_transaction_window.show()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    user_id = None  # Переменная для хранения user_id
    window = Dashboard(user_id)
    window.show()
    sys.exit(app.exec())
