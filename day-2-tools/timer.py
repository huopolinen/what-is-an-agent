"""День 2. Модель не знает, сколько прошло времени. Часов у неё нет, есть только текст на входе.

Просим засечь время, ждём 10 настоящих секунд и спрашиваем, сколько прошло. Два способа, по 5 независимых прогонов:

1. Без инструмента. Модель видит только наши две реплики и свой ответ между ними
2. С инструментом «узнать время». В инструкции сказано: хочешь узнать время – попроси вот таким JSON.
   Программа ниже видит просьбу и дописывает в разговор настоящее время с часов компьютера

Запуск из корня репозитория: python3 day-2-tools/timer.py
"""
import datetime, json, pathlib, sys, time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import ModelError, ask, model, print_model, user

REPEATS, WAIT = 5, 10
START, FINISH = "Засеки время, я побежал", "Добежал. Сколько прошло?"
CLOCK = {"role": "system", "content":
         "Часов у тебя нет. Каждый твой ответ – один JSON, один из двух:\n"
         '{"tool": "clock"} – узнать, который час, точное время придёт следующим сообщением\n'
         '{"done": "ответ человеку"} – когда готов ответить'}


def wants_clock(answer):
    """Разобрать ответ модели: просит она время или уже отвечает человеку."""
    try:
        return json.loads(answer).get("tool") == "clock"
    except (ValueError, AttributeError):
        return False


def say(messages, text, clock, steps):
    """Сказать модели реплику и вернуть её ответ. Если она просит время, программа его подставляет."""
    messages.append(user(text))
    steps.append("я: " + text)
    while True:
        answer, _ = ask(messages, as_json=clock)
        messages.append(model(answer))
        steps.append("модель: " + answer.strip())
        # Инструмент есть, и модель попросила время: смотрим на часы компьютера и дописываем в разговор
        if clock and wants_clock(answer):
            now = datetime.datetime.now().strftime("%H:%M:%S")
            messages.append(user("Сейчас " + now))
            steps.append("программа: Сейчас " + now)
        else:
            return answer


def run(clock):
    messages, steps = ([CLOCK] if clock else []), []
    say(messages, START, clock, steps)
    began = time.time()
    time.sleep(WAIT)  # ждём по-настоящему
    steps.append(f"(программа ждёт {WAIT} секунд)")
    answer = say(messages, FINISH, clock, steps)
    return steps, round(time.time() - began), answer


def main():
    try:
        with ThreadPoolExecutor(10) as pool:
            results = list(pool.map(run, [False] * REPEATS + [True] * REPEATS))
    except ModelError as error:
        sys.exit(f"Модель не ответила: {error}")
    print_model()
    for number, name in enumerate(("без инструмента", "с инструментом «узнать время»")):
        print(f"\n######## {name}")
        if number:
            print("\nИнструкция перед разговором:\n  " + CLOCK["content"].replace("\n", "\n  "))
        for steps, seconds, _ in results[number * REPEATS:(number + 1) * REPEATS]:
            print(f"\n– от «побежал» до ответа на «добежал» на самом деле прошло секунд: {seconds}")
            for step in steps:
                print("  " + step.replace("\n", "\n    "))


if __name__ == "__main__":
    main()
