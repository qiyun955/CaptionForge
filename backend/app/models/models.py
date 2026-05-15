"""
CaptionForge - 数据模型
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text,
    ForeignKey, create_engine, event,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from ..config import DATABASE_URL

Base = declarative_base()


def generate_uuid() -> str:
    return str(uuid.uuid4())


class VideoProject(Base):
    """视频项目表"""
    __tablename__ = "video_projects"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_size = Column(Integer, nullable=False)
    duration = Column(Float, nullable=True)
    format = Column(String(20), nullable=True)
    status = Column(
        String(20), nullable=False, default="uploaded",
        comment="uploaded/extracting/transcribing/completed/failed"
    )
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # 关系
    segments = relationship("SubtitleSegment", back_populates="project", cascade="all, delete-orphan")
    tasks = relationship("TaskRecord", back_populates="project", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "filename": self.filename,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "duration": self.duration,
            "format": self.format,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class SubtitleSegment(Base):
    """字幕片段表"""
    __tablename__ = "subtitle_segments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("video_projects.id"), nullable=False)
    index = Column(Integer, nullable=False)
    start_time = Column(Float, nullable=False, comment="起始时间（秒，精确到毫秒）")
    end_time = Column(Float, nullable=False, comment="结束时间（秒，精确到毫秒）")
    text = Column(Text, nullable=False, default="")
    confidence = Column(Float, nullable=False, default=1.0, comment="识别置信度（0-1）")
    is_edited = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # 关系
    project = relationship("VideoProject", back_populates="segments")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "project_id": self.project_id,
            "index": self.index,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "text": self.text,
            "confidence": self.confidence,
            "is_edited": self.is_edited,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class TaskRecord(Base):
    """任务记录表"""
    __tablename__ = "task_records"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("video_projects.id"), nullable=False)
    task_type = Column(
        String(30), nullable=False,
        comment="audio_extract/speech_recognize"
    )
    status = Column(
        String(20), nullable=False, default="pending",
        comment="pending/processing/completed/failed"
    )
    progress = Column(Integer, nullable=False, default=0, comment="进度百分比 0-100")
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    # 关系
    project = relationship("VideoProject", back_populates="tasks")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "project_id": self.project_id,
            "task_type": self.task_type,
            "status": self.status,
            "progress": self.progress,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


# 数据库引擎和会话
# SQLite: 启用 WAL 模式支持多线程并发读写，check_same_thread 允许跨线程使用
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    pool_pre_ping=True,
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_conn, connection_record):
    """为每个新连接设置 SQLite WAL 模式，允许并发读写"""
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")  # 等待 5 秒而非立即报错
    cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """初始化数据库表"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """获取数据库会话（依赖注入）"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
