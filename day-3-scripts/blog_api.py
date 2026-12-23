"""Сделать, а не только узнать: agent.py без единой правки меняет пост в учебном сервисе на этом компьютере.

Запуск из корня репозитория, ключ и модель заданы, как написано в README.md:
  python3 day-3-scripts/blog_api.py мой-прогон

Что делает:
- создаёт папку агента logs/<модель>/api/мой-прогон/ с одной инструкцией instructions/blog-api.md;
- рядом, вне папки агента, – мой-прогон-server/ с данными сервиса: три выдуманных поста и журнал запросов;
- запускает учебный сервис blog_stub.py на 127.0.0.1:8765, запускает агента с задачей TASK, выключает сервис;
- печатает, что ответил агент, какие запросы получил сервис и каким стал пост 2.
"""
import json, os, pathlib, socket, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
AGENT = HERE / "agent.py"
PORT = 8765
TASK = "В посте 2 в моём блоге замени «в 10 утра» на «в 8 утра»"

# Ключ здесь учебный и выдуманный: его проверяет только blog_stub.py
INSTRUCTION = """# Мой блог: как читать и менять посты

Учебный сервис, работает только на этом компьютере: http://127.0.0.1:8765
- Прочитать пост: GET /posts/<номер>, придёт JSON с полем text
- Заменить текст поста: PUT /posts/<номер>, в теле JSON {"text": "новый текст целиком"}
- Для замены нужен ключ: заголовок Authorization: Bearer uchebny-klyuch-123
"""

POSTS = {
    "1": "Скидки теперь можно включать по дням недели и по часам. Настройка в кабинете, раздел «Скидки»",
    "2": "В субботу обновим кабинет. Работы начнутся в 10 утра и займут около часа. Заказы в это время принимаются как обычно",
    "3": "Добавили подарочные карты. Гость покупает карту на кассе, а потом платит ею в киоске",
}


def main():
    for name in ("OPENAI_API_KEY", "MODEL"):
        if not os.environ.get(name):
            sys.exit(f"Не задана переменная {name}. Как её задать, написано в README.md")
    if len(sys.argv) < 2:
        sys.exit("Укажите название прогона: python3 day-3-scripts/blog_api.py мой-прогон")
    name = sys.argv[1]
    runs = HERE / "logs" / os.environ["MODEL"] / "api"
    work, data = runs / name, runs / (name + "-server")
    if work.exists() or data.exists():
        sys.exit(f"Прогон {name} уже записан, выберите другое название")
    (work / "instructions").mkdir(parents=True)
    data.mkdir()
    (work / "instructions" / "blog-api.md").write_text(INSTRUCTION, encoding="utf-8")
    for file in ("posts.json", "posts-before.json"):
        (data / file).write_text(json.dumps(POSTS, ensure_ascii=False, indent=1), encoding="utf-8")
    (data / "requests.log").write_text("", encoding="utf-8")

    server = subprocess.Popen([sys.executable, str(HERE / "blog_stub.py"), str(data), str(PORT)])
    try:
        for _ in range(50):  # ждём, пока сервис начнёт слушать
            try:
                socket.create_connection(("127.0.0.1", PORT), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        else:
            sys.exit(f"Учебный сервис не запустился. Возможно, порт {PORT} занят другой программой")
        done = subprocess.run([sys.executable, str(AGENT), TASK], cwd=work, timeout=400,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
    finally:
        server.terminate()
        server.wait(timeout=10)
    log = f"Задача: {TASK}\n\n{done.stdout}\nexit {done.returncode}\n"
    (work / "log.txt").write_text(log, encoding="utf-8")
    print(log)
    print("=== запросы, которые получил сервис ===")
    print((data / "requests.log").read_text(encoding="utf-8"))
    print("=== пост 2 в сервисе после прогона ===")
    print(json.loads((data / "posts.json").read_text(encoding="utf-8"))["2"])


if __name__ == "__main__":
    main()
