import { useState, useCallback, useRef, useEffect } from 'react';
import { Layout } from './components/Layout';
import { VideoUploader } from './components/VideoUploader';
import { VideoPlayer } from './components/VideoPlayer';
import { SubtitleEditor } from './components/SubtitleEditor';
import { ProgressBar } from './components/ProgressBar';
import { useUndoRedo } from './hooks/useUndoRedo';
import * as api from './services/api';
import type {
  VideoProject,
  TranscriptionProgress,
  SubtitleFormat,
} from './types';

type AppView = 'upload' | 'processing' | 'editor';

export default function App() {
  const [view, setView] = useState<AppView>('upload');
  const [currentVideo, setCurrentVideo] = useState<VideoProject | null>(null);
  const [progress, setProgress] = useState<TranscriptionProgress>({
    status: 'uploaded',
    progress: 0,
    message: '',
  });
  const [activeSegmentId, setActiveSegmentId] = useState<string | null>(null);
  const [videoUrl, setVideoUrl] = useState<string>('');

  const {
    segments,
    setSegments,
    executeAction,
    undo,
    redo,
    canUndo,
    canRedo,
  } = useUndoRedo([]);

  const pollTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // 轮询字幕生成进度
  const startPolling = useCallback(
    (videoId: string) => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);

      pollTimerRef.current = setInterval(async () => {
        try {
          const prog = await api.getTranscriptionProgress(videoId);
          setProgress(prog);

          if (prog.status === 'completed') {
            if (pollTimerRef.current) clearInterval(pollTimerRef.current);
            // 加载字幕数据
            const subs = await api.getSubtitles(videoId);
            setSegments(subs);
            setView('editor');
          } else if (prog.status === 'failed') {
            if (pollTimerRef.current) clearInterval(pollTimerRef.current);
          }
        } catch {
          // 轮询失败不中断，继续尝试
        }
      }, 2000);
    },
    [setSegments]
  );

  useEffect(() => {
    return () => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, []);

  // 上传完成回调
  const handleUploadComplete = useCallback(
    async (video: VideoProject) => {
      setCurrentVideo(video);
      setVideoUrl(`/api/videos/${video.id}/stream`);
      // 自动触发字幕生成
      try {
        await api.startTranscription(video.id);
        setProgress({
          status: 'extracting',
          progress: 10,
          message: '正在提取音频...',
        });
        setView('processing');
        startPolling(video.id);
      } catch (err) {
        setProgress({
          status: 'failed',
          progress: 0,
          message: err instanceof Error ? err.message : '启动字幕生成失败',
        });
        setView('processing');
      }
    },
    [startPolling]
  );

  // 字幕文本修改
  const handleTextChange = useCallback(
    async (id: string, text: string) => {
      executeAction({
        type: 'update_text',
        segmentId: id,
        newState: { text },
      });
      try {
        await api.updateSubtitle(id, { text });
      } catch {
        // 静默失败，本地已更新
      }
    },
    [executeAction]
  );

  // 字幕时间修改
  const handleTimeChange = useCallback(
    async (id: string, start_time: number, end_time: number) => {
      executeAction({
        type: 'update_time',
        segmentId: id,
        newState: { start_time, end_time },
      });
      try {
        await api.updateSubtitle(id, { start_time, end_time });
      } catch {
        // 静默失败
      }
    },
    [executeAction]
  );

  // 新增字幕
  const handleAdd = useCallback(async () => {
    if (!currentVideo) return;
    try {
      const newSeg = await api.addSubtitle(currentVideo.id, {
        start_time: 0,
        end_time: 3,
        text: '新字幕',
      });
      executeAction({
        type: 'add',
        newState: newSeg,
      });
    } catch {
      // 处理错误
    }
  }, [currentVideo, executeAction]);

  // 删除字幕
  const handleDelete = useCallback(
    async (id: string) => {
      executeAction({ type: 'delete', segmentId: id });
      try {
        await api.deleteSubtitle(id);
      } catch {
        // 静默处理
      }
    },
    [executeAction]
  );

  // 撤销/重做
  const handleUndo = useCallback(async () => {
    undo();
    try {
      if (currentVideo) {
        const subs = await api.undoAction(currentVideo.id);
        setSegments(subs);
      }
    } catch {
      // 静默处理
    }
  }, [undo, currentVideo, setSegments]);

  const handleRedo = useCallback(async () => {
    redo();
    try {
      if (currentVideo) {
        const subs = await api.redoAction(currentVideo.id);
        setSegments(subs);
      }
    } catch {
      // 静默处理
    }
  }, [redo, currentVideo, setSegments]);

  // 导出字幕
  const handleExport = useCallback(
    (format: SubtitleFormat) => {
      if (!currentVideo) return;
      window.open(api.getExportUrl(currentVideo.id, format), '_blank');
    },
    [currentVideo]
  );

  // 视频时间更新时，高亮对应字幕
  const handleVideoTimeUpdate = useCallback(
    (time: number) => {
      const active = segments.find(
        (s) => time >= s.start_time && time <= s.end_time
      );
      setActiveSegmentId(active?.id ?? null);
    },
    [segments]
  );

  return (
    <Layout>
      {/* 上传视图 */}
      {view === 'upload' && (
        <div className="max-w-2xl mx-auto">
          <VideoUploader onUploadComplete={handleUploadComplete} />
        </div>
      )}

      {/* 处理中视图 */}
      {view === 'processing' && (
        <div className="max-w-xl mx-auto card">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            字幕生成中
          </h2>
          <p className="text-sm text-gray-600 mb-4">
            视频：{currentVideo?.filename}
          </p>
          <ProgressBar
            progress={progress.progress}
            status={progress.status}
            message={progress.message}
          />
          {progress.status === 'failed' && (
            <div className="mt-4">
              <button
                onClick={() => {
                  if (currentVideo) {
                    api.startTranscription(currentVideo.id);
                    startPolling(currentVideo.id);
                    setProgress({
                      status: 'extracting',
                      progress: 10,
                      message: '正在重试...',
                    });
                  }
                }}
                className="btn-primary"
              >
                重新生成
              </button>
            </div>
          )}
        </div>
      )}

      {/* 编辑器视图 */}
      {view === 'editor' && currentVideo && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* 左侧：视频播放器 */}
          <div>
            <VideoPlayer
              videoUrl={videoUrl}
              segments={segments}
              onTimeUpdate={handleVideoTimeUpdate}
              onSegmentClick={setActiveSegmentId}
              activeSegmentId={activeSegmentId}
            />

            {/* 导出按钮 */}
            <div className="mt-4 flex gap-3">
              <button
                onClick={() => handleExport('srt')}
                className="btn-secondary flex-1"
              >
                导出 SRT
              </button>
              <button
                onClick={() => handleExport('vtt')}
                className="btn-secondary flex-1"
              >
                导出 VTT
              </button>
            </div>
          </div>

          {/* 右侧：字幕编辑器 */}
          <div>
            <SubtitleEditor
              segments={segments}
              activeSegmentId={activeSegmentId}
              onSegmentClick={setActiveSegmentId}
              onTextChange={handleTextChange}
              onTimeChange={handleTimeChange}
              onAdd={handleAdd}
              onDelete={handleDelete}
              onUndo={handleUndo}
              onRedo={handleRedo}
              canUndo={canUndo}
              canRedo={canRedo}
            />
          </div>
        </div>
      )}
    </Layout>
  );
}
