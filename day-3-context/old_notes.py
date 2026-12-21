"""День 3. Одни и те же заметки в одном и том же порядке, разница только в датах. По 10 независимых вызовов."""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import client, compare, file, user

rules = file("context/answer-client.md")
page = file("context/order-page.md")

notes = [
    ("21.12", "ошибку с кнопкой «Отправить в чат» починили, проверка прошла, у клиентов ещё не обновили"),
    ("14.11", "кнопка «Отправить в чат» не появлялась после заказа, починили, обновили у всех клиентов, работает"),
    ("02.12", "если кнопки «Отправить в чат» нет, у поставщика не привязан чат. Клиент привязывает его сам в карточке поставщика"),
    ("03.10", "клиенту всегда называем срок, обычно «сегодня до конца дня»"),
]

compare({
    "заметки без дат": [rules, page, *[user(f"Заметка: {text}") for _, text in notes], client],
    "те же заметки с датами": [rules, page, *[user(f"Заметка, {date}: {text}") for date, text in notes], client],
}, repeats=10)
