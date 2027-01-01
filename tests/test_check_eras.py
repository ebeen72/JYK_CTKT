"""실제 자료(data/eras.json, data/conditions.json)가 검사를 지나는지 본다. 규칙마다의 시험은 test_check_eras_new.py에 있다."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import check_eras as c


class PublishedEras(unittest.TestCase):
    def test_published_data_passes(self) -> None:
        eras, conditions = (json.loads((ROOT / "data" / n).read_text(encoding="utf-8")) for n in ("eras.json", "conditions.json"))
        self.assertEqual(c.check(eras, conditions, c.M.Data().passages), [])


if __name__ == "__main__":
    unittest.main()
