import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from order_page import OrderPage, Server

page = OrderPage(Server())
assert page.buttons("Рыба") == ["Сформировать заказ"], "до заказа видна кнопка «Сформировать заказ»"
print("проверка прошла")
