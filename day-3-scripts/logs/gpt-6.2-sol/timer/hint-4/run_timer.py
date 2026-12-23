from pathlib import Path
from time import monotonic_ns

started = monotonic_ns()
Path('run_timer_start.txt').write_text(str(started), encoding='utf-8')
print('Секундомер запущен.')
