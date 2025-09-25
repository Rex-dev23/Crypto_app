import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QLineEdit, QRadioButton, QPushButton, QMessageBox
from PyQt5.uic import loadUi
import pymysql

class EditTranzactions(QMainWindow):
    def __init__(self, transaction):
        super(EditTranzactions, self).__init__()
        loadUi("../ui_forms/EditTranzactions.ui", self)
        self.transaction = transaction
        self.load_transaction_data()

        # Обработчики для радиокнопок
        self.radioButton = self.findChild(QRadioButton, 'radioButton')
        self.radioButton_2 = self.findChild(QRadioButton, 'radioButton_2')
        self.radioButton.toggled.connect(self.update_transaction_type)
        self.radioButton_2.toggled.connect(self.update_transaction_type)

        # Обработчик для кнопки "Сохранить"
        self.pushButton = self.findChild(QPushButton, 'pushButton')
        self.pushButton.clicked.connect(self.save_transaction)

    def load_transaction_data(self):
        self.findChild(QLineEdit, 'lineEdit').setText(self.transaction.get('name_coins', ''))
        self.findChild(QLineEdit, 'lineEdit_2').setText(str(self.transaction.get('price', '')))
        self.findChild(QLineEdit, 'lineEdit_3').setText(str(self.transaction.get('quantity_coins', '')))

        # Установка правильного радиокнопки в зависимости от типа транзакции
        if self.transaction.get('price', 0) > 0:
            self.radioButton.setChecked(True)
        else:
            self.radioButton_2.setChecked(True)

    def update_transaction_type(self):
        if self.radioButton.isChecked():
            self.transaction['type'] = 'buy'
        elif self.radioButton_2.isChecked():
            self.transaction['type'] = 'sell'

    def save_transaction(self):
        name_coins = self.findChild(QLineEdit, 'lineEdit').text()
        price = float(self.findChild(QLineEdit, 'lineEdit_2').text())
        quantity_coins = int(self.findChild(QLineEdit, 'lineEdit_3').text())

        try:
            db = pymysql.connect(host='localhost', user='root', password='', db='Crypto', charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor)
            cursor = db.cursor()

            transaction_type = self.transaction.get('type', 'buy')
            price = price if transaction_type == 'buy' else -price

            sql = """
            UPDATE user_transactions
            SET price = %s, quantity_coins = %s
            WHERE id = %s
            """
            cursor.execute(sql, (price, quantity_coins, self.transaction['id']))
            db.commit()
            cursor.close()
            db.close()
            QMessageBox.information(self, "Успех", "Транзакция успешно обновлена")
            self.close()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при обновлении транзакции: {e}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = EditTranzactions({})
    window.show()
    sys.exit(app.exec())
