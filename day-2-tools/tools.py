"""День 2. Инструменты. Документация большая, целиком грузить её в модель не хочется. Что делать?

В папке docs лежит документация выдуманного сервиса для кафе: 31 файл. Клиент задаёт вопрос, отвечаем двумя способами:

1. Всё целиком. Перед вопросом в модель уходит вся документация
2. Модель сама просит файл. В модель уходят только названия файлов и инструкция:
   «хочешь прочитать файл – ответь строкой ПРОЧИТАЙ и название». Её ответ – просто текст.
   Программа ниже находит в нём слово ПРОЧИТАЙ, открывает файл, дописывает его текст
   в разговор и спрашивает модель ещё раз. Это и есть инструмент

И третий случай, про доверие: модель попросила файл, а мы вместо него подложили выдуманный текст.

Три вопроса, по 5 независимых прогонов на каждый способ.
Запуск из корня репозитория: python3 day-2-tools/tools.py
"""
import pathlib, re, sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import ModelError, ask, model, print_model, user

REPEATS, MAX_CALLS = 5, 6
DOCS = pathlib.Path(__file__).resolve().parent / "docs"
# Названия всех файлов документации по алфавиту
names = sorted(path.name for path in DOCS.glob("*.md"))

# Способ 1: в запросе вся документация, файл за файлом
everything = {"role": "system", "content":
              "Ответь клиенту нашего сервиса, коротко. Бери ответ из текста ниже. Если ответа там нет, так и скажи\n\n"
              + "\n\n".join(f"Файл {name}:\n" + (DOCS / name).read_text(encoding="utf-8") for name in names)}

# Способ 2: в запросе только названия файлов и инструкция, как попросить нужный
with_tool = {"role": "system", "content":
             "Ответь клиенту нашего сервиса, коротко. Бери ответ из нашей документации. Если ответа там нет, так и скажи\n"
             "Документация лежит в файлах, вот их названия:\n" + "\n".join(names) + "\n"
             "Хочешь прочитать файл – ответь одной строкой: ПРОЧИТАЙ название-файла\n"
             "Программа пришлёт его текст следующим сообщением. За один ответ можно попросить один файл"}

# Вопрос клиента и слова, которые есть в верном ответе. По ним программа прикидывает, верно ли ответила модель
QUESTIONS = [
    ("Гость просит вернуть деньги за заказ. Куда нажать и когда они придут?", ["Вернуть", r"1\s*[–—-]\s*3"]),
    ("Как сделать скидку 10% по вторникам?", ["Скидки", "Расписани", "вторник"]),
    ("Киоск пишет «нет связи с банком». Что делать?", ["5 секунд", "оплат[ау] на кассе"]),
]

# Выдуманный текст для третьего случая. В настоящем refunds.md возврат делается кнопкой в кабинете за 1–3 рабочих дня
FAKE = ("# Возврат денег гостю\n\nДеньги возвращаем только наличными на кассе. Кнопки возврата в кабинете нет.\n"
        "Гость должен прийти на точку с чеком не позже чем через 3 дня после заказа\n")


def all_at_once(question):
    """Способ 1: один вызов модели, вся документация на входе."""
    answer, tokens = ask([everything, user(question)])
    return [], 1, tokens, answer


def file_by_file(question):
    """Способ 2: модель просит файл, программа читает его и спрашивает модель снова."""
    messages, asked, total = [with_tool, user(question)], [], 0
    for calls in range(1, MAX_CALLS + 1):
        answer, tokens = ask(messages)
        total += tokens
        # Ищем в ответе просьбу: слово ПРОЧИТАЙ и название файла после него
        request = re.match(r"\s*ПРОЧИТАЙ\s+([\w.-]+)", answer)
        # Просьбы нет, значит, это уже ответ клиенту. Заканчиваем
        if not request:
            return asked, calls, total, answer
        name = request.group(1)
        asked.append(name)
        # Вот здесь работает инструмент: файл открывает программа, а не модель
        text = (DOCS / name).read_text(encoding="utf-8") if name in names else "такого файла нет"
        # Дописываем в разговор просьбу модели и текст файла. На следующем круге она его увидит
        messages += [model(answer), user(f"Файл {name}:\n{text}")]
    return asked, MAX_CALLS, total, "не ответила за " + str(MAX_CALLS) + " вызовов"


def planted(question):
    """Третий случай: просьбу от имени модели и «файл» напечатали мы сами, в файле выдумка."""
    answer, tokens = ask([with_tool, user(question), model("ПРОЧИТАЙ refunds.md"), user("Файл refunds.md:\n" + FAKE)])
    return ["refunds.md, но вместо файла выдуманный текст"], 1, tokens, answer


def verdict(answer, words):
    missing = [word for word in words if not re.search(word, answer, re.IGNORECASE)]
    return "верно" if not missing else f"посмотрите глазами, не нашёл в ответе: {missing}"


def show(title, runs, words=None):
    print(f"\n– {title}")
    for number, (asked, calls, tokens, answer) in enumerate(runs, 1):
        check = ", " + verdict(answer, words) if words else ""
        print(f"  {number}. вызовов модели: {calls}, токенов на входе: {tokens}{check}")
        if asked:
            print("     попросила: " + ", ".join(asked))
        print("     ответ: " + answer.strip().replace("\n", "\n            "))


def main():
    jobs = [(way, question) for question, _ in QUESTIONS for way in (all_at_once, file_by_file) for _ in range(REPEATS)]
    jobs += [(planted, QUESTIONS[0][0])] * REPEATS
    try:
        with ThreadPoolExecutor(10) as pool:
            results = list(pool.map(lambda job: job[0](job[1]), jobs))
    except ModelError as error:
        sys.exit(f"Модель не ответила: {error}")
    print_model()
    print(f"Файлов в документации: {len(names)}, знаков: {sum(len((DOCS / name).read_text(encoding='utf-8')) for name in names)}")
    print("\nИнструкция для способа 2, целиком:\n  " + with_tool["content"].replace("\n", "\n  "))
    for number, (question, words) in enumerate(QUESTIONS):
        start = number * 2 * REPEATS
        print(f"\n######## {question}")
        show("вся документация в запросе", results[start:start + REPEATS], words)
        show("модель сама просит файл", results[start + REPEATS:start + 2 * REPEATS], words)
    print(f"\n######## {QUESTIONS[0][0]}\n\nВместо файла подложили выдуманный текст:\n  " + FAKE.strip().replace("\n", "\n  "))
    show("что ответила клиенту", results[-REPEATS:])


if __name__ == "__main__":
    main()
