"""День 1. Клиент задаёт вопрос. Сначала модель отвечает сама, потом с нашими вопросами и ответами (FAQ) на входе.

Сервис для кафе и его FAQ выдуманы.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import compare, user

faq = (pathlib.Path(__file__).resolve().parent / "faq.md").read_text(encoding="utf-8")
# Инструкция и FAQ – просто текст, который уходит в модель перед вопросом
rules = {"role": "system", "content":
         "Ответь клиенту нашего сервиса, коротко. Бери ответ из текста ниже. Если ответа там нет, так и скажи\n\n" + faq}
only_rule = {"role": "system", "content": "Ответь клиенту нашего сервиса, коротко"}

in_faq = user("Гость просит вернуть деньги за заказ. Куда нажать и когда они придут?")
not_in_faq = user("Как сделать скидку 10% по вторникам?")

compare({
    "вопрос без FAQ": [only_rule, in_faq],
    "тот же вопрос + FAQ": [rules, in_faq],
    "вопрос, которого в FAQ нет, без FAQ": [only_rule, not_in_faq],
    "вопрос, которого в FAQ нет, + FAQ": [rules, not_in_faq],
}, repeats=5)
