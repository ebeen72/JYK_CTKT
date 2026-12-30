# @강지형프로파일러 한국 고대사 자막 수집기

YouTube 채널 [`@강지형프로파일러`](https://www.youtube.com/@%EA%B0%95%EC%A7%80%ED%98%95%ED%94%84%EB%A1%9C%ED%8C%8C%EC%9D%BC%EB%9F%AC/videos)의 영상 중 **한국 고대사 관련 콘텐츠(고조선~삼국·남북국·후삼국 및 고대사·고려 혼재 영상)**만 선별하여 한국어 자막을 `.md`와 `.srt` 형식으로 이중 저장하는 도구입니다.

## 요구 사항
- Python 3.10+
- `yt-dlp` (`pip install yt-dlp`) : 자막 수집
- `markdown` (`pip install markdown`) : 검증 결과 HTML 변환

## 사용 방법

```powershell
# 1. 분류 결과 미리보기 (다운로드 없이 CSV만 생성)
python src/fetch_subtitles.py --dry-run

# 2. 소량(3편) 테스트 수집
python src/fetch_subtitles.py --limit 3

# 3. 전체 대상 수집 (이미 성공한 영상은 자동 스킵 / 신규 영상 증분 수집 지원)
python src/fetch_subtitles.py

# 4. 기존 파일 포함 전체 재수집
python src/fetch_subtitles.py --force
```

## 출력 구조
- `subtitles/md/` : YAML frontmatter 메타데이터 + 1분 구간 타임스탬프가 포함된 정제 Markdown 본문
- `subtitles/srt/` : 표준 UTF-8 SRT 타임스탬프 자막 파일
- `summaries/` : 자막에서 역사 내용만 정리한 영상별 Markdown (자막 파일과 같은 이름, 영상의 주장을 옮긴 것으로 미검증)
- `verified/md/` : 자막의 주장을 역사서 원문과 대조한 영상별 검증 결과 (원본). 작성 규칙은 `AGENTS.md` 참조
- `verified/html/` : 위 Markdown을 `python src/build_html.py`로 변환한 읽기용 HTML과 목록 페이지 `index.html`
- `topics/나라와_때로_찾는_원문.md` : 나라와 때를 골라 그때의 크기, 경계, 거리, 이웃을 적은 원문을 찾는 문서. 원문은 `data/passages.jsonl` 한 곳에 있다. `python src/sources.py find --nation 신라 --when 7세기 --kind 크기`처럼 찾고, 원문을 고치면 `python src/sources.py build`와 `python src/build_html.py`를 실행한다
- `topics/` : 여러 영상에 걸친 쟁점을 원문으로 견준 쟁점 문서와 지도. 먼저 읽을 것은 `통설을_원문에_대어_보면.md`. HTML은 `python src/build_html.py`가 함께 만든다
- `checks/` : 영상별 점검 파일. 주장마다 점검을 받았는지와 결과. 만드는 절차는 `WORKFLOW.md` 참조
- `review/` : 통과하지 못한 주장, 통과한 뒤에 고쳐 다시 점검받지 않은 주장 등의 목록
- `src/verify_doc.py` : 검증 문서의 필수 칸, 시점, 링크, 인용문, 되풀이된 잘못의 꼴을 검사하는 프로그램
- `data/manifest.json` : 수집 상태 캐시 (중단 후 재개 및 증분 실행용)
- `data/index.csv` : 수집 대상(고대사) 영상 목록 및 수집 결과 인덱스
- `data/excluded_report.csv` : 제외된 영상(고려사 단독·비역사) 목록 및 제외 사유. 금나라 2부작은 발해·신라 계승 논의라 예외로 포함
- `data/classification_preview.csv` : 채널 전체 영상 분류 결과표

## 테스트
```powershell
python -m unittest discover -s tests -v
```
