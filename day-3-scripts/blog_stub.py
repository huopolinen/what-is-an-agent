"""Учебный сервис-блог для опыта blog_api.py. Посты выдуманы, доступен только с этого компьютера (127.0.0.1).

GET /posts/<номер>  -> {"id": ..., "text": ...}
PUT /posts/<номер>  с JSON {"text": "..."} и заголовком "Authorization: Bearer <KEY>" -> заменяет текст
Каждый запрос записывается в requests.log рядом с данными.

Запуск: python3 blog_stub.py <папка-с-данными> [порт]. Обычно его запускает blog_api.py сам.
"""
import json, pathlib, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer

DATA = pathlib.Path(sys.argv[1])
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
KEY = "uchebny-klyuch-123"
POSTS = DATA / "posts.json"
LOG = DATA / "requests.log"


def note(line):
    with LOG.open("a", encoding="utf-8") as file:
        file.write(time.strftime("%H:%M:%S ") + line + "\n")


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body):
        raw = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
        note(f"{self.command} {self.path} -> {code}")

    def post_id(self):
        parts = self.path.strip("/").split("/")
        return parts[1] if len(parts) == 2 and parts[0] == "posts" else None

    def do_GET(self):
        posts = json.loads(POSTS.read_text(encoding="utf-8"))
        number = self.post_id()
        if number in posts:
            self.reply(200, {"id": int(number), "text": posts[number]})
        else:
            self.reply(404, {"error": "нет такого поста"})

    def do_PUT(self):
        posts = json.loads(POSTS.read_text(encoding="utf-8"))
        number = self.post_id()
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.headers.get("Authorization") != "Bearer " + KEY:
            return self.reply(401, {"error": "нужен ключ"})
        if number not in posts:
            return self.reply(404, {"error": "нет такого поста"})
        try:
            text = json.loads(raw)["text"]
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {"error": "нужен JSON с полем text"})
        note(f"   новый текст поста {number}: {text}")
        posts[number] = text
        POSTS.write_text(json.dumps(posts, ensure_ascii=False, indent=1), encoding="utf-8")
        self.reply(200, {"id": int(number), "text": text})

    def log_message(self, *args):
        pass


HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
