# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-05-15

### Added
- 视频上传功能（支持分片上传）
- 基于 Whisper 的语音识别引擎
- FFmpeg 音频提取与实时进度追踪
- SRT/VTT 字幕格式导出
- 字幕时间轴编辑器
- 实时进度条与状态显示
- SQLite WAL 模式并发读写支持
- Windows 兼容性（imageio-ffmpeg 内嵌 FFmpeg 二进制）
- 孤儿任务自动清理机制
- FastAPI 后端 + React 前端完整架构
- Docker 容器化部署支持

### Fixed
- 上传接口 FormData 格式兼容问题
- 进度条卡在 10% 不更新的问题
- Whisper 在 Windows 下找不到 FFmpeg 的问题（[WinError 2]）
- SQLite 并发读写冲突
