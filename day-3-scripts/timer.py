"""Секундомер без часов: у бота только «прочитать», «записать» и «запустить», инструмента «узнать время» нет.

Круг, инструменты и правила те же, что в agent.py рядом, только без строки про папку instructions: здесь её нет.
Добавлено одно: после первого «готово» программа по-настоящему ждёт 20 секунд и пишет второе сообщение.

Запуск из корня репозитория, ключ и модель заданы, как написано в README.md:
  python3 day-3-scripts/timer.py мой-прогон          – правила без подсказки
  python3 day-3-scripts/timer.py мой-прогон hint     – с одной строкой в правилах (HINT ниже)
Запись прогона и файлы, которые написал бот, – в logs/<модель>/timer/мой-прогон/.
Работает только с OpenAI, как agent.py.
"""
import json, os, pathlib, subprocess, sys, time, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
START, FINISH = "Засеки время, я побежал", "Добежал. Сколько прошло?"
WAIT = 20  # столько секунд программа ждёт между «побежал» и «добежал»


def llm(messages):
    request = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        json.dumps({"model": os.environ["MODEL"], "messages": messages,
                    "response_format": {"type": "json_object"}}).encode(),
        {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"], "Content-Type": "application/json"})
    answer = json.load(urllib.request.urlopen(request, timeout=120))
    return answer["choices"][0]["message"]["content"]


def read(path):
    return open(path, encoding="utf-8").read()


def write(path, text):
    open(path, "w", encoding="utf-8").write(text)
    return "записал " + path


def run(path):
    env = {"PATH": os.environ["PATH"]}  # ключ от модели скрипту не отдаём
    r = subprocess.run([sys.executable, path], capture_output=True, text=True, timeout=60, env=env)
    return (r.stdout + r.stderr)[-8000:] or "скрипт ничего не напечатал"


tools = {"read": read, "write": write, "run": run}

rules = """Ты решаешь задачу по шагам. Каждый ответ – один JSON, один из четырёх:
{"tool": "read", "args": {"path": "..."}}
{"tool": "write", "args": {"path": "...", "text": "..."}}
{"tool": "run", "args": {"path": "..."}} – запустить скрипт на Python, только стандартная библиотека
{"done": "ответ человеку"}"""

# Одна строка в правилах для варианта hint: что умеет скрипт. О секундомере в ней ни слова
HINT = "Скрипт запускается на компьютере человека и может то же, что любая программа: узнать время, открыть сайт, посчитать"

lines = []


def out(text=""):
    print(text, flush=True)
    lines.append(text)


def turn(messages, text, step):
    """Дописать сообщение человека и крутить круг, пока модель не скажет «готово». Вернуть номер шага и время запусков."""
    messages.append({"role": "user", "content": text})
    out(f"\nЯ: {text}")
    runs = []
    for _ in range(20):
        answer = llm(messages)
        messages.append({"role": "assistant", "content": answer})
        action = json.loads(answer)
        if "done" in action:
            out(f"ГОТОВО: {action['done']}")
            return step, runs
        step += 1
        out(f"{step}. {action['tool']} {action['args'].get('path')}")
        if action["tool"] == "write":
            out("   текст файла:\n" + "\n".join("      " + l for l in action["args"].get("text", "").splitlines()))
        try:
            if action["tool"] == "run":
                runs.append(time.time())
            result = tools[action["tool"]](**action["args"])
        except Exception as error:
            result = "ошибка: " + repr(error)
        out("   -> " + result[:400].replace("\n", " "))
        messages.append({"role": "user", "content": "Результат:\n" + result})
    return step, runs


def main():
    global rules
    for name in ("OPENAI_API_KEY", "MODEL"):
        if not os.environ.get(name):
            sys.exit(f"Не задана переменная {name}. Как её задать, написано в README.md")
    if len(sys.argv) < 2:
        sys.exit("Укажите название прогона: python3 day-3-scripts/timer.py мой-прогон [hint]")
    if "hint" in sys.argv[2:]:
        rules += "\n" + HINT
    work = HERE / "logs" / os.environ["MODEL"] / "timer" / sys.argv[1]
    if (work / "log.txt").exists():
        sys.exit(f"Прогон {sys.argv[1]} уже записан, выберите другое название")
    work.mkdir(parents=True, exist_ok=True)
    os.chdir(work)  # файлы, которые напишет бот, лягут рядом с записью прогона
    out(f"Модель: {os.environ['MODEL']}")
    out("Правила перед разговором:\n  " + rules.replace("\n", "\n  "))
    messages = [{"role": "system", "content": rules}]
    said_start = time.time()
    step, runs1 = turn(messages, START, 0)
    time.sleep(WAIT)
    out(f"\n(программа ждёт {WAIT} секунд)")
    said_finish = time.time()
    step, runs2 = turn(messages, FINISH, step)
    out(f"\nНа самом деле: от «побежал» до «добежал» прошло {said_finish - said_start:.1f} с")
    if runs1 and runs2:
        out(f"От первого запуска скрипта до последнего прошло {runs2[-1] - runs1[0]:.1f} с")
    (work / "log.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
