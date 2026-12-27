"""Пример для references/api.md. Запуск из корня проекта."""
import sys
from pathlib import Path

from matplotlib.transforms import Bbox

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'scripts'))
from eskd import Sheet  # noqa: E402

if __name__ == '__main__':
    s = Sheet(stamp=False)
    s.opamp(30, 150, 'DA1.1', inv_top=True, supply=('8', '4'))
    s.opamp(67, 150, 'DA2.1', inv_top=True, supply=('8', '4'), supply_labels=('+U', '0V'))
    s.unit_table(98, 159, [('1', 'AC/L'), ('2', 'AC/N')],
                 [('3', '+12 В'), ('4', '0 В')], ref='A1', typ='IRM-10-12')
    s.conn(175, 153, 'XS1', [('1', '~CS'), ('2', 'GND')], side='l')
    crop = Bbox.from_extents(*(v / 25.4 for v in (15, 127, 207, 168)))
    s.fig.savefig(root / 'references' / 'supply_tables.png', dpi=200, bbox_inches=crop)
