"""
CaptionForge - Pydantic 请求/响应模型
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ==================== 通用响应 ====================

class ApiResponse(BaseModel):
    code: str = "SUCCESS"
    message: str = "操作成功"
    data: Optional[dict | list] = None


# ==================== 视频上传 ====================

class UploadInitRequest(BaseModel):
    filename: str
    file_size: int = Field(gt=0, description="文件大小（字节）")
    mime_type: str = "video/mp4"


class UploadInitResponse(BaseModel):
    upload_id: str
    chunk_size: int
    total_chunks: int


class ChunkUploadRequest(BaseModel):
    upload_id: str
    chunk_index: int = Field(ge=0)


class UploadCompleteRequest(BaseModel):
    upload_id: str


# ==================== 视频项目 ====================

class VideoProjectResponse(BaseModel):
    id: str
    filename: str
    file_path: str
    file_size: int
    duration: Optional[float] = None
    format: Optional[str] = None
    status: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ==================== 字幕片段 ====================

class SubtitleSegmentResponse(BaseModel):
    id: str
    project_id: str
    index: int
    start_time: float
    end_time: float
    text: str
    confidence: float
    is_edited: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SubtitleUpdateRequest(BaseModel):
    text: Optional[str] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None


class SubtitleCreateRequest(BaseModel):
    start_time: float = Field(ge=0)
    end_time: float = Field(ge=0)
    text: str


class BatchUpdateRequest(BaseModel):
    time_offset: Optional[float] = None
    segments: Optional[list[dict]] = None


# ==================== 任务进度 ====================

class TranscriptionProgressResponse(BaseModel):
    status: str
    progress: int = 0
    message: str = ""


# ==================== 导出 ====================

class ExportRequest(BaseModel):
    format: str = Field(pattern="^(srt|vtt)$", description="导出格式：srt 或 vtt")
