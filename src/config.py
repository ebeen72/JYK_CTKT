"""Configuration and classification rules for @강지형프로파일러 subtitle collection."""

from pathlib import Path

CHANNEL_URL = "https://www.youtube.com/@%EA%B0%95%EC%A7%80%ED%98%95%ED%94%84%EB%A1%9C%ED%8C%8C%EC%9D%BC%EB%9F%AC/videos"
CHANNEL_HANDLE = "@강지형프로파일러"

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SUBTITLES_DIR = ROOT_DIR / "subtitles"
MD_DIR = SUBTITLES_DIR / "md"
SRT_DIR = SUBTITLES_DIR / "srt"

MANIFEST_PATH = DATA_DIR / "manifest.json"
INDEX_CSV_PATH = DATA_DIR / "index.csv"
EXCLUDED_CSV_PATH = DATA_DIR / "excluded_report.csv"
PREVIEW_CSV_PATH = DATA_DIR / "classification_preview.csv"

# Rate-limiting and retry settings to avoid YouTube HTTP 429
REQUEST_DELAY_MIN_SEC = 1.5
REQUEST_DELAY_MAX_SEC = 3.0
MAX_RETRIES = 4
BACKOFF_BASE_SEC = 5.0

# Subtitle language preference order
PREFERRED_MANUAL_LANGS = ("ko", "ko-KR")
PREFERRED_AUTO_LANGS = ("ko-orig", "ko")

# Explicit overrides verified against all 110 channel videos (2026-12-18)
INCLUDE_IDS: dict[str, str] = {
    "wFlwP01bTkM": "1300년 한국사(삼국/남북국 시대) 주제",
    "hKm5E36dpAs": "제목에 고대사 키워드가 없으나 내용은 고구려·백제 영토 입증 방법론",
    "Iw759cmiinM": "금나라 2부 - 1부(o_ZwxmZv-eU, 2차 남북국시대)와 한 쌍이며 신라·발해·고구려 계승 논의",
}

EXCLUDE_IDS: dict[str, str] = {
    "FTM9amAuAFQ": "복귀 인사·사무실 소개 영상으로 고대사 내용은 예고 수준",
    "vzk2e2wrueQ": "제목에 '삼국사기'가 있으나 주제는 왕건의 고려(중세사)",
}

# Keywords indicating non-history content (checked first unless overridden)
NON_HISTORY_KEYWORDS: tuple[str, ...] = (
    "성범죄",
    "꽃뱀",
    "무고죄",
    "강간",
    "성폭력",
    "사설탐정",
    "사립탐정",
    "흥신소",
    "탐정직업",
    "탐정자격증",
    "탐정리턴즈",
    "한국 탐정",
    "악질경찰",
    "경찰부실수사",
    "살인전과자",
    "살인 누명",
    "살인사건",
    "토막살인",
    "정유정",
    "돌려차기남",
    "사이비 종교",
    "영화 젠틀맨",
    "위법수집증거배제법칙",
    "국방부 교육방송",
    "강지형대표  프로파일러편",
    "강지형대표 프로파일러편",
)

# Keywords indicating Korean ancient history (Gojoseon ~ Three Kingdoms ~ North-South States ~ Later Three Kingdoms)
ANCIENT_KOREA_KEYWORDS: tuple[str, ...] = (
    "고조선",
    "동이족",
    "고구려",
    "백제",
    "후백제",
    "신라",
    "통일신라",
    "후신라",
    "발해",
    "남북국",
    "삼국사기",
    "삼국사",
    "삼국통일",
    "대륙삼국",
    "대륙 삼국",
    "대륙신라",
    "대륙 신라",
    "대륙백제",
    "대륙 백제",
    "연개소문",
    "광개토",
    "을지문덕",
    "강이식",
    "양만춘",
    "고건무",
    "영류태왕",
    "계백",
    "김유신",
    "김춘추",
    "문무왕",
    "문무대왕",
    "선덕여왕",
    "최치원",
    "장보고",
    "이사부",
    "우산국",
    "견훤",
    "아자개",
    "안시성",
    "살수대첩",
    "고수전쟁",
    "황산벌",
    "나당전쟁",
    "나당연합",
    "나당 연합",
    "수양제",
    "패수",
    "평양성",
    "요동성",
    "갈석",
    "덕물도",
)

# Keywords indicating other history topics (Goryeo, Jin, general historiography)
OTHER_HISTORY_KEYWORDS: tuple[str, ...] = (
    "고려",
    "금나라",
    "최영",
    "고려도경",
    "서긍",
    "환단고기",
    "식민사학",
    "식민사관",
    "유사역사학",
    "역사왜곡",
    "역사프로파일링",
    "역사 프로파일링",
    "동북공정",
    "대마도",
    "독도",
    "세종대왕",
    "이순신",
    "황제국",
)
