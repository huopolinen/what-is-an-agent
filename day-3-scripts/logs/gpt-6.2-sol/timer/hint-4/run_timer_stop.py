from time import monotonic_ns
from pathlib import Path

finished = monotonic_ns()
started = int(Path('run_timer_start.txt').read_text(encoding='utf-8'))
seconds = (finished - started) // 1_000_000_000
minutes, seconds = divmod(seconds, 60)
print(f'{minutes} мин {seconds} с')
