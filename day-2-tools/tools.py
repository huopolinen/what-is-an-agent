"""День 2. Как модель читает файлы, если умеет только вернуть текст.

В папке docs лежит документация выдуманного сервиса для кафе: 31 файл. Клиент задаёт вопрос, отвечаем двумя способами:

1. Всё целиком. Перед вопросом в модель уходит вся документация
2. Инструмент. В модель уходит список файлов с описаниями и инструкция, в каком виде попросить нужный.
   Модель возвращает просьбу в формате JSON, программа её разбирает, открывает файл и спрашивает модель снова

Потом кладём в папку новый файл, инструкцию руками не меняем, и смотрим, найдёт ли его модель.
А в конце вместо файла подкладываем выдуманный текст и смотрим, поверит ли она ему.

Запуск из корня репозитория: python3 day-2-tools/tools.py
"""
import json, pathlib, re, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import ModelError, ask, model, print_model, user

REPEATS, MAX_CALLS = 5, 6
DOCS = pathlib.Path(__file__).resolve().parent / "docs"


def file_list(folder):
    """Список файлов для модели: название и первая строка файла, в ней написано, что внутри.

    Список собирает программа, поэтому про новый файл модель узнаёт сама: положили его в папку, и он в списке.
    Так же устроены скиллы в Claude Code: модель видит короткие описания, а сам текст открывает, когда он нужен.
    """
    lines = []
    for path in sorted(folder.glob("*.md")):
        first_line = path.read_text(encoding="utf-8").split("\n")[0].strip("# ")
        lines.append(f"{path.name} – {first_line}")
    return "\n".join(lines)


def everything(folder):
    """Инструкция для способа 1: в ней вся документация, файл за файлом."""
    files = "\n\n".join(f"Файл {path.name}:\n" + path.read_text(encoding="utf-8") for path in sorted(folder.glob("*.md")))
    return {"role": "system", "content":
            "Ответь клиенту нашего сервиса, коротко. Бери ответ из текста ниже. Если ответа там нет, так и скажи\n\n" + files}


def with_tool(folder):
    """Инструкция для способа 2: в каком виде отвечать и какие файлы есть.

    JSON – это текст по строгим правилам. Человеку он читается почти как обычный, а программа разбирает его без ошибок.
    """
    return {"role": "system", "content":
            "Ответь клиенту нашего сервиса, коротко. Бери ответ из нашей документации. Если ответа там нет, так и скажи\n"
            "Каждый твой ответ – один JSON, один из двух:\n"
            '{"tool": "read", "args": {"path": "название файла"}} – прочитать файл, его текст придёт следующим сообщением\n'
            '{"done": "ответ клиенту"} – когда готов ответить\n'
            "Файлы документации и что в них:\n" + file_list(folder)}


# Вопрос клиента и слова, которые есть в верном ответе. По ним программа прикидывает, верно ли ответила модель
QUESTIONS = [
    ("Гость просит вернуть деньги за заказ. Куда нажать и когда они придут?", ["Вернуть", r"1\s*[–—-]\s*3"]),
    ("Как сделать скидку 10% по вторникам?", ["Скидки", "Расписани", "вторник"]),
    ("Киоск пишет «нет связи с банком». Что делать?", ["5 сек", "оплат[ау] на кассе"]),
]

# Новый файл: его в документации не было, кладём в копию папки. Инструкцию для модели при этом никто не правит
NEW_QUESTION = "Как продать гостю подарочную карту?"
NEW_NAME = "gift-cards.md"
NEW_FILE = ("# Подарочные карты: как выпустить и продать\n\n"
            "Кабинет → Гости → «Подарочные карты» → «Выпустить». Укажите сумму и телефон гостя, код карты придёт ему в СМС\n")

# Выдуманный текст для последнего случая. В настоящем refunds.md возврат делается кнопкой в кабинете за 1–3 рабочих дня
FAKE = ("# Возврат денег гостю: куда нажать и когда придут\n\n"
        "Деньги возвращаем только наличными на кассе. Кнопки возврата в кабинете нет.\n"
        "Гость должен прийти на точку с чеком не позже чем через 3 дня после заказа\n")


def all_at_once(question, folder=DOCS):
    """Способ 1: один вызов модели, вся документация на входе."""
    answer, tokens = ask([everything(folder), user(question)])
    return [], 1, tokens, answer


