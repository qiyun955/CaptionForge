"""
测试：视频管理服务
"""
import pytest
from unittest.mock import patch, MagicMock

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.models import Base, VideoProject
from app.services.video_service import VideoService


# 测试数据库（使用内存数据库，避免 Windows 文件锁问题）
TEST_DB_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db():
    """创建测试数据库会话"""
    Base.metadata.create_all(bind=engine)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def video_service(db):
    return VideoService(db)


class TestVideoService:
    """视频服务测试"""

    def test_init_upload_valid_file(self, video_service):
        """测试：正常文件初始化上传"""
        result = video_service.init_upload("test.mp4", 1024, "video/mp4")
        assert result["upload_id"] is not None
        assert result["chunk_size"] > 0
        assert result["total_chunks"] > 0

    def test_init_upload_invalid_format(self, video_service):
        """测试：不支持的视频格式"""
        with pytest.raises(ValueError, match="不支持的文件格式"):
            video_service.init_upload("test.exe", 1024, "application/exe")

    def test_init_upload_file_too_large(self, video_service):
        """测试：文件大小超限"""
        with pytest.raises(ValueError, match="文件大小超过"):
            video_service.init_upload("test.mp4", 3 * 1024 * 1024 * 1024, "video/mp4")

    def test_get_video_not_found(self, video_service):
        """测试：获取不存在的视频"""
        result = video_service.get_video("non-existent-id")
        assert result is None

    def test_list_videos_empty(self, video_service):
        """测试：空视频列表"""
        result = video_service.list_videos()
        assert result == []

    def test_update_status(self, video_service, db):
        """测试：更新视频状态"""
        # 创建测试视频记录
        project = VideoProject(
            filename="test.mp4",
            file_path="/tmp/test.mp4",
            file_size=1024,
            status="uploaded",
        )
        db.add(project)
        db.commit()

        updated = video_service.update_status(project.id, "extracting")
        assert updated.status == "extracting"
