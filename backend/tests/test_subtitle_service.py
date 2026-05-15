"""
测试：字幕管理服务
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.models import Base, VideoProject, SubtitleSegment
from app.services.subtitle_service import SubtitleService


TEST_DB_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db():
    Base.metadata.create_all(bind=engine)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def subtitle_service(db):
    return SubtitleService(db)


@pytest.fixture
def sample_project(db):
    project = VideoProject(
        filename="test.mp4",
        file_path="/tmp/test.mp4",
        file_size=1024,
        status="completed",
    )
    db.add(project)
    db.commit()
    return project


class TestSubtitleService:
    """字幕服务测试"""

    def test_add_segment(self, subtitle_service, sample_project):
        """测试：添加字幕片段"""
        seg = subtitle_service.add_segment(
            project_id=sample_project.id,
            start_time=0.0,
            end_time=3.0,
            text="测试字幕",
        )
        assert seg.id is not None
        assert seg.text == "测试字幕"
        assert seg.index == 1
        assert seg.is_edited is True

    def test_get_subtitles_empty(self, subtitle_service, sample_project):
        """测试：获取空字幕列表"""
        result = subtitle_service.get_subtitles(sample_project.id)
        assert result == []

    def test_get_subtitles_ordered(self, subtitle_service, sample_project):
        """测试：字幕按序号排列"""
        subtitle_service.add_segment(sample_project.id, 3.0, 6.0, "第二句")
        subtitle_service.add_segment(sample_project.id, 0.0, 3.0, "第一句")

        result = subtitle_service.get_subtitles(sample_project.id)
        assert len(result) == 2
        assert result[0].index == 1
        assert result[1].index == 2

    def test_update_segment_text(self, subtitle_service, sample_project):
        """测试：修改字幕文本"""
        seg = subtitle_service.add_segment(sample_project.id, 0.0, 3.0, "原始文本")
        updated = subtitle_service.update_segment(seg.id, text="修改后文本")

        assert updated.text == "修改后文本"
        assert updated.is_edited is True

    def test_update_segment_time(self, subtitle_service, sample_project):
        """测试：修改字幕时间"""
        seg = subtitle_service.add_segment(sample_project.id, 0.0, 3.0, "测试")
        updated = subtitle_service.update_segment(seg.id, start_time=1.0, end_time=5.0)

        assert updated.start_time == 1.0
        assert updated.end_time == 5.0

    def test_delete_segment(self, subtitle_service, sample_project):
        """测试：删除字幕"""
        seg = subtitle_service.add_segment(sample_project.id, 0.0, 3.0, "删除测试")
        result = subtitle_service.delete_segment(seg.id)
        assert result is True

        # 验证已删除
        remaining = subtitle_service.get_subtitles(sample_project.id)
        assert len(remaining) == 0

    def test_delete_nonexistent_segment(self, subtitle_service):
        """测试：删除不存在的字幕"""
        result = subtitle_service.delete_segment("non-existent-id")
        assert result is False

    def test_save_whisper_results(self, subtitle_service, sample_project):
        """测试：保存 Whisper 识别结果"""
        segments_data = [
            {"start": 0.0, "end": 3.5, "text": "第一句话", "confidence": 0.95},
            {"start": 3.5, "end": 7.2, "text": "第二句话", "confidence": 0.88},
            {"start": 7.2, "end": 10.0, "text": "第三句话", "confidence": 0.72},
        ]

        result = subtitle_service.save_whisper_results(sample_project.id, segments_data)
        assert len(result) == 3
        assert result[0].text == "第一句话"
        assert result[0].confidence == 0.95
        assert result[1].index == 2
        assert result[2].confidence == 0.72

    def test_batch_update_time_offset(self, subtitle_service, sample_project):
        """测试：批量时间偏移调整"""
        subtitle_service.add_segment(sample_project.id, 1.0, 4.0, "测试1")
        subtitle_service.add_segment(sample_project.id, 5.0, 8.0, "测试2")

        result = subtitle_service.batch_update_time_offset(sample_project.id, 2.0)
        assert result[0].start_time == 3.0
        assert result[0].end_time == 6.0
        assert result[1].start_time == 7.0
