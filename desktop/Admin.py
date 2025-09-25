import sys
import pymysql
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QLabel, QVBoxLayout, QPushButton, QLineEdit, QWidget
from PyQt5.uic import loadUi

class Admin(QMainWindow):
    def __init__(self):
        super(Admin, self).__init__()
        loadUi("../ui_forms/Admin.ui", self)
        self.init_db()
        self.load_users()
        self.comboBox.currentIndexChanged.connect(self.load_user_transactions)
        self.pushButton.clicked.connect(self.save_data)

        # Загружаем транзакции для первого пользователя при запуске
        if self.comboBox.count() > 0:
            self.load_user_transactions()

    def init_db(self):
        """ Инициализация подключения к базе данных """
        try:
            self.db = pymysql.connect(host='localhost', user='root', password='', db='Crypto', charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor)
            self.cursor = self.db.cursor()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось подключиться к базе данных: {str(e)}")

    def load_users(self):
        """ Загрузка имен пользователей в comboBox """
        try:
            query = "SELECT id_users, name FROM Users"
            self.cursor.execute(query)
            users = self.cursor.fetchall()
            self.comboBox.clear()
            for user in users:
                self.comboBox.addItem(user['name'], user['id_users'])
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить список пользователей: {str(e)}")

    def load_user_transactions(self):
        """ Загрузка транзакций выбранного пользователя """
        user_id = self.comboBox.currentData()
        if not user_id:
            return

        try:
            query = """
            SELECT ut.*, c.name_coins
            FROM user_transactions ut
            JOIN Coins c ON ut.id_coins = c.id_coin
            WHERE ut.id_users = %s
            """
            self.cursor.execute(query, (user_id,))
            transactions = self.cursor.fetchall()

            print(f"Загружены транзакции для пользователя с ID {user_id}: {transactions}")  # Отладочное сообщение

            self.display_transactions(transactions, self.widget_2, "Просмотр")
            self.display_transactions(transactions, self.widget_3, "Редактирование")
            self.display_transactions(transactions, self.widget_4, "Удаление")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить транзакции: {str(e)}")

    def display_transactions(self, transactions, widget, action):
        """ Отображение транзакций в виджете """
        layout = QVBoxLayout(widget)
        for i in reversed(range(layout.count())):
            widget_to_remove = layout.itemAt(i).widget()
            layout.removeWidget(widget_to_remove)
            widget_to_remove.setParent(None)

        if not transactions:
            no_data_label = QLabel("Нет данных для отображения")
            layout.addWidget(no_data_label)
            widget.setLayout(layout)
            return

        for transaction in transactions:
            trans_widget = QWidget()
            trans_layout = QVBoxLayout()

            label = QLabel(f"Монета: {transaction['name_coins']}, Количество: {transaction['quantity_coins']}, Цена: {transaction['price']}$, ID Портфеля: {transaction['id_portfolio_selection']}, ID Курса: {transaction['id_course']}, ID Пользователя: {transaction['id_users']}")
            trans_layout.addWidget(label)

            if action == "Редактирование":
                edit_button = QPushButton("Редактировать")
                edit_button.clicked.connect(lambda _, t=transaction: self.edit_transaction(t))
                trans_layout.addWidget(edit_button)
            elif action == "Удаление":
                delete_button = QPushButton("Удалить")
                delete_button.clicked.connect(lambda _, t=transaction: self.delete_transaction(t))
                trans_layout.addWidget(delete_button)

            trans_widget.setLayout(trans_layout)
            layout.addWidget(trans_widget)

        widget.setLayout(layout)

    def edit_transaction(self, transaction):
        """ Логика для редактирования транзакции """
        edit_widget = QWidget()
        edit_layout = QVBoxLayout()

        quantity_label = QLabel("Количество:")
        quantity_edit = QLineEdit()
        quantity_edit.setText(str(transaction['quantity_coins']))
        edit_layout.addWidget(quantity_label)
        edit_layout.addWidget(quantity_edit)

        price_label = QLabel("Цена:")
        price_edit = QLineEdit()
        price_edit.setText(str(transaction['price']))
        edit_layout.addWidget(price_label)
        edit_layout.addWidget(price_edit)

        save_button = QPushButton("Сохранить")
        save_button.clicked.connect(lambda _, t=transaction: self.save_edited_transaction(t, quantity_edit.text(), price_edit.text()))
        edit_layout.addWidget(save_button)

        edit_widget.setLayout(edit_layout)
        edit_widget.show()

    def save_edited_transaction(self, transaction, new_quantity, new_price):
        """ Сохранение отредактированной транзакции """
        try:
            query = "UPDATE user_transactions SET quantity_coins = %s, price = %s WHERE id = %s"
            self.cursor.execute(query, (new_quantity, new_price, transaction['id']))
            self.db.commit()
            QMessageBox.information(self, "Успех", "Транзакция успешно обновлена")
            self.load_user_transactions()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить транзакцию: {str(e)}")

    def delete_transaction(self, transaction):
        """ Логика для удаления транзакции """
        try:
            query = "DELETE FROM user_transactions WHERE id = %s"
            self.cursor.execute(query, (transaction['id'],))
            self.db.commit()
            QMessageBox.information(self, "Успех", "Транзакция успешно удалена")
            self.load_user_transactions()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить транзакцию: {str(e)}")

    def save_data(self):
        """ Логика для сохранения данных, если требуется """
        QMessageBox.information(self, "Сохранение", "Данные сохранены")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Admin()
    window.show()
    sys.exit(app.exec())
