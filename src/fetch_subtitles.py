"""CLI entrypoint to collect Korean ancient history subtitles from @강지형프로파일러."""

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import re
import sys
import time
from typing import Any

import yt_dlp

# Allow running as `python src/fetch_subtitles.py`
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from classifier import ClassificationResult, classify_video
from config import (
    BACKOFF_BASE_SEC,
    CHANNEL_HANDLE,
    CHANNEL_URL,
    DATA_DIR,
    EXCLUDED_CSV_PATH,
    INDEX_CSV_PATH,
    MANIFEST_PATH,
    MAX_RETRIES,
    MD_DIR,
    PREFERRED_AUTO_LANGS,
    PREFERRED_MANUAL_LANGS,
    PREVIEW_CSV_PATH,
    REQUEST_DELAY_MAX_SEC,
    REQUEST_DELAY_MIN_SEC,
    ROOT_DIR,
    SRT_DIR,
)
from transcript_parser import parse_json3, render_markdown, render_srt


def sanitize_filename(name: str, max_len: int = 80) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len].rstrip(" .")
    return cleaned or "untitled"


def to_stored_path(path: Path) -> str:
    """Store paths relative to the project root so the manifest survives moving the folder."""
    return path.resolve().relative_to(ROOT_DIR).as_posix()


def stored_path_exists(stored: str) -> bool:
    if not stored:
        return False
    path = Path(stored)
    if not path.is_absolute():
        path = ROOT_DIR / path
    return path.exists()


