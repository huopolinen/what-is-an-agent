"""День 1. Что модель знает сама и что добавляют правила. По 3 независимых вызова.

Код корзины и клиент «Ромашка» выдуманы.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import compare, user

code = '''def cart_total(items, client):
    total = sum(item["price"] * item["count"] for item in items)
    if client == "Ромашка":
        total = total * 0.9
    return total


def receipt_total(items, client):
    total = sum(item["price"] * item["count"] for item in items)
    if client == "Ромашка":
        total = total * 0.9
    return round(total)
'''
review = user("Оцени качество этого кода. Назови главное, что исправить, в 3–4 строках.\n\n" + code)
rules = user("""Как мы проверяем код:
- Данные клиентов живут в базе, не в коде. Имя клиента, скидка или цена в коде – ошибка, исправляем первой
- Одно правило считается в одном месте. Нашёл копию – назови обе функции и скажи, какую оставить
- Ответ: сначала «пропускаем» или «не пропускаем», потом причины""")

compare({
    "знает сама: наука": [user("Кто открыл пенициллин и в каком году? Одной строкой")],
    "знает сама: искусство": [user("Кто написал «Звёздную ночь» и где она висит? Одной строкой")],
    "не может знать: наше": [user("Какая скидка у нашего клиента «Ромашка»? Одной строкой")],
    "код, без наших правил": [review],
    "код, с нашими правилами": [rules, review],
}, repeats=3)
