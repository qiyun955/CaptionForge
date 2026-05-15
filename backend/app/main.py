"""
CaptionForge - 视频字幕生成器
FastAPI 应用入口
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import CORS_ORIGINS
from .models.models import init_db
from .api.videos import router as videos_router
from .api.subtitles import router as subtitles_router
from .api.export import router as export_router
from .api.system import router as system_router

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("CaptionForge 启动中...")
    init_db()
    _cleanup_orphan_tasks()
    logger.info("数据库初始化完成")
    yield
    logger.info("CaptionForge 关闭")


def _cleanup_orphan_tasks():
    """清理服务重启后遗留的孤儿任务：将卡在中间状态的视频重置为可重试"""
    from .models.models import SessionLocal, VideoProject, TaskRecord
    from datetime import datetime, timezone

    db = SessionLocal()
    try:
        stuck_videos = db.query(VideoProject).filter(
            VideoProject.status.in_(['extracting', 'transcribing'])
        ).all()

        if stuck_videos:
            logger.warning(f"发现 {len(stuck_videos)} 个卡在中间状态的视频，正在重置...")

            for v in stuck_videos:
                logger.info(f"  重置视频: {v.filename} ({v.id}), 当前状态: {v.status}")
                v.status = 'uploaded'
                v.updated_at = datetime.now(timezone.utc)

                # 将未完成的任务标记为失败
                tasks = db.query(TaskRecord).filter(
                    TaskRecord.project_id == v.id,
                    TaskRecord.status.in_(['pending', 'processing'])
                ).all()
                for t in tasks:
                    t.status = 'failed'
                    t.error_message = '任务因服务重启被中断，请重新生成'
                    t.completed_at = datetime.now(timezone.utc)

            db.commit()
            logger.info("孤儿任务清理完成")
    except Exception as e:
        logger.error(f"清理孤儿任务失败: {e}")
        db.rollback()
    finally:
        db.close()


app = FastAPI(
    title="CaptionForge",
    description="视频字幕生成器 API",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 统一错误处理中间件
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理，统一返回格式"""
    logger.error(f"未处理的异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "code": "INTERNAL_ERROR",
            "message": "服务器内部错误，请稍后重试",
        },
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """业务逻辑错误"""
    return JSONResponse(
        status_code=400,
        content={
            "code": "BAD_REQUEST",
            "message": str(exc),
        },
    )


# 注册路由
app.include_router(videos_router)
app.include_router(subtitles_router)
app.include_router(export_router)
app.include_router(system_router)


@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {"code": "SUCCESS", "message": "CaptionForge 运行正常", "data": {"version": "0.1.0"}}
