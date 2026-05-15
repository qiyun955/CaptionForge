"""
CaptionForge - 系统 API 路由
"""
from fastapi import APIRouter

from ..utils.whisper_utils import get_system_info

router = APIRouter(prefix="/api/system", tags=["系统信息"])


@router.get("/info")
async def system_info():
    """获取系统环境信息（GPU、模型、FFmpeg 状态）"""
    info = get_system_info()
    return {
        "code": "SUCCESS",
        "data": info,
        "message": "获取成功",
    }
