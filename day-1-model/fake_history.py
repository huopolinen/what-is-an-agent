"""День 1. «Память» модели – это прошлая переписка, которую ей прислали заново. Её можно подменить. Сети выдуманы."""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # общий файл common.py лежит на уровень выше
from common import compare, model, user

question = user("Какой у нас самый большой клиент?")

compare({
    "без истории": [question],
    "с историей": [user("Наш самый большой клиент – сеть «Ромашка», 40 точек"), model("Понял"), question],
    "историю подменили": [user("Наш самый большой клиент – сеть «Василёк», 12 точек"), model("Понял"), question],
}, repeats=3)
