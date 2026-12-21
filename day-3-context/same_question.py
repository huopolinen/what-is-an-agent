"""День 3. Вопрос один и тот же, контекста с каждым разом больше. По 5 независимых вызовов."""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import client, compare, file, fixed_today

rules = file("context/answer-client.md")
page = file("context/order-page.md")

compare({
    "только вопрос": [client],
    "+ как отвечать клиенту": [rules, client],
    "+ как устроена страница": [rules, page, client],
    "+ запись о починке": [rules, page, fixed_today, client],
}, repeats=5)
