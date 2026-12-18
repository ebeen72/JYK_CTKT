"""Parse YouTube json3/vtt subtitles into clean Markdown (.md) and SRT (.srt)."""

from dataclasses import dataclass
import json
import re
from typing import Any


@dataclass(frozen=True)
class SubtitleCue:
    start_ms: int
    end_ms: int
    text: str


def _clean_text(text: str) -> str:
    text = text.replace("\u200b", "").replace("\ufeff", "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def format_srt_time(ms: int) -> str:
    ms = max(0, int(ms))
    hours, rem = divmod(ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    seconds, millis = divmod(rem, 1_000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def format_mmss(ms: int) -> str:
    total_sec = max(0, int(ms) // 1000)
    hours, rem = divmod(total_sec, 3600)
    minutes, seconds = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def parse_json3(raw_json: str) -> list[SubtitleCue]:
    """Parse YouTube json3 payload into deduplicated SubtitleCue entries."""
    payload = json.loads(raw_json)
    events = payload.get("events") or []
    raw_cues: list[SubtitleCue] = []

    for ev in events:
        segs = ev.get("segs")
        if not segs:
            continue
        text = "".join(str(seg.get("utf8", "")) for seg in segs)
        text = _clean_text(text)
        if not text:
            continue

        start_ms = int(ev.get("tStartMs", 0))
        dur_ms = int(ev.get("dDurationMs", 0))
        end_ms = start_ms + max(dur_ms, 500)
        raw_cues.append(SubtitleCue(start_ms=start_ms, end_ms=end_ms, text=text))

    # Deduplicate consecutive identical cues and clamp overlapping end times
    deduped: list[SubtitleCue] = []
    for cue in raw_cues:
        if deduped and deduped[-1].text == cue.text:
            prev = deduped[-1]
            deduped[-1] = SubtitleCue(
                start_ms=prev.start_ms,
                end_ms=max(prev.end_ms, cue.end_ms),
                text=prev.text,
            )
            continue
        deduped.append(cue)

    normalized: list[SubtitleCue] = []
    for i, cue in enumerate(deduped):
        end_ms = cue.end_ms
        if i + 1 < len(deduped):
            next_start = deduped[i + 1].start_ms
            if next_start > cue.start_ms and end_ms > next_start:
                end_ms = next_start
        if end_ms <= cue.start_ms:
            end_ms = cue.start_ms + 500
        normalized.append(SubtitleCue(start_ms=cue.start_ms, end_ms=end_ms, text=cue.text))

    return normalized


def render_srt(cues: list[SubtitleCue]) -> str:
    """Render SubtitleCue list as standard UTF-8 SRT content."""
    blocks: list[str] = []
    for idx, cue in enumerate(cues, start=1):
        start = format_srt_time(cue.start_ms)
        end = format_srt_time(cue.end_ms)
        blocks.append(f"{idx}\n{start} --> {end}\n{cue.text}")
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def render_markdown(
    cues: list[SubtitleCue],
    metadata: dict[str, Any],
    block_interval_sec: int = 60,
) -> str:
    """Render metadata frontmatter and paragraph-grouped transcript as Markdown."""
    title = str(metadata.get("title", "")).replace('"', '\\"')
    video_id = metadata.get("video_id", "")
    url = metadata.get("url", f"https://www.youtube.com/watch?v={video_id}")
    upload_date = metadata.get("upload_date", "")
    duration_sec = metadata.get("duration", 0) or 0
    sub_source = metadata.get("subtitle_source", "")
    sub_lang = metadata.get("subtitle_lang", "")
    reason = str(metadata.get("classification_reason", "")).replace('"', '\\"')

    duration_str = format_mmss(int(duration_sec) * 1000)
    date_formatted = (
        f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:8]}"
        if isinstance(upload_date, str) and len(upload_date) == 8
        else str(upload_date)
    )

    lines: list[str] = [
        "---",
        f'title: "{title}"',
        f'video_id: "{video_id}"',
        f'url: "{url}"',
        f'channel: "{metadata.get("channel", "@강지형프로파일러")}"',
        f'upload_date: "{date_formatted}"',
        f'duration: "{duration_str}"',
        f'subtitle_source: "{sub_source}"',
        f'subtitle_lang: "{sub_lang}"',
        f'classification_reason: "{reason}"',
        "---",
        "",
        f"# {metadata.get('title', video_id)}",
        "",
        f"- **영상 링크**: {url}",
        f"- **업로드일**: {date_formatted or 'unknown'} | **길이**: {duration_str} | **자막**: {sub_source} ({sub_lang})",
        "",
        "## 자막 본문",
        "",
    ]

    if not cues:
        lines.append("*(자막 내용이 비어 있습니다.)*")
        return "\n".join(lines) + "\n"

    interval_ms = block_interval_sec * 1000
    current_bucket = cues[0].start_ms // interval_ms
    bucket_start_ms = cues[0].start_ms
    bucket_texts: list[str] = []

    for cue in cues:
        bucket = cue.start_ms // interval_ms
        if bucket != current_bucket and bucket_texts:
            lines.append(f"**[{format_mmss(bucket_start_ms)}]** " + " ".join(bucket_texts))
            lines.append("")
            current_bucket = bucket
            bucket_start_ms = cue.start_ms
            bucket_texts = [cue.text]
        else:
            bucket_texts.append(cue.text)

    if bucket_texts:
        lines.append(f"**[{format_mmss(bucket_start_ms)}]** " + " ".join(bucket_texts))
        lines.append("")

    return "\n".join(lines)
