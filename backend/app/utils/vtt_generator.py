"""
CaptionForge - VTT 文件生成器
"""
from ..models.models import SubtitleSegment


def format_vtt_time(seconds: float) -> str:
    """秒数 → VTT 时间码 (HH:MM:SS.mmm)"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int(round((seconds % 1) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def generate_vtt(segments: list[SubtitleSegment]) -> str:
    """
    根据字幕片段生成 VTT 格式内容
    """
    sorted_segments = sorted(segments, key=lambda s: s.index)
    lines = ["WEBVTT", ""]

    for seg in sorted_segments:
        start = format_vtt_time(seg.start_time)
        end = format_vtt_time(seg.end_time)
        lines.append(f"{start} --> {end}")
        lines.append(seg.text)
        lines.append("")  # 空行分隔

    return "\n".join(lines)
