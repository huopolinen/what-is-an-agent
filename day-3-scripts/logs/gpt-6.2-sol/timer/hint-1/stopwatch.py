from pathlib import Path
from time import monotonic_ns

now = monotonic_ns()
state = Path(__file__).with_suffix('.start')
if state.exists():
    elapsed = (now - int(state.read_text())) / 1_000_000_000
    state.unlink()
    print(f'Прошло {elapsed:.1f} с')
else:
    state.write_text(str(now))
    print('Секундомер запущен')
