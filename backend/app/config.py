"""
CaptionForge - 视频字幕生成器 后端配置
"""
import os
from pathlib import Path

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent

# 数据库
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'caption_forge.db'}")

# Redis
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# 文件存储
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))
TEMP_DIR = Path(os.getenv("TEMP_DIR", str(BASE_DIR / "temp")))
MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024  # 2GB
CHUNK_SIZE = 5 * 1024 * 1024  # 5MB
ALLOWED_VIDEO_FORMATS = {".mp4", ".avi", ".mkv", ".mov", ".webm", ".flv", ".wmv", ".m4v", ".mpg", ".mpeg"}

# FFmpeg - 优先使用 imageio-ffmpeg 内嵌版本，否则回退到系统 PATH
def _find_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, Exception):
        return "ffmpeg"

FFMPEG_PATH = os.getenv("FFMPEG_PATH", _find_ffmpeg())
FFPROBE_PATH = os.getenv("FFPROBE_PATH", "ffprobe")
FFMPEG_TIMEOUT = int(os.getenv("FFMPEG_TIMEOUT", "600"))  # 10分钟超时


def _ensure_ffmpeg_in_path():
    """
    确保 `ffmpeg` 命令在系统 PATH 中可用。
    imageio-ffmpeg 的二进制文件名是 ffmpeg-win-x86_64-v7.1.exe，
    openai-whisper 内部硬编码调用 "ffmpeg" 命令，无法识别此名称。
    解决方案：将 imageio-ffmpeg 二进制复制/链接为 ffmpeg.exe 并加入 PATH。
    """
    if FFMPEG_PATH == "ffmpeg":
        return  # 系统已自带 ffmpeg

    ffmpeg_dir = os.path.dirname(FFMPEG_PATH)
    ffmpeg_alias = os.path.join(ffmpeg_dir, "ffmpeg.exe")

    # 如果 ffmpeg.exe 别名不存在，从 imageio-ffmpeg 的实际文件创建
    if not os.path.exists(ffmpeg_alias):
        try:
            import shutil
            shutil.copy2(FFMPEG_PATH, ffmpeg_alias)
            logger_msg = f"已创建 ffmpeg.exe 别名: {ffmpeg_alias}"
        except Exception as e:
            # 复制失败时尝试符号链接
            try:
                os.symlink(FFMPEG_PATH, ffmpeg_alias)
                logger_msg = f"已创建 ffmpeg.exe 符号链接: {ffmpeg_alias}"
            except Exception:
                logger_msg = None
                pass

    # 将 ffmpeg 所在目录加入 PATH（最前面，优先级最高）
    if ffmpeg_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
        import logging
        logging.getLogger(__name__).info(f"已将 ffmpeg 目录加入 PATH: {ffmpeg_dir}")


# 启动时自动执行
_ensure_ffmpeg_in_path()

# Whisper
# CPU 推荐 tiny/base/small，GPU 可用 medium/large-v3
# small 对中文效果好且 CPU 可接受，medium/large 在 CPU 上极慢
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")  # tiny/base/small/medium/large-v3
WHISPER_LANGUAGE = os.getenv("WHISPER_LANGUAGE", "zh")  # 默认中文
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")  # cuda / cpu
WHISPER_INITIAL_PROMPT = os.getenv(
    "WHISPER_INITIAL_PROMPT",
    "以下是普通话的句子。"
)

# Celery
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")

# 转录模式: auto(自动检测) / sync(同步，无需Redis) / async(Celery异步)
TRANSCRIBE_MODE = os.getenv("TRANSCRIBE_MODE", "auto")

# CORS
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")

# 确保目录存在
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
TEMP_DIR.mkdir(parents=True, exist_ok=True)
