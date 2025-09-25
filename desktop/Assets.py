import sys
import pymysql
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QHBoxLayout, QWidget, QScrollArea, QFrame, QPushButton
from PyQt5.uic import loadUi

class Connection:
    def __init__(self, host, user, password, database):
        try:
            self.connection = pymysql.connect(host=host, user=user, password=password, database=database)
        except pymysql.MySQLError as e:
            print(f"Error connecting to MySQL: {e}")
            sys.exit(1)

class Assets(QMainWindow):
    def __init__(self, user_id):
        super(Assets, self).__init__()
        loadUi("../ui_forms/Assets.ui", self)
        self.user_id = user_id
        self.db = Connection(host="localhost", user="root", password="", database="Crypto")
        self.scrollArea = self.findChild(QScrollArea, 'scrollArea')
        self.scrollWidgetContents = self.scrollArea.findChild(QWidget, 'scrollAreaWidgetContents')
        self.pushButton = self.findChild(QPushButton, 'pushButton')
        self.pushButton.clicked.connect(self.load_user_assets)
        self.load_user_assets()

    def load_user_assets(self):
        try:
            cursor = self.db.connection.cursor(pymysql.cursors.DictCursor)
            sql = """
            SELECT Coins.name_coins, user_transactions.quantity_coins, Course.purchase_price, Course.profit, Course.loss, Course.AVG 
            FROM user_transactions
            JOIN Coins ON user_transactions.id_coins = Coins.id_coin
            JOIN Course ON Coins.id_course = Course.id_course
            WHERE user_transactions.id_users = %s
            """
            cursor.execute(sql, (self.user_id,))
            assets = cursor.fetchall()
            cursor.close()

            if assets:
                self.display_assets(assets)
            else:
                print("No assets found for the user.")
        except pymysql.MySQLError as e:
            print(f"Error executing query: {e}")

    def display_assets(self, assets):
        layout = QVBoxLayout(self.scrollWidgetContents)
        for i in reversed(range(layout.count())):
            widget_to_remove = layout.itemAt(i).widget()
            layout.removeWidget(widget_to_remove)
            widget_to_remove.setParent(None)

        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel("Монета"))
        header_layout.addWidget(QLabel("Количество"))
        header_layout.addWidget(QLabel("Цена"))
        header_layout.addWidget(QLabel("П/У"))
        header_layout.addWidget(QLabel("AVG"))
        header_widget = QWidget()
        header_widget.setLayout(header_layout)
        layout.addWidget(header_widget)

        for asset in assets:
            asset_layout = QHBoxLayout()
            coin_label = QLabel(f"{asset['name_coins']}")
            quantity_label = QLabel(f"{asset['quantity_coins']}")
            price_label = QLabel(f"{asset['purchase_price']}")
            avg_label = QLabel(f"{asset['AVG']}")

            try:
                pnl = (float(asset['purchase_price'].replace('$', '')) - asset['AVG']) * asset['quantity_coins']
                pnl_label = QLabel(f"{pnl}$")
                pnl_label.setStyleSheet(f"color: {'green' if pnl >= 0 else 'red'}")
            except ValueError:
                pnl_label = QLabel("N/A")
                pnl_label.setStyleSheet("color: black")

            asset_layout.addWidget(coin_label)
            asset_layout.addWidget(quantity_label)
            asset_layout.addWidget(price_label)
            asset_layout.addWidget(pnl_label)
            asset_layout.addWidget(avg_label)

            asset_widget = QWidget()
            asset_widget.setLayout(asset_layout)

            layout.addWidget(asset_widget)

            line = QFrame()
            line.setFrameShape(QFrame.HLine)
            line.setFrameShadow(QFrame.Sunken)
            layout.addWidget(line)

        self.scrollWidgetContents.setLayout(layout)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    user_id = 1  # Используйте реальный user_id пользователя после авторизации
    window = Assets(user_id)
    window.show()
    sys.exit(app.exec())
