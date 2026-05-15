"""
CaptionForge - 视频相关 API 路由
"""
import os
import logging
import threading
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from ..models.models import get_db, VideoProject, TaskRecord
from ..services.video_service import VideoService
from ..tasks.transcribe import transcribe_video_task, run_transcribe_sync

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/videos", tags=["视频管理"])


def _error_response(code: str, message: str, status_code: int = 400):
    """统一错误响应"""
    raise HTTPException(status_code=status_code, detail={"code": code, "message": message})


# ==================== 视频上传 ====================

@router.post("/upload")
async def init_upload(
    filename: str = Form(...),
    file_size: int = Form(...),
    mime_type: str = Form("video/mp4"),
    db: Session = Depends(get_db),
):
    """初始化分片上传"""
    try:
        service = VideoService(db)
        result = service.init_upload(filename, file_size, mime_type)
        return {"code": "SUCCESS", "data": result, "message": "上传初始化成功"}
    except ValueError as e:
        _error_response("INVALID_FILE", str(e))


@router.post("/upload/chunk")
async def upload_chunk(
    upload_id: str = Form(...),
    chunk_index: int = Form(...),
    chunk: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """上传单个分片"""
    try:
        service = VideoService(db)
        chunk_data = await chunk.read()
        service.upload_chunk(upload_id, chunk_index, chunk_data)
        return {
            "code": "SUCCESS",
            "data": {"chunk_index": chunk_index, "received": True},
            "message": "分片上传成功",
        }
    except FileNotFoundError as e:
        _error_response("UPLOAD_SESSION_NOT_FOUND", str(e), 404)


@router.post("/upload/complete")
async def complete_upload(
    upload_id: str,
    db: Session = Depends(get_db),
):
    """完成上传，合并分片"""
    try:
        service = VideoService(db)
        project = service.complete_upload(upload_id)
        return {
            "code": "SUCCESS",
            "data": project.to_dict(),
            "message": "上传完成",
        }
    except FileNotFoundError as e:
        _error_response("UPLOAD_SESSION_NOT_FOUND", str(e), 404)
    except ValueError as e:
        _error_response("VIDEO_NO_AUDIO_TRACK", str(e))


# ==================== 视频管理 ====================

@router.get("")
async def list_videos(db: Session = Depends(get_db)):
    """获取视频列表"""
    service = VideoService(db)
    videos = service.list_videos()
    return {
        "code": "SUCCESS",
        "data": [v.to_dict() for v in videos],
        "message": "获取成功",
    }


@router.get("/{video_id}")
async def get_video(video_id: str, db: Session = Depends(get_db)):
    """获取视频详情"""
    service = VideoService(db)
    video = service.get_video(video_id)
    if not video:
        _error_response("VIDEO_NOT_FOUND", "视频不存在", 404)
    return {"code": "SUCCESS", "data": video.to_dict(), "message": "获取成功"}


@router.delete("/{video_id}")
async def delete_video(video_id: str, db: Session = Depends(get_db)):
    """删除视频"""
    service = VideoService(db)
    if not service.delete_video(video_id):
        _error_response("VIDEO_NOT_FOUND", "视频不存在", 404)
    return {"code": "SUCCESS", "message": "删除成功"}


# ==================== 字幕生成 ====================

@router.post("/{video_id}/transcribe")
async def start_transcription(video_id: str, db: Session = Depends(get_db)):
    """触发字幕生成"""
    service = VideoService(db)
    video = service.get_video(video_id)
    if not video:
        _error_response("VIDEO_NOT_FOUND", "视频不存在", 404)

    if video.status in ("extracting", "transcribing"):
        _error_response("ALREADY_PROCESSING", "该视频正在处理中，请勿重复提交")

    # 更新状态
    service.update_status(video_id, "extracting")

    # 判断使用同步还是异步模式
    from ..config import TRANSCRIBE_MODE
    mode = TRANSCRIBE_MODE

    if mode == "auto":
        # 自动检测 Redis 是否可用
        try:
            import redis
            from ..config import CELERY_BROKER_URL
            r = redis.from_url(CELERY_BROKER_URL)
            r.ping()
            mode = "async"
        except Exception:
            mode = "sync"
            logger.info("Redis 不可用，自动切换到同步转录模式")

    if mode == "async":
        try:
            transcribe_video_task.delay(video_id)
        except Exception as e:
            service.update_status(video_id, "failed")
            error_msg = str(e)
            if "Connection refused" in error_msg or "redis" in error_msg.lower():
                _error_response(
                    "REDIS_UNAVAILABLE",
                    "任务队列服务（Redis）未启动，请先启动 Redis 服务后再试",
                )
            raise
    else:
        # 同步模式：在线程中执行转录，避免阻塞 API
        def _run_sync():
            run_transcribe_sync(video_id)
        thread = threading.Thread(target=_run_sync, daemon=True)
        thread.start()

    return {"code": "SUCCESS", "message": "字幕生成任务已启动", "mode": mode}


@router.get("/{video_id}/status")
async def get_transcription_status(video_id: str, db: Session = Depends(get_db)):
    """获取字幕生成进度"""
    service = VideoService(db)
    video = service.get_video(video_id)
    if not video:
        _error_response("VIDEO_NOT_FOUND", "视频不存在", 404)

    # 查询任务记录（按创建时间倒序，优先取最新的）
    tasks = (
        db.query(TaskRecord)
        .filter(TaskRecord.project_id == video_id)
        .order_by(TaskRecord.created_at.desc())
        .all()
    )

    progress = 0
    message = ""

    if video.status == "uploaded":
        progress = 0
        message = "等待处理"
    elif video.status == "extracting":
        # 音频提取阶段，占总进度的 0% ~ 30%
        # 取最新的 audio_extract 任务（优先 processing > completed > failed）
        extract_tasks = [t for t in tasks if t.task_type == "audio_extract"]
        extract_task = _pick_active_task(extract_tasks)
        if extract_task:
            # 将提取任务的 0-100 进度映射到总进度的 0-30
            progress = int(extract_task.progress * 0.3)
        else:
            progress = 3
        message = "正在提取音频..."
    elif video.status == "transcribing":
        # 语音识别阶段，占总进度的 30% ~ 100%
        extract_tasks = [t for t in tasks if t.task_type == "audio_extract"]
        transcribe_tasks = [t for t in tasks if t.task_type == "speech_recognize"]

        extract_task = _pick_active_task(extract_tasks)
        transcribe_task = _pick_active_task(transcribe_tasks)

        # 音频提取已完成，占 30%
        extract_done = 30 if (extract_task and extract_task.status == "completed") else 15
        # 语音识别进度映射到 30-100 的范围
        transcribe_pct = transcribe_task.progress if transcribe_task else 0
        progress = extract_done + int(transcribe_pct * 0.7)

        # 根据转录进度细分提示信息
        if transcribe_pct <= 10:
            message = "正在加载语音识别模型，请稍候..."
        elif transcribe_pct <= 25:
            message = "正在识别语音（这可能需要几分钟）..."
        elif transcribe_pct <= 70:
            message = "正在识别语音..."
        elif transcribe_pct <= 95:
            message = "语音识别即将完成，正在保存结果..."
        else:
            message = "正在保存字幕数据..."
    elif video.status == "completed":
        progress = 100
        message = "字幕生成完成"
    elif video.status == "failed":
        progress = 0
        failed_task = next((t for t in tasks if t.status == "failed"), None)
        message = failed_task.error_message if failed_task else "生成失败"

    return {
        "code": "SUCCESS",
        "data": {
            "status": video.status,
            "progress": progress,
            "message": message,
        },
        "message": "获取成功",
    }


def _pick_active_task(task_list: list) -> TaskRecord | None:
    """
    从同类型的任务列表中选择最合适的任务记录
    优先级：processing > pending > completed > failed
    同优先级取最新（列表已按 created_at desc 排序）
    """
    if not task_list:
        return None

    # 按优先级查找
    for status in ("processing", "pending", "completed", "failed"):
        for t in task_list:
            if t.status == status:
                return t

    return task_list[0]


# ==================== 视频流 ====================

@router.get("/{video_id}/stream")
async def stream_video(video_id: str, db: Session = Depends(get_db)):
    """视频流播放（使用 FastAPI 的 FileResponse 或 StreamingResponse）"""
    from fastapi.responses import FileResponse

    service = VideoService(db)
    video = service.get_video(video_id)
    if not video:
        _error_response("VIDEO_NOT_FOUND", "视频不存在", 404)

    if not os.path.exists(video.file_path):
        _error_response("FILE_NOT_FOUND", "视频文件不存在", 404)

    return FileResponse(
        video.file_path,
        media_type="video/mp4",
        filename=video.filename,
    )
