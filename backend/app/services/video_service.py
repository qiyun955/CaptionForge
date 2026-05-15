"""
CaptionForge - 视频管理服务
"""
import os
import uuid
from datetime import datetime, timezone
import shutil
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from ..config import UPLOAD_DIR, CHUNK_SIZE, MAX_FILE_SIZE, ALLOWED_VIDEO_FORMATS
from ..models.models import VideoProject, generate_uuid
from ..utils.ffmpeg_utils import get_video_metadata, check_ffmpeg_available


class VideoService:
    """视频管理服务"""

    def __init__(self, db: Session):
        self.db = db

    def init_upload(self, filename: str, file_size: int, mime_type: str) -> dict:
        """初始化分片上传"""
        # 校验文件格式
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_VIDEO_FORMATS:
            raise ValueError(f"不支持的文件格式 {ext}，支持: {', '.join(sorted(ALLOWED_VIDEO_FORMATS))}")

        # 校验文件大小
        if file_size > MAX_FILE_SIZE:
            raise ValueError(f"文件大小超过 2GB 限制")

        # 校验文件大小不为0
        if file_size <= 0:
            raise ValueError("文件大小不能为0")

        # 生成上传 ID 和临时目录
        upload_id = generate_uuid()
        temp_dir = UPLOAD_DIR / "temp" / upload_id
        temp_dir.mkdir(parents=True, exist_ok=True)

        # 保存上传元信息
        meta_path = temp_dir / "meta.txt"
        with open(meta_path, "w", encoding="utf-8") as f:
            f.write(f"{filename}\n{file_size}\n{mime_type}\n{ext}")

        total_chunks = (file_size + CHUNK_SIZE - 1) // CHUNK_SIZE

        return {
            "upload_id": upload_id,
            "chunk_size": CHUNK_SIZE,
            "total_chunks": total_chunks,
        }

    def upload_chunk(self, upload_id: str, chunk_index: int, chunk_data: bytes) -> bool:
        """上传单个分片"""
        temp_dir = UPLOAD_DIR / "temp" / upload_id
        if not temp_dir.exists():
            raise FileNotFoundError("上传会话不存在，请重新初始化上传")

        chunk_path = temp_dir / f"chunk_{chunk_index}"
        with open(chunk_path, "wb") as f:
            f.write(chunk_data)

        return True

    def complete_upload(self, upload_id: str) -> VideoProject:
        """合并分片，完成上传"""
        temp_dir = UPLOAD_DIR / "temp" / upload_id
        if not temp_dir.exists():
            raise FileNotFoundError("上传会话不存在")

        # 读取元信息
        meta_path = temp_dir / "meta.txt"
        with open(meta_path, "r", encoding="utf-8") as f:
            lines = f.read().strip().split("\n")
            filename = lines[0]
            file_size = int(lines[1])
            # mime_type = lines[2]
            ext = lines[3]

        # 合并分片
        project_id = generate_uuid()
        date_dir = datetime.now().strftime("%Y/%m/%d")
        store_dir = UPLOAD_DIR / date_dir
        store_dir.mkdir(parents=True, exist_ok=True)

        file_path = store_dir / f"{project_id}{ext}"

        # 按序合并所有分片
        chunk_files = sorted(
            temp_dir.glob("chunk_*"),
            key=lambda p: int(p.name.split("_")[1]),
        )

        with open(file_path, "wb") as out_f:
            for chunk_file in chunk_files:
                with open(chunk_file, "rb") as in_f:
                    shutil.copyfileobj(in_f, out_f)

        # 清理临时文件
        shutil.rmtree(temp_dir, ignore_errors=True)

        # 获取视频元数据
        duration = None
        format_name = None
        try:
            if check_ffmpeg_available():
                metadata = get_video_metadata(str(file_path))
                duration = metadata.get("duration")
                format_name = metadata.get("format")
                if not metadata.get("has_audio"):
                    # 删除已上传的无音轨视频文件
                    os.remove(file_path)
                    raise ValueError("该视频无音轨，无法生成字幕")
        except ValueError:
            raise
        except Exception:
            pass  # 元数据获取失败不影响上传

        # 创建数据库记录
        project = VideoProject(
            id=project_id,
            filename=filename,
            file_path=str(file_path),
            file_size=file_size,
            duration=duration,
            format=format_name,
            status="uploaded",
        )
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)

        return project

    def get_video(self, video_id: str) -> VideoProject | None:
        """获取视频项目"""
        return self.db.query(VideoProject).filter(VideoProject.id == video_id).first()

    def list_videos(self) -> list[VideoProject]:
        """获取视频列表"""
        return self.db.query(VideoProject).order_by(VideoProject.created_at.desc()).all()

    def delete_video(self, video_id: str) -> bool:
        """删除视频及关联数据"""
        project = self.get_video(video_id)
        if not project:
            return False

        # 删除文件
        if os.path.exists(project.file_path):
            os.remove(project.file_path)

        # 删除关联音频临时文件
        audio_path = project.file_path.rsplit(".", 1)[0] + "_audio.wav"
        if os.path.exists(audio_path):
            os.remove(audio_path)

        # 删除数据库记录（级联删除字幕和任务）
        self.db.delete(project)
        self.db.commit()
        return True

    def update_status(self, video_id: str, status: str) -> VideoProject | None:
        """更新视频状态"""
        project = self.get_video(video_id)
        if project:
            project.status = status
            project.updated_at = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(project)
        return project
