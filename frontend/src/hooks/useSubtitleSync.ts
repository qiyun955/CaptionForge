import { useState, useEffect, useCallback, useRef } from 'react';
import type { SubtitleSegment } from '../types';

interface UseSubtitleSyncReturn {
  activeSegmentId: string | null;
  setActiveSegmentId: (id: string | null) => void;
  currentTime: number;
  setCurrentTime: (time: number) => void;
}

/**
 * 字幕同步 Hook
 * 根据视频当前播放时间，自动计算高亮的字幕条目
 */
export function useSubtitleSync(
  segments: SubtitleSegment[]
): UseSubtitleSyncReturn {
  const [activeSegmentId, setActiveSegmentId] = useState<string | null>(null);
  const [currentTime, setCurrentTime] = useState(0);
  const segmentsRef = useRef(segments);

  // 保持 segments 引用最新
  useEffect(() => {
    segmentsRef.current = segments;
  }, [segments]);

  // 根据当前播放时间找到匹配的字幕
  const findActiveSegment = useCallback((time: number) => {
    const seg = segmentsRef.current.find(
      (s) => time >= s.start_time && time <= s.end_time
    );
    return seg?.id ?? null;
  }, []);

  // 当时间更新时，更新激活字幕
  useEffect(() => {
    const newActiveId = findActiveSegment(currentTime);
    if (newActiveId !== activeSegmentId) {
      setActiveSegmentId(newActiveId);
    }
  }, [currentTime, activeSegmentId, findActiveSegment]);

  return {
    activeSegmentId,
    setActiveSegmentId,
    currentTime,
    setCurrentTime,
  };
}
