"""
测试：SRT/VTT 格式生成器
"""
from app.utils.srt_generator import generate_srt, format_srt_time
from app.utils.vtt_generator import generate_vtt, format_vtt_time


class MockSegment:
    """模拟字幕片段"""
    def __init__(self, index, start_time, end_time, text):
        self.index = index
        self.start_time = start_time
        self.end_time = end_time
        self.text = text


class TestSrtTimeFormat:
    """SRT 时间格式测试"""

    def test_zero(self):
        assert format_srt_time(0.0) == "00:00:00,000"

    def test_simple_seconds(self):
        assert format_srt_time(5.5) == "00:00:05,500"

    def test_minutes(self):
        assert format_srt_time(125.123) == "00:02:05,123"

    def test_hours(self):
        assert format_srt_time(3661.999) == "01:01:01,999"


class TestVttTimeFormat:
    """VTT 时间格式测试"""

    def test_zero(self):
        assert format_vtt_time(0.0) == "00:00:00.000"

    def test_separator_is_dot(self):
        """VTT 使用点号而非逗号"""
        result = format_vtt_time(5.5)
        assert "." in result
        assert "," not in result


class TestSrtGeneration:
    """SRT 文件生成测试"""

    def test_single_segment(self):
        segments = [MockSegment(1, 0.0, 3.5, "测试字幕")]
        srt = generate_srt(segments)
        assert "1\n" in srt
        assert "00:00:00,000 --> 00:00:03,500" in srt
        assert "测试字幕" in srt

    def test_multiple_segments(self):
        segments = [
            MockSegment(1, 0.0, 3.5, "第一句"),
            MockSegment(2, 3.5, 7.0, "第二句"),
        ]
        srt = generate_srt(segments)
        assert "1\n" in srt
        assert "2\n" in srt
        assert "第一句" in srt
        assert "第二句" in srt


class TestVttGeneration:
    """VTT 文件生成测试"""

    def test_header(self):
        segments = [MockSegment(1, 0.0, 3.5, "测试")]
        vtt = generate_vTT(segments)
        assert vtt.startswith("WEBVTT")

    def test_time_format(self):
        segments = [MockSegment(1, 1.5, 5.0, "测试")]
        vtt = generate_vtt(segments)
        assert "00:00:01.500 --> 00:00:05.000" in vtt


# 修复上面测试的拼写错误
def generate_vTT(segments):
    return generate_vtt(segments)
