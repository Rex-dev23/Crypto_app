import sys
import pymysql
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox
from PyQt5.uic import loadUi

from dashboard import PriceQuotation  # Импортируем ваше окно Dashboard
from Authorization import Aut
class Registration(QMainWindow):
    def __init__(self):
        super(Registration, self).__init__()
        loadUi("../ui_forms/Registration.ui", self)
        self.pushButton.clicked.connect(self.register_user)
        self.init_db()

    def init_db(self):
        """ Инициализация подключения к базе данных """
        try:
            self.db = pymysql.connect(host='localhost', user='root', password='', db='Crypto', charset='utf8mb4')
            self.cursor = self.db.cursor(pymysql.cursors.DictCursor)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось подключиться к базе данных: {str(e)}")

    def register_user(self):
        fname = self.lineEdit.text()
        lname = self.lineEdit_2.text()
        email = self.lineEdit_3.text()
        password = self.lineEdit_4.text()

        if not fname or not lname or not email or not password:
            QMessageBox.critical(self, "Ошибка", "Пожалуйста, заполните все поля")
            return

        try:
            # Создаем запись в таблице User_password_history
            query_history = "INSERT INTO User_password_history (password, email_users) VALUES (%s, %s)"
            self.cursor.execute(query_history, (password, email))
            self.db.commit()

            # Получаем id только что созданной записи
            query_get_id_history = "SELECT id_history FROM User_password_history WHERE email_users = %s"
            self.cursor.execute(query_get_id_history, (email,))
            result = self.cursor.fetchone()
            id_user_password_history = result['id_history']

            # Создаем запись в таблице Users
            query_users = "INSERT INTO Users (fname, name, email, id_user_password_history, patronymic, passport_series, passport_number, phone, id_roles) VALUES (%s, %s, %s, %s, '', 0, 0, 0, 1)"
            self.cursor.execute(query_users, (fname, lname, email, id_user_password_history))
            self.db.commit()

            QMessageBox.information(self, "Успешно", "Регистрация прошла успешно")
            self.goto_authorization()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка при регистрации: {str(e)}")

    def goto_authorization(self):
        self.close()
        self.authorization_window = Aut()
        self.authorization_window.show()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Registration()
    window.show()
    sys.exit(app.exec())
