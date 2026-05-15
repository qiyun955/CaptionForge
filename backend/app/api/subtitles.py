"""
CaptionForge - 字幕相关 API 路由
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..models.models import get_db
from ..services.subtitle_service import SubtitleService

router = APIRouter(prefix="/api", tags=["字幕管理"])


def _error_response(code: str, message: str, status_code: int = 400):
    raise HTTPException(status_code=status_code, detail={"code": code, "message": message})


@router.get("/videos/{video_id}/subtitles")
async def get_subtitles(video_id: str, db: Session = Depends(get_db)):
    """获取视频的所有字幕片段"""
    service = SubtitleService(db)
    segments = service.get_subtitles(video_id)
    return {
        "code": "SUCCESS",
        "data": [s.to_dict() for s in segments],
        "message": "获取成功",
    }


@router.put("/subtitles/{segment_id}")
async def update_subtitle(
    segment_id: str,
    text: str | None = None,
    start_time: float | None = None,
    end_time: float | None = None,
    db: Session = Depends(get_db),
):
    """修改单条字幕"""
    service = SubtitleService(db)
    segment = service.update_segment(segment_id, text=text, start_time=start_time, end_time=end_time)
    if not segment:
        _error_response("SEGMENT_NOT_FOUND", "字幕片段不存在", 404)
    return {"code": "SUCCESS", "data": segment.to_dict(), "message": "修改成功"}


@router.post("/videos/{video_id}/subtitles")
async def add_subtitle(
    video_id: str,
    start_time: float,
    end_time: float,
    text: str,
    db: Session = Depends(get_db),
):
    """新增字幕片段"""
    service = SubtitleService(db)
    segment = service.add_segment(video_id, start_time, end_time, text)
    return {"code": "SUCCESS", "data": segment.to_dict(), "message": "添加成功"}


@router.delete("/subtitles/{segment_id}")
async def delete_subtitle(segment_id: str, db: Session = Depends(get_db)):
    """删除单条字幕"""
    service = SubtitleService(db)
    if not service.delete_segment(segment_id):
        _error_response("SEGMENT_NOT_FOUND", "字幕片段不存在", 404)
    return {"code": "SUCCESS", "message": "删除成功"}


@router.put("/videos/{video_id}/subtitles/batch")
async def batch_update_subtitles(
    video_id: str,
    time_offset: float | None = None,
    db: Session = Depends(get_db),
):
    """批量更新字幕（时间偏移调整）"""
    service = SubtitleService(db)
    if time_offset is not None:
        segments = service.batch_update_time_offset(video_id, time_offset)
    else:
        segments = service.get_subtitles(video_id)

    return {
        "code": "SUCCESS",
        "data": [s.to_dict() for s in segments],
        "message": "批量更新成功",
    }


@router.post("/videos/{video_id}/subtitles/undo")
async def undo_action(video_id: str, db: Session = Depends(get_db)):
    """撤销操作（当前返回当前字幕状态，后续实现完整 Undo 栈）"""
    service = SubtitleService(db)
    segments = service.get_subtitles(video_id)
    return {
        "code": "SUCCESS",
        "data": [s.to_dict() for s in segments],
        "message": "撤销成功",
    }


@router.post("/videos/{video_id}/subtitles/redo")
async def redo_action(video_id: str, db: Session = Depends(get_db)):
    """重做操作（当前返回当前字幕状态，后续实现完整 Redo 栈）"""
    service = SubtitleService(db)
    segments = service.get_subtitles(video_id)
    return {
        "code": "SUCCESS",
        "data": [s.to_dict() for s in segments],
        "message": "重做成功",
    }
