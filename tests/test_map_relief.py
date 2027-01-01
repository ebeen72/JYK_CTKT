"""지형이 있는 지도마다 배경이 바탕 바로 위에 한 겹씩 있는지 본다."""

import re
import unittest
from pathlib import Path

TOPICS = Path(__file__).resolve().parent.parent / "topics"
LAND = re.compile(r'<path d="[^"]+" fill="var\(--land\)"')
# 바탕의 마지막 칸(호수) 바로 뒤에 배경이 온다. 나라의 땅보다 아래에 있어야 색을 덮지 않는다.
RELIEF = re.compile(r'fill="var\(--sea\)"[^>]*/><g data-kind="relief"[^>]*><use href="#(rl\d+)"/></g>')


def problems(svg: str) -> list[str]:
    land, used = len(LAND.findall(svg)), RELIEF.findall(svg)
    found = []
    if land != len(used) or svg.count('data-kind="relief"') != land:
        found.append(f"바탕 {land}개에 배경 {len(used)}개")
    found += [f"배경 그림 {name}이 없음" for name in set(used) if f'<image id="{name}"' not in svg]
    return found


class MapRelief(unittest.TestCase):
    def test_every_map_has_relief(self):
        bad = {p.name: f for p in sorted(TOPICS.glob("*.svg")) if (f := problems(p.read_text(encoding="utf-8")))}
        self.assertEqual(bad, {})

    def test_missing_relief_is_found(self):
        base = '<path d="M0,0" fill="var(--land)"/><path d="M0,0" fill="var(--sea)"/>'
        layer = '<g data-kind="relief"><use href="#rl0"/></g>'
        self.assertTrue(problems(base))
        self.assertTrue(problems(base + layer))
        self.assertTrue(problems('<image id="rl0"/>' + base + "<g/>" + layer))
        self.assertEqual(problems('<image id="rl0"/>' + base + layer), [])


if __name__ == "__main__":
    unittest.main()
