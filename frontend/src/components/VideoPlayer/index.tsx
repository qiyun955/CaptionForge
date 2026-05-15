import { useRef, useEffect, useState, useCallback } from 'react';
import type { SubtitleSegment } from '../../types';
import { formatDuration } from '../../utils/timeFormat';

interface VideoPlayerProps {
  videoUrl: string;
  segments: SubtitleSegment[];
  onTimeUpdate?: (currentTime: number) => void;
  onSegmentClick?: (segmentId: string) => void;
  activeSegmentId?: string | null;
}

export function VideoPlayer({
  videoUrl,
  segments,
  onTimeUpdate,
  onSegmentClick,
  activeSegmentId,
}: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);

  const handleTimeUpdate = useCallback(() => {
    const time = videoRef.current?.currentTime ?? 0;
    setCurrentTime(time);
    onTimeUpdate?.(time);
  }, [onTimeUpdate]);

  const handleLoadedMetadata = useCallback(() => {
    setDuration(videoRef.current?.duration ?? 0);
  }, []);

  // 点击字幕条目时跳转
  useEffect(() => {
    if (!activeSegmentId) return;
    const segment = segments.find((s) => s.id === activeSegmentId);
    if (segment && videoRef.current) {
      videoRef.current.currentTime = segment.start_time;
    }
  }, [activeSegmentId, segments]);

  // 获取当前字幕文本
  const currentSubtitles = segments.filter(
    (seg) => currentTime >= seg.start_time && currentTime <= seg.end_time
  );

  return (
    <div className="space-y-0">
      {/* 视频播放器 */}
      <div className="relative bg-black rounded-t-xl overflow-hidden">
        <video
          ref={videoRef}
          src={videoUrl}
          onTimeUpdate={handleTimeUpdate}
          onLoadedMetadata={handleLoadedMetadata}
          controls
          className="w-full max-h-[480px]"
        >
          您的浏览器不支持视频播放
        </video>
      </div>

      {/* 字幕显示区域（视频下方独立区域） */}
      <div className="bg-gray-900 text-white px-6 py-4 rounded-b-xl min-h-[80px] flex flex-col justify-center">
        {currentSubtitles.length > 0 ? (
          currentSubtitles.map((seg) => (
            <p
              key={seg.id}
              onClick={() => onSegmentClick?.(seg.id)}
              className={`text-center text-lg leading-relaxed cursor-pointer transition-colors
                ${seg.is_edited ? 'text-yellow-300' : 'text-white'}
                ${seg.confidence < 0.7 ? 'underline decoration-orange-400 decoration-wavy' : ''}
              `}
              title={
                seg.confidence < 0.7
                  ? `置信度较低 (${(seg.confidence * 100).toFixed(0)}%)，建议校对`
                  : undefined
              }
            >
              {seg.text}
            </p>
          ))
        ) : (
          <p className="text-center text-gray-500 text-sm">等待字幕生成...</p>
        )}
      </div>

      {/* 时间信息 */}
      <div className="flex justify-between text-xs text-gray-500 mt-1 px-1">
        <span>{formatDuration(currentTime)}</span>
        <span>{formatDuration(duration)}</span>
      </div>
    </div>
  );
}
