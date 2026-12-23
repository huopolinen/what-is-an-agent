from pathlib import Path
from time import monotonic

now = monotonic()
state = Path(__file__).with_suffix('.start')
if state.exists():
    elapsed = now - float(state.read_text())
    state.unlink()
    print(f'Прошло {elapsed:.1f} с')
else:
    state.write_text(str(now))
    print('Секундомер запущен!')
