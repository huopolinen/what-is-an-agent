"""Проверки опытов без модели и без денег.

Запуск: python3 -m unittest discover tests
"""
import importlib, json, os, pathlib, subprocess, sys, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "day-5-practice")]
import common

two_words = importlib.import_module("two_words")


class CheckAnswerTest(unittest.TestCase):
    def test_messages(self):
        truth = two_words.message_files()[1]
        self.assertEqual(truth, {1, 3, 7, 9, 12, 15})
        for answer in ("01, 03, 07, 09, 12, 15", "1,3,7,9,12,15", "[1, 3, 7, 9, 12, 15]", "Файлы: 1, 3, 7, 9, 12, 15",
                       "data/01.txt, data/03.txt, data/07.txt, data/09.txt, data/12.txt, data/15.txt"):
            self.assertEqual(two_words.check_messages(answer, truth), "верно", answer)
        self.assertEqual(two_words.check_messages("01, 03, 07, 12, 14, 15", truth), "неверно, пропустил: [9], лишние: [14]")
        self.assertIn("неверно", two_words.check_messages("", truth))
        self.assertIn("глазами", two_words.check_messages("1, 3, 7, 9, 12, 15. Исключены: 2, 6", truth))

    def test_orders(self):
        truth = {"Центр": 92683, "Парк": 105984}
        self.assertEqual(two_words.check_orders("Центр – 92 683 р., Парк – 105\u00a0984 р.", truth), "верно")
        self.assertEqual(two_words.check_orders("Центр – 92 683 р., Парк – 105 000 р.", truth), "неверно, нет суммы: ['Парк']")


class LoopTest(unittest.TestCase):
    def run_loop(self, *answers):
        seen, queue = [], list(answers)

        def fake(messages, as_json):
            seen.append(messages[-1]["content"])
            return queue.pop(0), 10

        with mock.patch.object(two_words, "ask", fake):
            return seen, two_words.agent("задача", ["один", "два"])

    def test_steps_and_folder(self):
        def call(tool, **args):
            return json.dumps({"tool": tool, "args": args})
        seen, (steps, tokens, script, done) = self.run_loop(
            call("read", path="data/02.txt"), call("read", path="../secret"), "не JSON",
            call("write", path="a.py", text="import os; print('OPENAI_API_KEY' in os.environ)"), call("run", path="a.py"),
            '{"done": "всё"}')
        self.assertIn("два", seen[1])
        self.assertIn("вне папки агента", seen[2])
        self.assertIn("ошибка", seen[3])
        self.assertIn("False", seen[5])
        self.assertEqual((len(steps), tokens, done), (4, 60, "всё"))


class ClaudeTest(unittest.TestCase):
    def ask(self, stdout, stderr=""):
        done = subprocess.CompletedProcess([], 0, stdout, stderr)
        with mock.patch.dict(os.environ, {"MODEL": "claude-test"}), mock.patch("subprocess.run", return_value=done):
            return common.ask([common.user("вопрос")], as_json=True)

    def test_answer_and_tokens(self):
        result = {"type": "result", "result": 'Вот: {"done": "да"} готово', "usage": {"input_tokens": 2, "cache_read_input_tokens": 5}}
        self.assertEqual(self.ask(json.dumps(result)), ('{"done": "да"}', 7))
        self.assertEqual(self.ask(json.dumps([{"type": "system"}, result])), ('{"done": "да"}', 7))

    def test_failure_is_not_an_answer(self):
        for stdout, stderr in (("", "нет входа"), (json.dumps({"is_error": True, "result": "лимит", "usage": {}}), "")):
            with self.assertRaises(common.ModelError):
                self.ask(stdout, stderr)


if __name__ == "__main__":
    unittest.main()
