"""
CaptionForge - Whisper 模型管理工具
处理模型下载、缓存、GPU 检测等
"""
import logging
import os

logger = logging.getLogger(__name__)

# Whisper 模型大小参考（GB）
MODEL_SIZES = {
    "tiny": 0.075,
    "base": 0.142,
    "small": 0.466,
    "medium": 1.5,
    "large-v3": 2.9,
}

# 模型所需显存参考（GB）
MODEL_GPU_MEMORY = {
    "tiny": 1,
    "base": 1,
    "small": 2,
    "medium": 5,
    "large-v3": 10,
}


def check_gpu_available() -> dict:
    """
    检测 GPU 是否可用
    返回 GPU 信息字典
    """
    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            gpu_memory = torch.cuda.get_device_properties(0).total_mem / (1024 ** 3)
            return {
                "available": True,
                "device_name": gpu_name,
                "total_memory_gb": round(gpu_memory, 1),
                "cuda_version": torch.version.cuda,
            }
        else:
            return {"available": False, "reason": "CUDA 不可用"}
    except ImportError:
        return {"available": False, "reason": "PyTorch 未安装"}
    except Exception as e:
        return {"available": False, "reason": str(e)}


def recommend_model(gpu_info: dict) -> str:
    """
    根据硬件条件推荐 Whisper 模型
    """
    if gpu_info.get("available"):
        memory = gpu_info.get("total_memory_gb", 0)
        if memory >= 10:
            return "large-v3"
        elif memory >= 5:
            return "medium"
        elif memory >= 2:
            return "small"
        else:
            return "base"
    else:
        # CPU 模式，推荐小模型
        return "small"


def get_system_info() -> dict:
    """
    获取系统环境信息（用于前端展示）
    """
    gpu_info = check_gpu_available()
    recommended = recommend_model(gpu_info)

    # 检查 FFmpeg（优先使用 imageio-ffmpeg 内嵌版本）
    ffmpeg_available = False
    try:
        from ..config import FFMPEG_PATH
        import subprocess
        result = subprocess.run([FFMPEG_PATH, "-version"], capture_output=True, timeout=5)
        ffmpeg_available = result.returncode == 0
    except Exception:
        pass

    # 检查 Whisper
    whisper_available = False
    try:
        import whisper
        whisper_available = True
    except ImportError:
        pass

    return {
        "gpu": gpu_info,
        "recommended_model": recommended,
        "ffmpeg_available": ffmpeg_available,
        "whisper_available": whisper_available,
        "model_sizes": MODEL_SIZES,
    }
