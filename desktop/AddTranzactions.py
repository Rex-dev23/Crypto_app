import sys
import requests
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox
from PyQt5.QtCore import Qt
from PyQt5.uic import loadUi
import pymysql

class AddTranzactions(QMainWindow):
    def __init__(self):
        super(AddTranzactions, self).__init__()
        loadUi("../ui_forms/AddTranzaction.ui", self)
        self.comboBox.activated[str].connect(self.update_price)
        self.pushButton.clicked.connect(self.save_data)
        self.radioButtonBuy.toggled.connect(self.update_operation_type)
        self.radioButtonSell.toggled.connect(self.update_operation_type)
        self.operation_type = 'buy'
        self.load_coins()

    def load_coins(self):
        """ Загрузка списка монет с CoinMarketCap """
        api_url = 'https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=30&page=1'
        response = requests.get(api_url)
        if response.status_code == 200:
            coins = response.json()
            for coin in coins:
                self.comboBox.addItem(coin['name'], coin['id'])
        else:
            QMessageBox.warning(self, "Ошибка", "Не удалось загрузить список монет")

    def update_price(self, text):
        """ Обновление цены в lineEdit """
        coin_id = self.comboBox.currentData()
        price_url = f'https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd'
        response = requests.get(price_url)
        if response.status_code == 200:
            price_data = response.json()
            price = price_data.get(coin_id, {}).get('usd', 'Недоступно')
            self.lineEdit.setText(str(price))
        else:
            self.lineEdit.setText("Ошибка загрузки цены")

    def update_operation_type(self):
        """ Обновление типа операции """
        if self.radioButtonBuy.isChecked():
            self.operation_type = 'buy'
        elif self.radioButtonSell.isChecked():
            self.operation_type = 'sell'

    def save_data(self):
        """ Сохранение данных транзакции и обновление баланса пользователя """
        coin_name = self.comboBox.currentText().strip()
        try:
            price = float(self.lineEdit.text())
            quantity = float(self.lineEdit_2.text())
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", f"Некорректные данные: {e}")
            return

        user_id = 1  # ID пользователя, предполагается, что вы знаете, как его получить
        total_cost = price * quantity

        try:
            connection = pymysql.connect(host='localhost', user='root', password='', db='Crypto',
                                         charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor)
            with connection.cursor() as cursor:
                # Получаем id_coin и id_course по имени монеты
                sql_get_coin_details = "SELECT id_coin, id_course FROM Coins WHERE name_coins = %s"
                cursor.execute(sql_get_coin_details, (coin_name,))
                result = cursor.fetchone()
                if not result:
                    QMessageBox.critical(self, "Ошибка", "Монета не найдена в базе данных")
                    return
                coin_id, course_id = result['id_coin'], result['id_course']  # Получаем id_coin и id_course

                # Сохраняем новую цену в таблицу coin_prices
                sql_insert_price = "INSERT INTO coin_prices (id_coin, price) VALUES (%s, %s)"
                cursor.execute(sql_insert_price, (coin_id, price))

                # Проверяем, существует ли уже запись для данной монеты у пользователя
                sql_check_existing_transaction = "SELECT quantity_coins FROM user_transactions WHERE id_coins = %s AND id_users = %s"
                cursor.execute(sql_check_existing_transaction, (coin_id, user_id))
                existing_transaction = cursor.fetchone()

                if existing_transaction:
                    if self.operation_type == 'buy':
                        # Обновляем количество монет, если запись существует и тип операции покупка
                        new_quantity = existing_transaction['quantity_coins'] + quantity
                    else:
                        # Обновляем количество монет, если запись существует и тип операции продажа
                        new_quantity = existing_transaction['quantity_coins'] - quantity
                        if new_quantity < 0:
                            QMessageBox.critical(self, "Ошибка", "Недостаточно монет для продажи")
                            return

                    sql_update_transaction = "UPDATE user_transactions SET quantity_coins = %s WHERE id_coins = %s AND id_users = %s"
                    cursor.execute(sql_update_transaction, (new_quantity, coin_id, user_id))
                else:
                    if self.operation_type == 'sell':
                        QMessageBox.critical(self, "Ошибка", "Невозможно продать монеты, которых нет в наличии")
                        return
                    # Создаем новую запись, если записи не существует и тип операции покупка
                    sql_insert_transaction = "INSERT INTO user_transactions (id_coins, quantity_coins, price, id_course, id_users) VALUES (%s, %s, %s, %s, %s)"
                    cursor.execute(sql_insert_transaction, (coin_id, quantity, price, course_id, user_id))

                # Обновляем баланс пользователя
                if self.operation_type == 'buy':
                    sql_update_balance = "UPDATE Wallet_users SET balance = balance - %s WHERE id_users = %s"
                else:
                    sql_update_balance = "UPDATE Wallet_users SET balance = balance + %s WHERE id_users = %s"
                cursor.execute(sql_update_balance, (total_cost, user_id))

                # Обновляем среднюю цену (AVG) в таблице Course
                sql_update_avg = """
                UPDATE Course SET AVG = (
                    SELECT AVG(price) FROM coin_prices WHERE id_coin = %s
                ) WHERE id_course = %s
                """
                cursor.execute(sql_update_avg, (coin_id, course_id))

                # Получаем обновленное среднее значение (AVG)
                sql_get_avg = "SELECT AVG FROM Course WHERE id_course = %s"
                cursor.execute(sql_get_avg, (course_id,))
                avg_result = cursor.fetchone()
                avg_price = avg_result['AVG']

                # Рассчитываем прибыль и убыток
                profit = 0
                loss = 0
                if price > avg_price:
                    profit = (price - avg_price) * quantity
                elif price < avg_price:
                    loss = (avg_price - price) * quantity

                # Обновляем прибыль и убыток в таблице Course
                sql_update_profit_loss = "UPDATE Course SET profit = %s, loss = %s WHERE id_course = %s"
                cursor.execute(sql_update_profit_loss, (profit, loss, course_id))

            connection.commit()
            QMessageBox.information(self, "Успешно", "Транзакция сохранена и баланс обновлен!")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка при сохранении данных: {e}")
        finally:
            connection.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AddTranzactions()
    window.show()
    sys.exit(app.exec())
