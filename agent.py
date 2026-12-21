"""Агент: программа по кругу спрашивает модель, что делать, делает и дописывает результат в список.

Запуск из этой папки: python3 agent.py "задача"
Осторожно: агент запускает код, который написала модель. Пробуйте там, где нет ничего важного.
"""
import json, os, subprocess, sys, urllib.error, urllib.request

for name in ("OPENAI_API_KEY", "MODEL"):
    if not os.environ.get(name):
        sys.exit(f"Не задана переменная {name}. Как её задать, написано в README.md")
if len(sys.argv) != 2:
    sys.exit('Нужна задача в кавычках: python3 agent.py "Почини ..."')


# 1. Модель: текст на входе, текст на выходе. Сама она ничего не помнит и ничего не делает
def llm(messages):
    request = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        json.dumps({"model": os.environ["MODEL"], "messages": messages,
                    "response_format": {"type": "json_object"}}).encode(),
        {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
         "Content-Type": "application/json"})
    try:
        answer = json.load(urllib.request.urlopen(request, timeout=120))
    except OSError as error:  # нет сети, неверный ключ, закончились деньги, слишком длинный список
        details = error.read().decode() if isinstance(error, urllib.error.HTTPError) else ""
        sys.exit(f"Модель не ответила: {error} {details}")
    return answer["choices"][0]["message"]["content"] or ""


# 2. Инструменты: прочитать файл, записать файл, запустить скрипт
HOME = os.path.realpath(".")  # папка, из которой запустили агента

def inside(path):
    full = os.path.realpath(path)
    if os.path.commonpath([HOME, full]) != HOME:
        raise PermissionError("этот путь вне папки агента: " + path)
    return full

def read(path):
    with open(inside(path), encoding="utf-8") as file:
        return file.read()

def write(path, text):
    with open(inside(path), "w", encoding="utf-8") as file:
        file.write(text)
    return "записал " + path

def run(path):
    # скрипт получает только эти две переменные, ключа от модели среди них нет
    env = {name: os.environ[name] for name in ("PATH", "SYSTEMROOT") if name in os.environ}
    done = subprocess.run([sys.executable, "-B", "-X", "utf8", inside(path)], env=env, timeout=60,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace")
    return done.stdout[-8000:] or "скрипт ничего не напечатал"

tools = {"read": read, "write": write, "run": run}


# 3. Что модель знает в начале: правила, названия файлов с контекстом (без содержимого) и задача
rules = read("prompts/agent-rules.txt").strip() + " "
rules += ", ".join(sorted(name for name in os.listdir("context") if name.endswith(".md")))

messages = [{"role": "system", "content": rules},
            {"role": "user", "content": sys.argv[1]}]


# 4. Сам агент: круг, не больше 20 раз
for step in range(1, 21):
    answer = llm(messages)
    messages.append({"role": "assistant", "content": answer})
    try:
        action = json.loads(answer)
        if "done" in action:
            print("\nГОТОВО:", action["done"])
            break
        print(f"{step}. {action['tool']} {action['args'].get('path')}")
        result = tools[action["tool"]](**action["args"])
    except Exception as error:  # кривой JSON, незнакомый инструмент, нет файла: модель увидит это и исправится
        result = f"ошибка: {error!r}. Нужен один JSON из правил, инструменты: {', '.join(tools)}"
    print("   ->", result[:200].replace("\n", " "))
    messages.append({"role": "user", "content": "Результат:\n" + result})
else:  # сюда попадаем, только если за 20 кругов не было «готово»
    sys.exit("\nНЕ ГОТОВО: 20 кругов прошло, а модель не сказала, что закончила. Проверьте, что она успела изменить")
