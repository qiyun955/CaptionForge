"""
CaptionForge - 音频提取服务
"""
import os
import logging
from typing import Callable, Optional

from ..utils.ffmpeg_utils import extract_audio, get_video_metadata

logger = logging.getLogger(__name__)


class AudioService:
    """音频提取服务"""

    @staticmethod
    def extract_audio_from_video(
        video_path: str,
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> str:
        """
        从视频中提取音频
        返回: 音频文件路径

        Args:
            video_path: 视频文件路径
            progress_callback: FFmpeg 提取进度回调 (0-100)
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"视频文件不存在: {video_path}")

        # 先检查是否有音轨
        try:
            metadata = get_video_metadata(video_path)
            if not metadata.get("has_audio"):
                raise ValueError("该视频无音轨，无法生成字幕")
        except ValueError:
            raise
        except Exception as e:
            logger.warning(f"获取视频元数据失败: {e}，继续尝试提取音频")

        # 提取音频，传递进度回调
        audio_path = extract_audio(video_path, progress_callback=progress_callback)
        logger.info(f"音频提取完成: {audio_path}")

        return audio_path
