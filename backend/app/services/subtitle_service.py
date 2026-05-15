"""
CaptionForge - 字幕 CRUD 服务
"""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from ..models.models import SubtitleSegment, VideoProject, generate_uuid


class SubtitleService:
    """字幕管理服务"""

    def __init__(self, db: Session):
        self.db = db

    def get_subtitles(self, project_id: str) -> list[SubtitleSegment]:
        """获取视频的所有字幕片段"""
        return (
            self.db.query(SubtitleSegment)
            .filter(SubtitleSegment.project_id == project_id)
            .order_by(SubtitleSegment.index)
            .all()
        )

    def get_segment(self, segment_id: str) -> SubtitleSegment | None:
        """获取单条字幕"""
        return self.db.query(SubtitleSegment).filter(SubtitleSegment.id == segment_id).first()

    def update_segment(
        self,
        segment_id: str,
        text: Optional[str] = None,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
    ) -> SubtitleSegment | None:
        """修改单条字幕"""
        segment = self.get_segment(segment_id)
        if not segment:
            return None

        if text is not None:
            segment.text = text
            segment.is_edited = True
        if start_time is not None:
            segment.start_time = start_time
            segment.is_edited = True
        if end_time is not None:
            segment.end_time = end_time
            segment.is_edited = True

        segment.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(segment)
        return segment

    def add_segment(
        self,
        project_id: str,
        start_time: float,
        end_time: float,
        text: str,
    ) -> SubtitleSegment:
        """新增字幕片段"""
        # 获取当前最大序号
        existing = self.get_subtitles(project_id)
        max_index = max((s.index for s in existing), default=0)

        segment = SubtitleSegment(
            id=generate_uuid(),
            project_id=project_id,
            index=max_index + 1,
            start_time=start_time,
            end_time=end_time,
            text=text,
            confidence=1.0,  # 手动添加置信度为 1
            is_edited=True,
        )
        self.db.add(segment)
        self.db.commit()
        self.db.refresh(segment)
        return segment

    def delete_segment(self, segment_id: str) -> bool:
        """删除单条字幕"""
        segment = self.get_segment(segment_id)
        if not segment:
            return False

        self.db.delete(segment)
        self.db.commit()
        return True

    def batch_update_time_offset(
        self, project_id: str, time_offset: float
    ) -> list[SubtitleSegment]:
        """批量调整字幕时间偏移"""
        segments = self.get_subtitles(project_id)
        for seg in segments:
            seg.start_time = max(0, seg.start_time + time_offset)
            seg.end_time = max(0, seg.end_time + time_offset)
            seg.is_edited = True
            seg.updated_at = datetime.now(timezone.utc)

        self.db.commit()
        return self.get_subtitles(project_id)

    def save_whisper_results(
        self, project_id: str, segments_data: list[dict]
    ) -> list[SubtitleSegment]:
        """
        保存 Whisper 识别结果
        segments_data: [{"start": float, "end": float, "text": str, "confidence": float}]
        """
        # 清除旧字幕（如果有）
        existing = self.get_subtitles(project_id)
        for seg in existing:
            self.db.delete(seg)

        # 创建新字幕
        new_segments = []
        for i, seg_data in enumerate(segments_data, 1):
            segment = SubtitleSegment(
                id=generate_uuid(),
                project_id=project_id,
                index=i,
                start_time=round(seg_data["start"], 3),
                end_time=round(seg_data["end"], 3),
                text=seg_data["text"].strip(),
                confidence=seg_data.get("confidence", 1.0),
                is_edited=False,
            )
            self.db.add(segment)
            new_segments.append(segment)

        self.db.commit()
        for seg in new_segments:
            self.db.refresh(seg)

        return new_segments
