"""
CaptionForge - 字幕导出 API 路由
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import io

from ..models.models import get_db
from ..services.subtitle_service import SubtitleService
from ..utils.srt_generator import generate_srt
from ..utils.vtt_generator import generate_vtt

router = APIRouter(prefix="/api", tags=["字幕导出"])


def _error_response(code: str, message: str, status_code: int = 400):
    raise HTTPException(status_code=status_code, detail={"code": code, "message": message})


@router.get("/videos/{video_id}/export")
async def export_subtitles(
    video_id: str,
    format: str = "srt",
    db: Session = Depends(get_db),
):
    """导出字幕文件（SRT / VTT）"""
    if format not in ("srt", "vtt"):
        _error_response("INVALID_FORMAT", "不支持的字幕格式，仅支持 srt 和 vtt")

    service = SubtitleService(db)
    segments = service.get_subtitles(video_id)

    if not segments:
        _error_response("NO_SUBTITLES", "该视频暂无字幕数据")

    # 生成字幕内容
    if format == "srt":
        content = generate_srt(segments)
        media_type = "text/srt"
        filename_suffix = ".srt"
    else:
        content = generate_vtt(segments)
        media_type = "text/vtt"
        filename_suffix = ".vtt"

    # 以流式响应返回文件
    buffer = io.BytesIO(content.encode("utf-8"))

    return StreamingResponse(
        buffer,
        media_type=media_type,
        headers={
            "Content-Disposition": f"attachment; filename=subtitles{filename_suffix}",
        },
    )
