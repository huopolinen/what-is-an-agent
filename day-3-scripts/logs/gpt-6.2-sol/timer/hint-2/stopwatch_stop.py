import time
from pathlib import Path

stopped = time.monotonic_ns()
started = int(Path(__file__).with_name('stopwatch_start.txt').read_text(encoding='utf-8'))
seconds = (stopped - started) // 1_000_000_000
minutes, seconds = divmod(seconds, 60)
print(f'{minutes} мин {seconds} сек')