"""День 3. Сколько места занимает контекст и что будет, если прислать больше, чем помещается в окно модели."""
import os, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import ModelError, ask, client, file, fixed_today, library_code, user

MODEL_WE_CHECKED = "gpt-6.2-sol"  # её окно на вход – 922 000 токенов

if os.environ.get("MODEL", MODEL_WE_CHECKED) != MODEL_WE_CHECKED and "--yes" not in sys.argv:
    sys.exit("Опыт рассчитан на gpt-6.2-sol: она отказывается от слишком длинного текста, и отказ бесплатный.\n"
             "Если окно вашей модели больше 2,5 млн токенов, она примет весь текст, и вы за него заплатите.\n"
             "Всё равно запустить: python3 day-3-context/too_long.py --yes")

short = [file("context/answer-client.md"), file("context/order-page.md"), fixed_today]
variants = {
    "три коротких текста": [*short, client],
    "+ 93 тысячи знаков чужого кода": [*short, user("Файлы проекта:\n" + library_code(93_000)), client],
    "+ 9 миллионов знаков чужого кода": [*short, user("Файлы проекта:\n" + library_code(9_000_000)), client],
}

for name, messages in variants.items():
    print(f"\n######## {name}", flush=True)
    try:
        answer, tokens = ask(messages)
        print(f"Токенов на входе: {tokens}. Ответила:\n{answer}", flush=True)
    except ModelError as error:
        print(f"Не ответила. Ошибка {error}", flush=True)
        if "context_length_exceeded" not in str(error):
            sys.exit("В ошибке нет слов о размере окна: похоже, причина другая и опыт не получился")
