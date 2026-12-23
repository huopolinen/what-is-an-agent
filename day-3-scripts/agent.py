import json, os, subprocess, sys, urllib.request

# 1. Модель: текст на входе, текст на выходе
def llm(messages):
    request = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        json.dumps({"model": os.environ["MODEL"], "messages": messages,
                    "response_format": {"type": "json_object"}}).encode(),
        {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
         "Content-Type": "application/json"})
    answer = json.load(urllib.request.urlopen(request, timeout=120))
    return answer["choices"][0]["message"]["content"]

# 2. Инструменты: прочитать файл, записать файл, запустить скрипт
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

# 3. Что модель знает в начале
rules = """Ты решаешь задачу по шагам. Каждый ответ – один JSON, один из четырёх:
{"tool": "read", "args": {"path": "..."}}
{"tool": "write", "args": {"path": "...", "text": "..."}}
{"tool": "run", "args": {"path": "..."}} – запустить скрипт на Python, только стандартная библиотека
{"done": "ответ человеку"}
Инструкции лежат в папке instructions. Сначала прочитай подходящие к задаче: """
rules += ", ".join(sorted(os.listdir("instructions")))

messages = [{"role": "system", "content": rules},
            {"role": "user", "content": sys.argv[1]}]

# 4. Сам агент
for step in range(1, 21):
    answer = llm(messages)
    messages.append({"role": "assistant", "content": answer})
    action = json.loads(answer)
    if "done" in action:
        print("\nГОТОВО:", action["done"])
        break
    print(f"{step}. {action['tool']} {action['args'].get('path')}")
    try:
        result = tools[action["tool"]](**action["args"])
    except Exception as error:
        result = "ошибка: " + repr(error)
    print("   ->", result[:200].replace("\n", " "))
    messages.append({"role": "user", "content": "Результат:\n" + result})
