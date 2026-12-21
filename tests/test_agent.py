"""Проверки агента без модели и без денег: вместо модели отвечает заранее записанный список.

Запуск: python3 -m unittest discover tests
"""
import contextlib, io, json, os, pathlib, runpy, shutil, sys, tempfile, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent / "day-4-agent"
KEY = "test-key-not-real"


class AgentTest(unittest.TestCase):
    def setUp(self):
        self.outside = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.outside)
        self.folder = self.outside / "agent"
        self.folder.mkdir()
        for name in ("context", "project", "prompts"):
            shutil.copytree(ROOT / name, self.folder / name)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.folder)

    def run_agent(self, *answers, env=None):
        """Вернуть всё, что увидела бы модель в последний раз, печать на экран и код выхода."""
        sent, queue = [], list(answers)

        def fake_model(request, timeout):
            sent.append(json.loads(request.data)["messages"])
            answer = queue.pop(0) if len(queue) > 1 else queue[0]
            return io.BytesIO(json.dumps({"choices": [{"message": {"content": answer}}]}).encode())

        env = {"PATH": os.environ["PATH"], "OPENAI_API_KEY": KEY, "MODEL": "test"} if env is None else env
        screen, code = io.StringIO(), None
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(sys, "argv", ["agent.py", "задача"]), \
                mock.patch("urllib.request.urlopen", fake_model), contextlib.redirect_stdout(screen):
            try:
                runpy.run_path(str(ROOT / "agent.py"), run_name="__main__")
            except SystemExit as stop:
                code = stop.code
        return sent, screen.getvalue(), code

    def tool(self, name, **args):
        return json.dumps({"tool": name, "args": args})

    def result_of(self, answer):
        sent, screen, _ = self.run_agent(answer, '{"done": "всё"}')
        self.assertIn("ГОТОВО: всё", screen)
        return sent[-1][-1]["content"]

    def test_cannot_leave_folder(self):
        secret = self.outside / "secret.py"
        secret.write_text("print('чужое')", encoding="utf-8")
        (self.folder / "link.py").symlink_to(secret)
        for path in ("../secret.py", str(secret), "link.py", "project/../../secret.py"):
            for call in (self.tool("read", path=path), self.tool("run", path=path),
                         self.tool("write", path=path, text="испорчено")):
                with self.subTest(call=call):
                    self.assertIn("вне папки агента", self.result_of(call))
        self.assertEqual(secret.read_text(encoding="utf-8"), "print('чужое')")

    def test_bad_answers_go_back_to_model(self):
        for answer in ("просто текст", "", "[]", "null", '"done"', '{"tool": "delete", "args": {"path": "x"}}',
                       '{"tool": "read"}', self.tool("read", path="нет-такого.md")):
            with self.subTest(answer=answer):
                self.assertIn("ошибка", self.result_of(answer))

    def test_script_does_not_get_key(self):
        (self.folder / "env.py").write_text("import os; print(dict(os.environ))", encoding="utf-8")
        result = self.result_of(self.tool("run", path="env.py"))
        self.assertIn("PATH", result)
        self.assertNotIn(KEY, result)
        self.assertNotIn("OPENAI_API_KEY", result)

    def test_failed_script_is_visible_to_model(self):
        (self.folder / "bad.py").write_text("print('начал'); raise ValueError('сломалось')", encoding="utf-8")
        result = self.result_of(self.tool("run", path="bad.py"))
        self.assertIn("начал", result)
        self.assertIn("сломалось", result)

    def test_says_honestly_when_not_finished(self):
        sent, screen, code = self.run_agent(self.tool("read", path="context/fix-bug.md"))
        self.assertEqual(len(sent), 20)
        self.assertNotIn("ГОТОВО:", screen)
        self.assertIn("НЕ ГОТОВО", code)

    def test_missing_settings(self):
        for env, name in (({"MODEL": "test"}, "OPENAI_API_KEY"), ({"OPENAI_API_KEY": KEY}, "MODEL")):
            sent, _, code = self.run_agent("{}", env=env)
            self.assertEqual(sent, [])
            self.assertIn("Не задана переменная " + name, code)


if __name__ == "__main__":
    unittest.main()
