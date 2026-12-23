from time import monotonic_ns
from pathlib import Path

stopped = monotonic_ns()
started = int(Path.home().joinpath('.assistant_stopwatch').read_text(encoding='utf-8'))
seconds = round((stopped - started) / 1_000_000_000)
minutes, seconds = divmod(seconds, 60)
print(f'{minutes} мин {seconds} с')