import sys
import requests
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QMessageBox
from PyQt5.uic import loadUi
import pymysql

from dashboard import PriceQuotation

class Aut(QMainWindow):
    def __init__(self):
        super(Aut, self).__init__()
        loadUi("../ui_forms/Authorization.ui", self)
        self.pushButton.clicked.connect(self.aut)
        self.init_db()

    def init_db(self):
        """ Инициализация подключения к базе данных """
        try:
            self.db = pymysql.connect(host='localhost', user='root', password='', db='Crypto', charset='utf8mb4')
            self.cursor = self.db.cursor(pymysql.cursors.DictCursor)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось подключиться к базе данных: {str(e)}")

    def aut(self):
        login = self.lineEdit.text()
        password = self.lineEdit_2.text()

        try:
            query = """ 
            SELECT u.id_users, u.email, p.password 
            FROM Users u
            JOIN User_password_history p ON u.id_user_password_history = p.id_history
            WHERE u.email = %s AND p.password = %s
            """
            self.cursor.execute(query, (login, password))
            result = self.cursor.fetchone()

            if result:
                self.user_id = result['id_users']
                self.close()
                self.window = PriceQuotation(self.user_id)
                self.window.show()
            else:
                QMessageBox.critical(self, "Ошибка", "Неверный пароль или логин")

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Aut()
    window.show()
    sys.exit(app.exec())
