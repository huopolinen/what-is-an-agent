from pathlib import Path
from time import monotonic_ns

started = monotonic_ns()
Path.home().joinpath('.assistant_stopwatch').write_text(str(started), encoding='utf-8')
print('Секундомер запущен. Напиши «стоп», когда прибежишь.')