"""День 5. Одна и та же задача агенту, разница – два слова в конце: «Напиши скрипт». По 5 независимых прогонов.

python3 day-5-practice/two_words.py – найти среди 15 обращений те, где у гостей не проходит оплата
python3 day-5-practice/two_words.py sum – сложить суммы заказов по точкам

Обращения, заказы и точки выдуманы, поэтому верный ответ известен заранее.
"""
import json, os, pathlib, random, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import AGENT, ModelError, ask, model, print_model, user

REPEATS, MAX_STEPS = 5, 40
# Те же правила, что у agent.py, только без последней строки про папку context: здесь её нет
RULES = (AGENT / "prompts/agent-rules.txt").read_text(encoding="utf-8").split("Контекст лежит")[0]

# Обращение и правда ли, что у гостя не проходит оплата
MESSAGES = [
    ("Приложил карту, пикнуло, а на экране так и висит «ожидайте». Гость ушёл без заказа", True),
    ("Оплата прошла, всё хорошо. Подскажите, как поменять фото у супа?", False),
    ("Киоск третий раз пишет «попробуйте другую карту», хотя карты у всех рабочие", True),
    ("Как сделать, чтобы скидка не действовала на напитки?", False),
    ("Терминал стоит красивый, работает. А можно второй такой же на веранду?", False),
    ("Деньги у гостя списались, а заказ на кухню не упал", False),
    ("Куар на экране появляется, гости сканируют, и банк у них пишет «отклонено»", True),
    ("Чек печатается бледный, цифры не разобрать", False),
    ("Не можем рассчитать людей с утра, все уходят платить на кассу", True),
    ("Когда придёт счёт за январь? Бухгалтер хочет оплатить заранее", False),
    ("Экран погас и не включается", False),
    ("Телефон прикладывают – тишина, пластик вставляют – тоже тишина. Очередь стоит", True),
    ("Верните, пожалуйста, гостю деньги за вчерашний заказ, он передумал", False),
    ("Добавьте в меню комбо с картой лояльности", False),
    ("После обеда вылезает «нет связи с банком», через раз проходит", True),
]
SHOPS = ["Центр", "Вокзал", "Парк", "Набережная"]


def message_files():
    truth = {number for number, (_, payment) in enumerate(MESSAGES, 1) if payment}
    return [text for text, _ in MESSAGES], truth


def order_files():
    dice, totals, texts = random.Random(21), dict.fromkeys(SHOPS, 0), []  # Random(21) – каждый раз те же числа
    for day in range(1, 16):
        lines = []
        for number in range(dice.randint(9, 14)):
            shop, amount = dice.choice(SHOPS), dice.randint(310, 4990)
            totals[shop] += amount
            lines.append(f"заказ {day:02d}{number:02d}, {shop}, {amount} р.")
        texts.append("\n".join(lines))
    return texts, totals


def check_messages(done, truth):
    found = {int(number) for number in re.findall(r"\d+", done)}
    if found == truth:
        return "верно"
    if re.sub(r"data/|\.txt|[\d\s,.;\[\]'\"]", "", done):  # кроме номеров есть слова: программа может понять их неверно
        return "непонятно, посмотрите глазами"
    return f"неверно, пропустил: {sorted(truth - found) or 'ничего'}, лишние: {sorted(found - truth) or 'нет'}"


def check_orders(done, truth):
    numbers = re.sub(r"(?<=\d)[\s\u00a0\u202f,.](?=\d{3})", "", done)  # 114 926 -> 114926
    missing = [shop for shop, total in truth.items() if str(total) not in numbers]
    return f"неверно, нет суммы: {missing}" if missing else "верно"


TASKS = {
    "messages": ("В файлах data/01.txt … data/15.txt обращения клиентов. Найди те, где у гостей не проходит оплата. "
                 "В ответе только номера файлов через запятую, без пояснений", message_files, check_messages),
    "sum": ("В файлах data/01.txt … data/15.txt заказы по дням. Посчитай сумму заказов по каждой точке за все дни",
            order_files, check_orders),
}


def agent(task, texts):
    """Тот же круг, что в agent.py, но в своей временной папке и со счётчиком шагов и токенов."""
    with tempfile.TemporaryDirectory() as name:
        folder = pathlib.Path(name).resolve()
        (folder / "data").mkdir()
        for number, text in enumerate(texts, 1):
            (folder / f"data/{number:02d}.txt").write_text(text, encoding="utf-8")

        def inside(path):
            full = (folder / path).resolve()
            if folder not in full.parents:
                raise PermissionError("этот путь вне папки агента: " + path)
            return full

        def read(path):
            return inside(path).read_text(encoding="utf-8")

        def write(path, text):
            inside(path).write_text(text, encoding="utf-8")
            return "записал " + path

        def run(path):
            env = {name: os.environ[name] for name in ("PATH", "SYSTEMROOT") if name in os.environ}
            done = subprocess.run([sys.executable, "-B", "-X", "utf8", inside(path)], cwd=folder, env=env, timeout=30,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  encoding="utf-8", errors="replace")
            return done.stdout[-8000:] or "скрипт ничего не напечатал"

        tools = {"read": read, "write": write, "run": run}
        messages = [{"role": "system", "content": RULES}, user(task)]
        steps, total, script = [], 0, ""
        for _ in range(MAX_STEPS):
            answer, tokens = ask(messages, as_json=True)
            total += tokens
            messages.append(model(answer))
            try:
                action = json.loads(answer)
                if "done" in action:
                    return steps, total, script, str(action["done"])
                steps.append(f"{action['tool']} {action['args'].get('path')}")
                if action["tool"] == "write":
                    script = action["args"].get("text", "")
                result = tools[action["tool"]](**action["args"])
            except Exception as error:
                result = f"ошибка: {error!r}. Нужен один JSON из правил, инструменты: {', '.join(tools)}"
            messages.append(user("Результат:\n" + result))
        return steps, total, script, None


def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "messages"
    if kind not in TASKS:
        sys.exit("Есть две задачи: messages (или ничего) и sum")
    task, make, check = TASKS[kind]
    texts, truth = make()
    variants = {"без двух слов": task, "с двумя словами": task + ". Напиши скрипт"}
    jobs = [text for text in variants.values() for _ in range(REPEATS)]
    try:
        with ThreadPoolExecutor(10) as pool:
            results = list(pool.map(lambda text: agent(text, texts), jobs))
    except ModelError as error:
        sys.exit(f"Модель не ответила: {error}")
    print_model()
    print("Верный ответ:", truth)
    for number, (name, text) in enumerate(variants.items()):
        print(f"\n######## {name}\n\nЗадача: {text}")
        for steps, tokens, script, done in results[number * REPEATS:(number + 1) * REPEATS]:
            verdict = f"не закончил за {MAX_STEPS} кругов" if done is None else check(done, truth)
            print(f"\n– шагов {len(steps)}, токенов на входе {tokens}, {verdict}")
            print("  шаги: " + " | ".join(steps))
            print("  ответ: " + str(done).replace("\n", "\n         "))
            if script:
                print("  последний записанный файл:\n" + "\n".join("    " + line for line in script.splitlines()))


if __name__ == "__main__":
    main()
