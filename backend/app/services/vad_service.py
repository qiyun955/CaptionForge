"""
CaptionForge - VAD（语音活动检测）预处理工具
使用 Silero VAD 或简单能量检测，过滤静音段
"""
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)


def detect_speech_segments_silero(
    audio_path: str,
    min_speech_duration: float = 0.5,
    min_silence_duration: float = 0.3,
) -> list[dict]:
    """
    使用 Silero VAD 检测语音段
    返回: [{"start": float, "end": float}, ...]

    注意：需要安装 torch 和 torchaudio
    """
    try:
        import torch
        import torchaudio
    except ImportError:
        logger.warning("torch/torchaudio 未安装，无法使用 Silero VAD，回退到简单模式")
        return detect_speech_segments_simple(audio_path)

    model, utils = torch.hub.load(
        repo_or_dir="snakers4/silero-vad",
        model="silero_vad",
        trust_repo=True,
    )

    (get_speech_timestamps, _, read_audio, _, _) = utils

    wav = read_audio(audio_path)
    speech_timestamps = get_speech_timestamps(
        wav,
        model,
        min_speech_duration_ms=int(min_speech_duration * 1000),
        min_silence_duration_ms=int(min_silence_duration * 1000),
    )

    # 转换采样率对应的秒数
    sample_rate = 16000
    segments = []
    for ts in speech_timestamps:
        start_sec = ts["start"] / sample_rate
        end_sec = ts["end"] / sample_rate
        segments.append({"start": round(start_sec, 3), "end": round(end_sec, 3)})

    logger.info(f"Silero VAD 检测到 {len(segments)} 个语音段")
    return segments


def detect_speech_segments_simple(
    audio_path: str,
) -> list[dict]:
    """
    简单模式：直接返回整个音频作为一个语音段
    作为 VAD 不可用时的回退方案
    """
    try:
        from ..utils.ffmpeg_utils import get_video_metadata

        # 获取音频时长
        metadata = get_video_metadata(audio_path)
        duration = metadata.get("duration", 0)

        if duration <= 0:
            logger.warning("无法获取音频时长")
            return []

        return [{"start": 0.0, "end": round(duration, 3)}]

    except Exception as e:
        logger.error(f"简单语音检测失败: {e}")
        return []
