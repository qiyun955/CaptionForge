"""
CaptionForge - SRT 文件生成器
"""
from ..models.models import SubtitleSegment


def format_srt_time(seconds: float) -> str:
    """秒数 → SRT 时间码 (HH:MM:SS,mmm)"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int(round((seconds % 1) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def generate_srt(segments: list[SubtitleSegment]) -> str:
    """
    根据字幕片段生成 SRT 格式内容
    """
    sorted_segments = sorted(segments, key=lambda s: s.index)
    lines = []

    for i, seg in enumerate(sorted_segments, 1):
        start = format_srt_time(seg.start_time)
        end = format_srt_time(seg.end_time)
        lines.append(f"{i}")
        lines.append(f"{start} --> {end}")
        lines.append(seg.text)
        lines.append("")  # 空行分隔

    return "\n".join(lines)