def fetch_channel_videos() -> list[dict[str, Any]]:
    opts = {
        "extract_flat": True,
        "quiet": True,
        "no_warnings": True,
        "extractor_args": {"youtube": {"lang": ["ko"]}},
        "http_headers": {"Accept-Language": "ko-KR,ko;q=0.9"},
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(CHANNEL_URL, download=False)
        entries = info.get("entries") or []
    videos: list[dict[str, Any]] = []
    for idx, entry in enumerate(entries, start=1):
        vid = entry.get("id")
        title = entry.get("title") or ""
        if not vid:
            continue
        videos.append(
            {
                "channel_index": idx,
                "video_id": vid,
                "title": title,
                "duration": entry.get("duration") or 0,
                "url": f"https://www.youtube.com/watch?v={vid}",
            }
        )
    return videos


def load_manifest() -> dict[str, Any]:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {"channel": CHANNEL_HANDLE, "updated_at": "", "videos": {}}


def save_manifest(manifest: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def pick_subtitle_track(info: dict[str, Any]) -> tuple[str, str, str] | None:
    """Return (source_type, lang, json3_url) preferring manual ko, then auto ko-orig/ko."""
    manual_subs = info.get("subtitles") or {}
    for lang in PREFERRED_MANUAL_LANGS:
        tracks = manual_subs.get(lang) or []
        track = next((t for t in tracks if t.get("ext") == "json3"), None)
        if track and track.get("url"):
            return ("manual", lang, track["url"])

    auto_subs = info.get("automatic_captions") or {}
    for lang in PREFERRED_AUTO_LANGS:
        tracks = auto_subs.get(lang) or []
        track = next((t for t in tracks if t.get("ext") == "json3"), None)
        if track and track.get("url"):
            return ("automatic", lang, track["url"])

    return None


def fetch_video_subtitle(
    ydl: yt_dlp.YoutubeDL,
    video_id: str,
) -> tuple[dict[str, Any], str, str, str]:
    """Fetch video info and json3 subtitle payload with exponential backoff."""
    url = f"https://www.youtube.com/watch?v={video_id}"
    last_error: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            info = ydl.extract_info(url, download=False)
            picked = pick_subtitle_track(info)
            if not picked:
                raise RuntimeError("No Korean subtitle track (manual/automatic) available")
            source_type, lang, track_url = picked
            resp = ydl.urlopen(track_url)
            raw_json3 = resp.read().decode("utf-8", errors="replace")
            if not raw_json3.strip():
                raise RuntimeError("Empty subtitle response body")
            return info, source_type, lang, raw_json3
        except Exception as exc:
            last_error = exc
            if attempt < MAX_RETRIES:
                wait_sec = BACKOFF_BASE_SEC * (2 ** (attempt - 1)) + random.uniform(0.5, 2.0)
                print(
                    f"  [retry {attempt}/{MAX_RETRIES - 1}] {video_id}: {exc} -> wait {wait_sec:.1f}s",
                    flush=True,
                )
                time.sleep(wait_sec)
            else:
                break

    raise RuntimeError(f"Failed after {MAX_RETRIES} attempts: {last_error}")


def build_reports(
    videos: list[dict[str, Any]],
    classifications: dict[str, ClassificationResult],
    manifest: dict[str, Any],
) -> None:
    preview_rows: list[dict[str, Any]] = []
    excluded_rows: list[dict[str, Any]] = []
    index_rows: list[dict[str, Any]] = []

    for v in videos:
        vid = v["video_id"]
        cls = classifications[vid]
        m = manifest.get("videos", {}).get(vid, {})

        row = {
            "channel_index": v["channel_index"],
            "video_id": vid,
            "title": v["title"],
            "duration_sec": v["duration"],
            "category": cls.category,
            "include": cls.include,
            "reason": cls.reason,
            "url": v["url"],
        }
        preview_rows.append(row)

        if cls.include:
            index_rows.append(
                {
                    "channel_index": v["channel_index"],
                    "video_id": vid,
                    "upload_date": m.get("upload_date", ""),
                    "title": v["title"],
                    "duration_sec": m.get("duration", v["duration"]),
                    "status": m.get("status", "pending"),
                    "subtitle_source": m.get("subtitle_source", ""),
                    "subtitle_lang": m.get("subtitle_lang", ""),
                    "cue_count": m.get("cue_count", 0),
                    "md_path": m.get("md_path", ""),
                    "srt_path": m.get("srt_path", ""),
                    "reason": cls.reason,
                    "url": v["url"],
                    "error": m.get("error", ""),
                }
            )
        else:
            excluded_rows.append(row)

    write_csv(
        PREVIEW_CSV_PATH,
        ["channel_index", "video_id", "title", "duration_sec", "category", "include", "reason", "url"],
        preview_rows,
    )
    write_csv(
        EXCLUDED_CSV_PATH,
        ["channel_index", "video_id", "title", "duration_sec", "category", "include", "reason", "url"],
        excluded_rows,
    )
    write_csv(
        INDEX_CSV_PATH,
        [
            "channel_index",
            "video_id",
            "upload_date",
            "title",
            "duration_sec",
            "status",
            "subtitle_source",
            "subtitle_lang",
            "cue_count",
            "md_path",
            "srt_path",
            "reason",
            "url",
            "error",
        ],
        index_rows,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Collect Korean ancient history subtitles from @강지형프로파일러."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only fetch channel list and write classification preview CSVs without downloading subtitles.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Limit number of included videos to download in this run (0 = all).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download even if already marked done in manifest.json.",
    )
    args = parser.parse_args()

    print(f"[1/3] Fetching channel video list from {CHANNEL_HANDLE}...", flush=True)
    videos = fetch_channel_videos()
    classifications = {v["video_id"]: classify_video(v["video_id"], v["title"]) for v in videos}

    included = [v for v in videos if classifications[v["video_id"]].include]
    other_hist = [v for v in videos if classifications[v["video_id"]].category == "other_history"]
    non_hist = [v for v in videos if classifications[v["video_id"]].category == "non_history"]

    print(
        f"[2/3] Classified {len(videos)} videos -> "
        f"ancient_korea={len(included)}, other_history={len(other_hist)}, non_history={len(non_hist)}",
        flush=True,
    )

    manifest = load_manifest()
    build_reports(videos, classifications, manifest)

    if args.dry_run:
        print(f"Dry-run complete. Preview written to: {PREVIEW_CSV_PATH}", flush=True)
        return 0

    MD_DIR.mkdir(parents=True, exist_ok=True)
    SRT_DIR.mkdir(parents=True, exist_ok=True)

    targets = included[: args.limit] if args.limit > 0 else included
    print(f"[3/3] Downloading subtitles for {len(targets)} videos (force={args.force})...", flush=True)

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extractor_args": {"youtube": {"lang": ["ko"]}},
        "http_headers": {"Accept-Language": "ko-KR,ko;q=0.9"},
    }

    ok_count = 0
    skip_count = 0
    fail_count = 0

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for i, v in enumerate(targets, start=1):
            vid = v["video_id"]
            cls = classifications[vid]
            existing = manifest.get("videos", {}).get(vid)

            if (
                not args.force
                and existing
                and existing.get("status") == "done"
                and stored_path_exists(existing.get("md_path", ""))
                and stored_path_exists(existing.get("srt_path", ""))
            ):
                skip_count += 1
                print(f"  [{i:02d}/{len(targets):02d}] SKIP (cached) {vid} | {v['title'][:50]}", flush=True)
                continue

            print(f"  [{i:02d}/{len(targets):02d}] FETCH {vid} | {v['title'][:55]}", flush=True)
            try:
                info, source_type, lang, raw_json3 = fetch_video_subtitle(ydl, vid)
                cues = parse_json3(raw_json3)

                upload_date = info.get("upload_date") or "00000000"
                duration = info.get("duration") or v["duration"]
                title_ko = v["title"] or info.get("title") or vid
                safe_title = sanitize_filename(title_ko)
                stem = f"{upload_date}_{safe_title}_{vid}"

                md_path = MD_DIR / f"{stem}.md"
                srt_path = SRT_DIR / f"{stem}.srt"

                metadata = {
                    "title": title_ko,
                    "video_id": vid,
                    "url": v["url"],
                    "channel": CHANNEL_HANDLE,
                    "upload_date": upload_date,
                    "duration": duration,
                    "subtitle_source": source_type,
                    "subtitle_lang": lang,
                    "classification_reason": cls.reason,
                }

                md_path.write_text(render_markdown(cues, metadata), encoding="utf-8")
                srt_path.write_text(render_srt(cues), encoding="utf-8")

                manifest.setdefault("videos", {})[vid] = {
                    "status": "done",
                    "title": title_ko,
                    "upload_date": upload_date,
                    "duration": duration,
                    "subtitle_source": source_type,
                    "subtitle_lang": lang,
                    "cue_count": len(cues),
                    "md_path": to_stored_path(md_path),
                    "srt_path": to_stored_path(srt_path),
                    "reason": cls.reason,
                    "error": "",
                }
                ok_count += 1
                print(
                    f"           -> OK ({source_type}/{lang}, {len(cues)} cues) -> {stem}",
                    flush=True,
                )
            except Exception as exc:
                fail_count += 1
                manifest.setdefault("videos", {})[vid] = {
                    "status": "failed",
                    "title": v["title"],
                    "upload_date": "",
                    "duration": v["duration"],
                    "subtitle_source": "",
                    "subtitle_lang": "",
                    "cue_count": 0,
                    "md_path": "",
                    "srt_path": "",
                    "reason": cls.reason,
                    "error": str(exc),
                }
                print(f"           -> FAILED: {exc}", flush=True)

            save_manifest(manifest)

            if i < len(targets):
                time.sleep(random.uniform(REQUEST_DELAY_MIN_SEC, REQUEST_DELAY_MAX_SEC))

    build_reports(videos, classifications, manifest)
    print(
        f"Done! ok={ok_count}, skipped={skip_count}, failed={fail_count} | "
        f"Index: {INDEX_CSV_PATH}",
        flush=True,
    )
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