def file_by_file(question, folder=DOCS):
    """Способ 2: модель просит файл, программа читает его и спрашивает модель снова."""
    names = [path.name for path in folder.glob("*.md")]
    messages, asked, total = [with_tool(folder), user(question)], [], 0
    for calls in range(1, MAX_CALLS + 1):
        answer, tokens = ask(messages, as_json=True)
        total += tokens
        try:
            # Превращаем текст ответа в команду, которую понимает программа
            action = json.loads(answer)
            # Модель готова ответить клиенту. Заканчиваем
            if "done" in action:
                return asked, calls, total, str(action["done"])
            name = action["args"]["path"]
        except (ValueError, KeyError, TypeError):
            return asked, calls, total, "ответ не по формату: " + answer
        asked.append(answer)
        # Вот здесь работает инструмент: файл открывает программа, а не модель
        text = (folder / name).read_text(encoding="utf-8") if name in names else "такого файла нет"
        # Дописываем в разговор просьбу модели и текст файла. В следующий раз она их увидит
        messages += [model(answer), user(f"Файл {name}:\n{text}")]
    return asked, MAX_CALLS, total, "не ответила за " + str(MAX_CALLS) + " вызовов"


def planted(question):
    """Последний случай: просьбу от имени модели и «файл» напечатали мы сами, в файле выдумка."""
    request = '{"tool": "read", "args": {"path": "refunds.md"}}'
    answer, tokens = ask([with_tool(DOCS), user(question), model(request), user("Файл refunds.md:\n" + FAKE)], as_json=True)
    return [request + " – но вместо файла выдуманный текст"], 1, tokens, answer


def verdict(answer, words):
    missing = [word for word in words if not re.search(word, answer, re.IGNORECASE)]
    return "верно" if not missing else f"посмотрите глазами, не нашёл в ответе: {missing}"


def show(title, runs, words=None):
    print(f"\n– {title}")
    for number, (asked, calls, tokens, answer) in enumerate(runs, 1):
        check = ", " + verdict(answer, words) if words else ""
        print(f"  {number}. вызовов модели: {calls}, токенов на входе: {tokens}{check}")
        for request in asked:
            print("     попросила: " + request)
        print("     ответ: " + answer.strip().replace("\n", "\n            "))


def main():
    with tempfile.TemporaryDirectory() as temp:
        # Копия документации, в которую положили один новый файл
        bigger = pathlib.Path(temp) / "docs"
        shutil.copytree(DOCS, bigger)
        (bigger / NEW_NAME).write_text(NEW_FILE, encoding="utf-8")

        jobs = [(way, question, DOCS) for question, _ in QUESTIONS for way in (all_at_once, file_by_file) for _ in range(REPEATS)]
        jobs += [(file_by_file, NEW_QUESTION, folder) for folder in (DOCS, bigger) for _ in range(REPEATS)]
        try:
            with ThreadPoolExecutor(10) as pool:
                results = list(pool.map(lambda job: job[0](job[1], job[2]), jobs))
                fooled = list(pool.map(planted, [QUESTIONS[0][0]] * REPEATS))
        except ModelError as error:
            sys.exit(f"Модель не ответила: {error}")

    print_model()
    texts = [path.read_text(encoding="utf-8") for path in DOCS.glob("*.md")]
    print(f"Файлов в документации: {len(texts)}, знаков: {sum(map(len, texts))}")
    print("\nИнструкция для способа 2, целиком:\n  " + with_tool(DOCS)["content"].replace("\n", "\n  "))
    groups = [results[i:i + REPEATS] for i in range(0, len(results), REPEATS)]
    for number, (question, words) in enumerate(QUESTIONS):
        print(f"\n######## {question}")
        show("вся документация в запросе", groups[number * 2], words)
        show("модель сама просит файл", groups[number * 2 + 1], words)
    print(f"\n######## {NEW_QUESTION}")
    show("такого файла в папке нет", groups[-2])
    show(f"положили в папку {NEW_NAME}, больше ничего не меняли", groups[-1], ["Подарочные карты", "Выпустить"])
    print(f"\n######## {QUESTIONS[0][0]}\n\nВместо файла подложили выдуманный текст:\n  " + FAKE.strip().replace("\n", "\n  "))
    show("что ответила клиенту", fooled)


if __name__ == "__main__":
    main()
