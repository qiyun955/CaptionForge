/**
 * 时间格式工具函数
 */

/** 秒数 → SRT 时间码格式 (HH:MM:SS,mmm) */
export function secondsToSrtTime(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  const ms = Math.round((seconds % 1) * 1000);
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')},${String(ms).padStart(3, '0')}`;
}

/** 秒数 → VTT 时间码格式 (HH:MM:SS.mmm) */
export function secondsToVttTime(seconds: number): string {
  const srt = secondsToSrtTime(seconds);
  return srt.replace(',', '.');
}

/** SRT/VTT 时间码 → 秒数 */
export function timeToSeconds(timeStr: string): number {
  const normalized = timeStr.replace(',', '.');
  const parts = normalized.split(':');
  const h = parseInt(parts[0]!, 10);
  const m = parseInt(parts[1]!, 10);
  const s = parseFloat(parts[2]!);
  return h * 3600 + m * 60 + s;
}

/** 秒数 → 可读显示格式 (MM:SS 或 HH:MM:SS) */
export function formatDuration(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  if (h > 0) {
    return `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  }
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

/** 文件大小格式化 */
export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}
