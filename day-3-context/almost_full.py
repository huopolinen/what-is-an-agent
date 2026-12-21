"""День 3, дорогой опыт. Окно заполнено почти целиком, три нужных текста лежат в середине чужого кода.

Без --yes ничего не запускает, только предупреждает о цене. Готовый результат – day-3-context/logs/gpt-6.2-sol/almost_full.txt
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import ModelError, ask, client, file, fixed_today, library_code, user

CHARS = 3_500_000  # для gpt-6.2-sol это около 907 тысяч токенов из 922 тысяч возможных

if "--yes" not in sys.argv:
    sys.exit("Этот опыт стоит около 5 долларов (gpt-6.2-sol, цены на 21.12.2026): пять вызовов по 900 тысяч токенов.\n"
             "Готовый результат лежит в day-3-context/logs/gpt-6.2-sol/almost_full.txt\n"
             "Всё равно запустить: python3 day-3-context/almost_full.py --yes")

pile = library_code(CHARS)
half = len(pile) // 2
messages = [user("Файлы проекта, часть 1:\n" + pile[:half]),
            file("context/answer-client.md"), file("context/order-page.md"), fixed_today,
            user("Файлы проекта, часть 2:\n" + pile[half:]), client]

# По очереди, а не разом: первый вызов кладёт текст в кеш, остальные берут его оттуда дешевле
for number in range(1, 6):
    try:
        answer, tokens = ask(messages)
    except ModelError as error:
        sys.exit(f"Модель не ответила: {error}")
    print(f"{number}. Токенов на входе: {tokens}. Ответила:\n{answer}\n", flush=True)
