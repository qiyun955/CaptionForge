# CaptionForge - 视频字幕生成器

基于 FastAPI + React + OpenAI Whisper 的智能视频字幕生成工具。

## 功能特性

- 🎬 视频上传与处理
- 🗣️ 基于 Whisper 的语音识别（支持多种模型）
- 📝 字幕编辑与时间轴调整
- 📤 导出 SRT/VTT 字幕格式
- 🔄 实时进度追踪
- 🌐 中英文语音识别支持

## 技术栈

### 后端
- **FastAPI** - 高性能异步 Web 框架
- **SQLAlchemy** - ORM 数据库操作
- **OpenAI Whisper** - 语音识别引擎
- **FFmpeg** (via imageio-ffmpeg) - 音频提取
- **SQLite** (WAL mode) - 轻量级数据库

### 前端
- **React 18** + **TypeScript**
- **Vite** - 构建工具
- **Tailwind CSS** - 样式框架
- **Axios** - HTTP 客户端

## 项目结构

```
CaptionForge/
├── backend/                # FastAPI 后端
│   ├── app/
│   │   ├── api/           # API 路由
│   │   ├── models/        # 数据模型
│   │   ├── schemas/       # 数据校验
│   │   ├── services/      # 业务逻辑
│   │   ├── utils/         # 工具函数
│   │   └── config.py      # 配置中心
│   └── alembic/           # 数据库迁移
├── frontend/              # React 前端
│   ├── src/
│   │   ├── components/    # UI 组件
│   │   ├── services/      # API 服务
│   │   ├── hooks/         # 自定义 Hooks
│   │   ├── types/         # TypeScript 类型
│   │   └── utils/         # 工具函数
│   └── dist/              # 构建产物
├── docker-compose.yml     # Docker 编排
└── Dockerfile.backend     # 后端容器
```

## 快速开始

### 环境要求

- Python 3.9+
- Node.js 16+
- Git

### 后端启动

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 前端启动

```bash
cd frontend
npm install
npm run dev
```

### 环境变量

复制 `.env.example` 为 `.env` 并根据需要修改：

```bash
cp .env.example .env
```

## 版本历史

### v1.0.0 (2026-05-15)
- ✅ 视频上传与分片上传
- ✅ Whisper 语音识别（small/medium/large 模型）
- ✅ FFmpeg 音频提取与进度追踪
- ✅ SRT/VTT 字幕导出
- ✅ 实时进度条显示
- ✅ SQLite WAL 模式并发支持
- ✅ Windows 兼容（imageio-ffmpeg 内嵌 FFmpeg）

## License

MIT License
