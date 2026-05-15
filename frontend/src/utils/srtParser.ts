import type { SubtitleSegment } from '../types';

/**
 * SRT 格式生成器
 */
export function generateSRT(segments: SubtitleSegment[]): string {
  return segments
    .sort((a, b) => a.index - b.index)
    .map((seg, i) => {
      const startTime = formatSrtTime(seg.start_time);
      const endTime = formatSrtTime(seg.end_time);
      return `${i + 1}\n${startTime} --> ${endTime}\n${seg.text}\n`;
    })
    .join('\n');
}

function formatSrtTime(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  const ms = Math.round((seconds % 1) * 1000);
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')},${String(ms).padStart(3, '0')}`;
}

/**
 * VTT 格式生成器
 */
export function generateVTT(segments: SubtitleSegment[]): string {
  const body = segments
    .sort((a, b) => a.index - b.index)
    .map((seg) => {
      const startTime = formatVttTime(seg.start_time);
      const endTime = formatVttTime(seg.end_time);
      return `${startTime} --> ${endTime}\n${seg.text}`;
    })
    .join('\n\n');

  return `WEBVTT\n\n${body}\n`;
}

function formatVttTime(seconds: number): string {
  const srt = formatSrtTime(seconds);
  return srt.replace(',', '.');
}

/**
 * SRT 文件解析
 */
export function parseSRT(srtContent: string): Partial<SubtitleSegment>[] {
  const blocks = srtContent.trim().split(/\n\s*\n/);
  return blocks
    .map((block) => {
      const lines = block.trim().split('\n');
      if (lines.length < 3) return null;

      const timeLine = lines[1]!;
      const timeMatch = timeLine.match(
        /(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})/
      );
      if (!timeMatch) return null;

      const start_time = parseTimeToSeconds(timeMatch[1]!);
      const end_time = parseTimeToSeconds(timeMatch[2]!);
      const text = lines.slice(2).join('\n');

      return { start_time, end_time, text } as Partial<SubtitleSegment>;
    })
    .filter(Boolean) as Partial<SubtitleSegment>[];
}

/**
 * VTT 文件解析
 */
export function parseVTT(vttContent: string): Partial<SubtitleSegment>[] {
  const content = vttContent.replace(/^WEBVTT.*\n\n/i, '');
  return parseSRT(content);
}

function parseTimeToSeconds(timeStr: string): number {
  const normalized = timeStr.replace(',', '.');
  const parts = normalized.split(':');
  const h = parseInt(parts[0]!, 10);
  const m = parseInt(parts[1]!, 10);
  const s = parseFloat(parts[2]!);
  return h * 3600 + m * 60 + s;
}
