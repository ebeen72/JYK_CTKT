"""Video classifier for selecting Korean ancient history videos."""

from dataclasses import dataclass

from config import (
    ANCIENT_KOREA_KEYWORDS,
    EXCLUDE_IDS,
    INCLUDE_IDS,
    NON_HISTORY_KEYWORDS,
    OTHER_HISTORY_KEYWORDS,
)


@dataclass(frozen=True)
class ClassificationResult:
    video_id: str
    title: str
    category: str  # "ancient_korea" | "other_history" | "non_history"
    include: bool
    reason: str


def classify_video(video_id: str, title: str) -> ClassificationResult:
    """Classify a YouTube video into ancient_korea, other_history, or non_history."""
    if video_id in INCLUDE_IDS:
        return ClassificationResult(
            video_id=video_id,
            title=title,
            category="ancient_korea",
            include=True,
            reason=f"override_include: {INCLUDE_IDS[video_id]}",
        )

    if video_id in EXCLUDE_IDS:
        return ClassificationResult(
            video_id=video_id,
            title=title,
            category="other_history",
            include=False,
            reason=f"override_exclude: {EXCLUDE_IDS[video_id]}",
        )

    non_hist_hits = [kw for kw in NON_HISTORY_KEYWORDS if kw in title]
    if non_hist_hits:
        return ClassificationResult(
            video_id=video_id,
            title=title,
            category="non_history",
            include=False,
            reason=f"non_history_kw: {', '.join(non_hist_hits)}",
        )

    ancient_hits = [kw for kw in ANCIENT_KOREA_KEYWORDS if kw in title]
    if ancient_hits:
        return ClassificationResult(
            video_id=video_id,
            title=title,
            category="ancient_korea",
            include=True,
            reason=f"ancient_kw: {', '.join(ancient_hits[:5])}",
        )

    other_hist_hits = [kw for kw in OTHER_HISTORY_KEYWORDS if kw in title]
    if other_hist_hits:
        return ClassificationResult(
            video_id=video_id,
            title=title,
            category="other_history",
            include=False,
            reason=f"other_history_kw: {', '.join(other_hist_hits[:5])}",
        )

    return ClassificationResult(
        video_id=video_id,
        title=title,
        category="non_history",
        include=False,
        reason="no_history_keyword_match",
    )
