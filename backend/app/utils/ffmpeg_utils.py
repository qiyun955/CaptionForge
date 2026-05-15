"""
CaptionForge - FFmpeg 工具函数
"""
import subprocess
import json
import os
import re
import time
from typing import Optional, Callable

from ..config import FFMPEG_PATH, FFPROBE_PATH, FFMPEG_TIMEOUT, TEMP_DIR


def get_video_duration(file_path: str) -> float:
    """
    获取视频时长（秒），用于计算提取进度
    优先用 ffprobe，失败时用 ffmpeg 解析
    """
    # 尝试 ffprobe
    try:
        metadata = get_video_metadata(file_path)
        duration = metadata.get("duration", 0)
        if duration > 0:
            return duration
    except Exception:
        pass

    # ffprobe 不可用时，用 ffmpeg 快速探测时长（仅探测输入，不解码）
    cmd = [FFMPEG_PATH, "-i", file_path]
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30
        )
        # ffmpeg 在 stderr 中输出 Duration: 00:01:23.45
        match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", result.stderr)
        if match:
            hours = int(match.group(1))
            minutes = int(match.group(2))
            seconds = float(match.group(3))
            return hours * 3600 + minutes * 60 + seconds
    except Exception:
        pass

    return 0


def get_video_metadata(file_path: str) -> dict:
    """
    使用 ffprobe 获取视频元数据
    返回：时长、格式、分辨率、音轨信息等
    如果 ffprobe 不可用，返回空元数据（不阻塞后续流程）
    """
    cmd = [
        FFPROBE_PATH,
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        file_path,
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        result.check_returncode()
        probe_data = json.loads(result.stdout)
    except (FileNotFoundError, subprocess.TimeoutExpired, subprocess.CalledProcessError, json.JSONDecodeError) as e:
        # ffprobe 不可用时，返回空元数据，让流程继续
        import logging
        logging.getLogger(__name__).warning(f"FFprobe 不可用或执行失败: {e}，跳过元数据检测")
        return {
            "duration": 0,
            "format": "unknown",
            "has_audio": True,  # 假设有音轨，让后续流程尝试提取
            "audio_streams_count": 0,
            "video_streams_count": 0,
        }

    # 提取关键信息
    format_info = probe_data.get("format", {})
    streams = probe_data.get("streams", [])

    duration = float(format_info.get("duration", 0))
    format_name = format_info.get("format_name", "unknown")

    # 查找音轨
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
    has_audio = len(audio_streams) > 0

    # 查找视频轨
    video_streams = [s for s in streams if s.get("codec_type") == "video"]

    metadata = {
        "duration": duration,
        "format": format_name,
        "has_audio": has_audio,
        "audio_streams_count": len(audio_streams),
        "video_streams_count": len(video_streams),
    }

    if video_streams:
        vs = video_streams[0]
        metadata["width"] = vs.get("width")
        metadata["height"] = vs.get("height")

    if audio_streams:
        audio = audio_streams[0]
        metadata["audio_codec"] = audio.get("codec_name")
        metadata["audio_sample_rate"] = audio.get("sample_rate")

    return metadata


def extract_audio(
    video_path: str,
    output_path: Optional[str] = None,
    progress_callback: Optional[Callable[[int], None]] = None,
) -> str:
    """
    从视频中提取音频，转为 16kHz 单声道 WAV
    返回：音频文件路径

    Args:
        video_path: 视频文件路径
        output_path: 输出路径（可选）
        progress_callback: 进度回调函数，参数为 0-100 的整数进度值
    """
    if output_path is None:
        # 生成输出路径
        video_name = os.path.splitext(os.path.basename(video_path))[0]
        output_path = str(TEMP_DIR / f"{video_name}_audio.wav")

    cmd = [
        FFMPEG_PATH,
        "-i", video_path,
        "-vn",                    # 不包含视频
        "-acodec", "pcm_s16le",   # 16-bit PCM
        "-ar", "16000",           # 16kHz 采样率
        "-ac", "1",               # 单声道
        "-y",                     # 覆盖已存在文件
        "-stats",                 # 输出统计信息
        output_path,
    ]

    # 获取视频总时长，用于计算进度
    total_duration = get_video_duration(video_path)

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )

        last_reported_progress = -1
        start_time = time.time()

        # 逐行读取 stderr 解析进度
        while True:
            line = process.stderr.readline()
            if not line and process.poll() is not None:
                break

            if line and progress_callback:
                if total_duration > 0:
                    # 已知时长：根据 FFmpeg 输出时间精确计算进度
                    # 格式如: size=  12345kB time=00:01:23.45 bitrate= 123.4kbits/s speed=1.5x
                    time_match = re.search(
                        r"time=\s*(\d+):(\d+):(\d+\.?\d*)", line
                    )
                    if time_match:
                        hours = int(time_match.group(1))
                        minutes = int(time_match.group(2))
                        seconds = float(time_match.group(3))
                        current_time = hours * 3600 + minutes * 60 + seconds

                        # 计算进度百分比 (0-100)
                        progress_pct = min(
                            100, int((current_time / total_duration) * 100)
                        )

                        # 每变化至少 1% 才报告，避免过于频繁
                        if progress_pct > last_reported_progress:
                            last_reported_progress = progress_pct
                            try:
                                progress_callback(progress_pct)
                            except Exception:
                                pass  # 进度回调失败不影响主流程
                else:
                    # 未知时长：用经过时间模拟进度（最多 10 秒映射到 90%）
                    elapsed = time.time() - start_time
                    # 使用对数增长：快速到 50%，然后慢慢到 90%
                    simulated = min(90, int(50 * (1 - (0.95 ** elapsed))))
                    if simulated > last_reported_progress:
                        last_reported_progress = simulated
                        try:
                            progress_callback(simulated)
                        except Exception:
                            pass

        # 等待进程完成
        return_code = process.poll()
        if return_code is None:
            return_code = process.wait(timeout=30)

        if return_code != 0:
            stderr_output = process.stderr.read() if process.stderr else ""
            if os.path.exists(output_path):
                os.remove(output_path)
            raise RuntimeError(
                f"FFmpeg 音频提取失败 (code={return_code}): {stderr_output[-500:]}"
            )

    except subprocess.TimeoutExpired:
        process.kill()
        if os.path.exists(output_path):
            os.remove(output_path)
        raise RuntimeError("FFmpeg 音频提取超时")
    except RuntimeError:
        raise
    except Exception as e:
        if os.path.exists(output_path):
            os.remove(output_path)
        raise RuntimeError(f"FFmpeg 音频提取异常: {str(e)}")

    if not os.path.exists(output_path):
        raise RuntimeError("音频提取失败：输出文件未生成")

    # 最终报告 100% 完成
    if progress_callback and last_reported_progress < 100:
        try:
            progress_callback(100)
        except Exception:
            pass

    return output_path


def check_ffmpeg_available() -> bool:
    """检查 FFmpeg 是否可用"""
    try:
        subprocess.run(
            [FFMPEG_PATH, "-version"],
            capture_output=True,
            timeout=5,
        )
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def get_media_type(file_path: str) -> Optional[str]:
    """使用 ffprobe 检测文件实际媒体类型"""
    cmd = [
        FFPROBE_PATH,
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        file_path,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        data = json.loads(result.stdout)
        return data.get("format", {}).get("format_name")
    except Exception:
        return None
