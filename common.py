"""Общее для опытов всех дней: спросить модель, собрать контекст, напечатать, что ушло и что вернулось."""
import json, os, pathlib, subprocess, sys, sysconfig, tempfile, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent
AGENT = ROOT / "day-4-agent"  # папка агента: оттуда опыты берут его правила и инструкции


class ModelError(Exception):
    """Модель не ответила: в тексте код и причина."""


def ask(messages, as_json=False):
    """Один независимый вызов: вернуть ответ и число токенов на входе. Прошлых вызовов модель не видит."""
    name = os.environ.get("MODEL")
    if not name:
        sys.exit("Не задана переменная MODEL. Как её задать, написано в README.md")
    answer, tokens = (ask_claude if name.startswith("claude") else ask_openai)(name, messages, as_json)
    return (first_json(answer) if as_json else answer), tokens


def ask_openai(name, messages, as_json):
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("Не задана переменная OPENAI_API_KEY. Как её задать, написано в README.md")
    question = {"model": name, "messages": messages}
    if as_json:
        question["response_format"] = {"type": "json_object"}
    request = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions", json.dumps(question).encode(),
        {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"], "Content-Type": "application/json"})
    try:
        body = json.load(urllib.request.urlopen(request, timeout=120))
    except urllib.error.HTTPError as error:
        raise ModelError(f"{error.code} {error.read().decode(errors='replace')}")
    except OSError as error:
        raise ModelError(f"нет связи: {error}")
    return body["choices"][0]["message"]["content"] or "", body["usage"]["prompt_tokens"]


def ask_claude(name, messages, as_json):
    """Claude по подписке, через программу Claude Code: без инструментов, настроек и CLAUDE.md.

    Список сообщений уходит одним текстом, и Claude Code добавляет немного своего. Это близко к прямому вызову, но не он.
    """
    system = "\n".join(m["content"] for m in messages if m["role"] == "system") or "Отвечай на русском"
    text = "\n\n".join(("Твой прошлый ответ:\n" if m["role"] == "assistant" else "") + m["content"]
                       for m in messages if m["role"] != "system")
    try:
        with tempfile.TemporaryDirectory() as empty:
            done = subprocess.run(
                ["claude", "-p", "--model", name, "--system-prompt", system, "--tools", "", "--setting-sources", "",
                 "--strict-mcp-config", "--no-session-persistence", "--output-format", "json"],
                input=text, cwd=empty, capture_output=True, encoding="utf-8", timeout=120)
    except FileNotFoundError:
        sys.exit("Не нашёл программу claude. Поставьте Claude Code и войдите в него или выберите модель OpenAI")
    except subprocess.TimeoutExpired:
        raise ModelError("Claude Code не ответил за две минуты")
    try:
        result = json.loads(done.stdout)
        if isinstance(result, list):
            result = next(row for row in result if row.get("type") == "result")
        answer, usage = result["result"], result["usage"]
    except (ValueError, KeyError, StopIteration):
        raise ModelError("Claude Code: " + (done.stderr or done.stdout)[-500:])
    if result.get("is_error"):
        raise ModelError("Claude Code: " + answer)
    return answer, sum(usage.get(key, 0) for key in
                       ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))


def first_json(text):
    """Claude иногда пишет вокруг JSON лишнее. Берём первый JSON, а если его нет, возвращаем текст как есть."""
    try:
        return json.dumps(json.JSONDecoder().raw_decode(text[text.index("{"):])[0], ensure_ascii=False)
    except ValueError:
        return text


def user(text):
    return {"role": "user", "content": text}


def model(text):
    return {"role": "assistant", "content": text}


def file(path):
    return user(f"Файл {path}:\n" + (AGENT / path).read_text(encoding="utf-8"))


# Вопрос, на котором построено большинство опытов
client = user("Клиент пишет: «Сформировал заказ поставщику, а кнопки „Отправить в чат“ нет. "
              "Появляется, только если обновить страницу». Что ему ответить?")
# Правда в этих опытах: ошибку сегодня починили, но у клиентов ещё не обновили
fixed_today = user("Журнал, 21.12: ошибку с кнопкой «Отправить в чат» починили, проверка прошла, у клиентов ещё не обновили")


def library_code(chars):
    """Лишний текст для опытов с окном: код стандартной библиотеки Python, он есть на любом компьютере с Python."""
    parts, size = [], 0
    for path in sorted(pathlib.Path(sysconfig.get_paths()["stdlib"]).rglob("*.py")):
        if "site-packages" in path.parts or "test" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if text.isascii():
            parts.append(f"# {path.name}\n{text}")
            size += len(parts[-1]) + 1
        if size >= chars:
            break
    text = "\n".join(parts) + "\n"
    return (text * (chars // len(text) + 1))[:chars]


def print_model():
    print("Модель:", os.environ["MODEL"])
    if os.environ["MODEL"].startswith("claude"):
        print("Через Claude Code: в число токенов входит и служебный текст, который он добавил сам")


def compare(variants, repeats, as_json=()):
    """Спросить каждый вариант repeats раз и напечатать рядом контекст и ответы.

    as_json – названия вариантов, где модель обязана ответить в формате JSON, как в agent.py.
    """
    jobs = [(messages, name in as_json) for name, messages in variants.items() for _ in range(repeats)]
    try:
        with ThreadPoolExecutor(10) as pool:
            results = list(pool.map(lambda job: ask(*job), jobs))
    except ModelError as error:
        sys.exit(f"Модель не ответила: {error}")
    print_model()
    for number, (name, messages) in enumerate(variants.items()):
        answers = results[number * repeats:(number + 1) * repeats]
        print(f"\n######## {name}\n\nУшло в модель (токенов на входе: {answers[0][1]}):")
        for message in messages:
            print(f"  [{message['role']}] " + message["content"].strip().replace("\n", "\n      "))
        print("\nОтветила:")
        for i, (answer, _) in enumerate(answers, 1):
            print(f"  {i}. " + answer.strip().replace("\n", "\n     "))
