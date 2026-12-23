import time
from pathlib import Path

started = time.monotonic_ns()
Path(__file__).with_name('stopwatch_start.txt').write_text(str(started), encoding='utf-8')
print('Секундомер запущен. Скажи «стоп», когда прибежишь.')