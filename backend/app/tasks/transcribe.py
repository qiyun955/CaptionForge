"""
CaptionForge - 异步任务：音频提取 + 语音识别
"""
import os
import logging
from datetime import datetime, timezone

try:
    from celery import shared_task
    HAS_CELERY = True
except ImportError:
    HAS_CELERY = False
    # 提供一个 dummy decorator，让 @shared_task 不报错
    def shared_task(**kwargs):
        def decorator(func):
            return func
        return decorator

from sqlalchemy.orm import Session

from ..models.models import VideoProject, TaskRecord, SessionLocal, generate_uuid
from ..services.audio_service import AudioService
from ..services.subtitle_service import SubtitleService
from ..services.transcription_service import get_transcription_service
from ..config import WHISPER_MODEL, WHISPER_LANGUAGE, WHISPER_DEVICE, WHISPER_INITIAL_PROMPT

logger = logging.getLogger(__name__)


def _create_task_record(db: Session, project_id: str, task_type: str) -> TaskRecord:
    """创建任务记录"""
    record = TaskRecord(
        id=generate_uuid(),
        project_id=project_id,
        task_type=task_type,
        status="pending",
        progress=0,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def _update_task_record(
    db: Session, record_id: str, status: str = None, progress: int = None,
    error_message: str = None
):
    """更新任务记录（带 SQLite 锁重试）"""
    import time as _time

    for attempt in range(3):
        try:
            record = db.query(TaskRecord).filter(TaskRecord.id == record_id).first()
            if not record:
                return

            if status:
                record.status = status
            if progress is not None:
                record.progress = progress
            if error_message:
                record.error_message = error_message

            if status == "processing" and not record.started_at:
                record.started_at = datetime.now(timezone.utc)
            if status in ("completed", "failed"):
                record.completed_at = datetime.now(timezone.utc)

            db.commit()
            return
        except Exception as e:
            db.rollback()
            if attempt < 2:
                _time.sleep(0.1 * (attempt + 1))
            else:
                logger.warning(f"更新任务记录失败 (id={record_id}): {e}")


def _update_project_status(db: Session, project_id: str, status: str):
    """更新视频项目状态（带 SQLite 锁重试）"""
    import time as _time

    for attempt in range(3):
        try:
            project = db.query(VideoProject).filter(VideoProject.id == project_id).first()
            if project:
                project.status = status
                project.updated_at = datetime.now(timezone.utc)
                db.commit()
            return
        except Exception as e:
            db.rollback()
            if attempt < 2:
                _time.sleep(0.1 * (attempt + 1))
            else:
                logger.warning(f"更新项目状态失败 (id={project_id}): {e}")


@shared_task(bind=True, name="transcribe_video")
def transcribe_video_task(self, project_id: str):
    """
    完整的字幕生成任务（Celery异步模式）：音频提取 → 语音识别 → 保存结果
    """
    return _execute_transcribe(project_id)


def run_transcribe_sync(project_id: str):
    """
    同步执行字幕生成任务（无需Redis/Celery）
    在后台线程中调用，逻辑与异步版本完全一致
    """
    return _execute_transcribe(project_id)


def _execute_transcribe(project_id: str):
    db = SessionLocal()

    try:
        project = db.query(VideoProject).filter(VideoProject.id == project_id).first()
        if not project:
            raise ValueError(f"视频项目不存在: {project_id}")

        # ======== 阶段1：音频提取 ========
        _update_project_status(db, project_id, "extracting")

        extract_record = _create_task_record(db, project_id, "audio_extract")
        _update_task_record(db, extract_record.id, status="processing", progress=5)

        # 定义 FFmpeg 提取进度回调：将 FFmpeg 的 0-100 映射到提取阶段的 5-95
        # 节流：至少变化 3% 才写入数据库，减少 SQLite 写入压力
        _last_db_progress = [5]  # 用列表包装以允许闭包修改

        def _on_extract_progress(ffmpeg_pct: int):
            # FFmpeg 进度 0-100 → 提取任务进度 5-95
            task_progress = max(5, min(95, int(5 + ffmpeg_pct * 0.9)))
            if task_progress - _last_db_progress[0] >= 3:
                _last_db_progress[0] = task_progress
                _update_task_record(db, extract_record.id, progress=task_progress)

        try:
            audio_path = AudioService.extract_audio_from_video(
                project.file_path,
                progress_callback=_on_extract_progress,
            )
            _update_task_record(db, extract_record.id, status="completed", progress=100)
        except ValueError as e:
            # 无音轨等业务错误
            _update_task_record(db, extract_record.id, status="failed", error_message=str(e))
            _update_project_status(db, project_id, "failed")
            return {"status": "failed", "error": str(e)}
        except Exception as e:
            _update_task_record(db, extract_record.id, status="failed", error_message=f"音频提取失败: {str(e)}")
            _update_project_status(db, project_id, "failed")
            return {"status": "failed", "error": f"音频提取失败: {str(e)}"}

        # ======== 阶段2：语音识别 ========
        _update_project_status(db, project_id, "transcribing")

        transcribe_record = _create_task_record(db, project_id, "speech_recognize")
        _update_task_record(db, transcribe_record.id, status="processing", progress=5)

        try:
            # 加载模型阶段 (5% → 20%)
            _update_task_record(db, transcribe_record.id, progress=10)
            logger.info(f"开始加载 Whisper 模型: {WHISPER_MODEL}")

            service = get_transcription_service()
            _update_task_record(db, transcribe_record.id, progress=20)
            logger.info("Whisper 模型加载完成，开始语音识别")

            # 语音识别阶段 (20% → 70%)
            _update_task_record(db, transcribe_record.id, progress=25)
            segments_data = service.transcribe(
                audio_path=audio_path,
                model_name=WHISPER_MODEL,
                language=WHISPER_LANGUAGE,
                device=WHISPER_DEVICE,
                initial_prompt=WHISPER_INITIAL_PROMPT,
            )

            _update_task_record(db, transcribe_record.id, progress=70)
            logger.info(f"语音识别完成: {len(segments_data)} 个片段，开始保存")

            # ======== 阶段3：保存结果 ========
            subtitle_service = SubtitleService(db)
            subtitle_service.save_whisper_results(project_id, segments_data)

            _update_task_record(db, transcribe_record.id, progress=95)

            # 清理临时音频文件
            if os.path.exists(audio_path):
                os.remove(audio_path)

            _update_task_record(db, transcribe_record.id, status="completed", progress=100)
            _update_project_status(db, project_id, "completed")

            logger.info(f"字幕生成完成: project_id={project_id}, segments={len(segments_data)}")
            return {"status": "completed", "segments_count": len(segments_data)}

        except Exception as e:
            _update_task_record(
                db, transcribe_record.id,
                status="failed",
                error_message=f"语音识别失败: {str(e)}"
            )
            _update_project_status(db, project_id, "failed")

            logger.error(f"语音识别失败: project_id={project_id}, error={str(e)}")
            return {"status": "failed", "error": f"语音识别失败: {str(e)}"}

    except Exception as e:
        logger.error(f"任务执行异常: {str(e)}")
        _update_project_status(db, project_id, "failed")
        return {"status": "failed", "error": str(e)}

    finally:
        db.close()
