import axios, { AxiosError } from 'axios';
import type {
  ApiResponse,
  VideoProject,
  SubtitleSegment,
  UploadInitResponse,
  ChunkUploadResponse,
  UploadCompleteResponse,
  TranscriptionProgress,
  SubtitleFormat,
} from '../types';

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
});

// 响应拦截器：统一错误处理
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiResponse>) => {
    const message = error.response?.data?.message || '网络请求失败，请稍后重试';
    console.error(`[API Error] ${error.config?.url}: ${message}`);
    return Promise.reject(new Error(message));
  }
);

// ==================== 视频管理 API ====================

/** 初始化分片上传 */
export async function initUpload(
  filename: string,
  fileSize: number,
  mimeType: string
): Promise<UploadInitResponse> {
  const formData = new FormData();
  formData.append('filename', filename);
  formData.append('file_size', String(fileSize));
  formData.append('mime_type', mimeType);

  const { data } = await api.post<ApiResponse<UploadInitResponse>>(
    '/videos/upload',
    formData
  );
  return data.data!;
}

/** 上传分片 */
export async function uploadChunk(
  uploadId: string,
  chunkIndex: number,
  chunk: Blob
): Promise<ChunkUploadResponse> {
  const formData = new FormData();
  formData.append('upload_id', uploadId);
  formData.append('chunk_index', String(chunkIndex));
  formData.append('chunk', chunk);

  const { data } = await api.post<ApiResponse<ChunkUploadResponse>>(
    '/videos/upload/chunk',
    formData,
    {
      timeout: 120000, // 分片上传超时更长
    }
  );
  return data.data!;
}

/** 完成上传 */
export async function completeUpload(
  uploadId: string
): Promise<UploadCompleteResponse> {
  const { data } = await api.post<ApiResponse<UploadCompleteResponse>>(
    '/videos/upload/complete',
    null,
    { params: { upload_id: uploadId } }
  );
  return data.data!;
}

/** 获取视频列表 */
export async function getVideos(): Promise<VideoProject[]> {
  const { data } = await api.get<ApiResponse<VideoProject[]>>('/videos');
  return data.data!;
}

/** 获取视频详情 */
export async function getVideo(id: string): Promise<VideoProject> {
  const { data } = await api.get<ApiResponse<VideoProject>>(`/videos/${id}`);
  return data.data!;
}

/** 删除视频 */
export async function deleteVideo(id: string): Promise<void> {
  await api.delete(`/videos/${id}`);
}

/** 触发字幕生成 */
export async function startTranscription(id: string): Promise<void> {
  await api.post(`/videos/${id}/transcribe`);
}

/** 获取字幕生成进度 */
export async function getTranscriptionProgress(
  id: string
): Promise<TranscriptionProgress> {
  const { data } = await api.get<ApiResponse<TranscriptionProgress>>(
    `/videos/${id}/status`
  );
  return data.data!;
}

// ==================== 字幕管理 API ====================

/** 获取视频的所有字幕片段 */
export async function getSubtitles(
  videoId: string
): Promise<SubtitleSegment[]> {
  const { data } = await api.get<ApiResponse<SubtitleSegment[]>>(
    `/videos/${videoId}/subtitles`
  );
  return data.data!;
}

/** 修改单条字幕 */
export async function updateSubtitle(
  segmentId: string,
  updates: Partial<Pick<SubtitleSegment, 'text' | 'start_time' | 'end_time'>>
): Promise<SubtitleSegment> {
  const { data } = await api.put<ApiResponse<SubtitleSegment>>(
    `/subtitles/${segmentId}`,
    updates
  );
  return data.data!;
}

/** 新增字幕片段 */
export async function addSubtitle(
  videoId: string,
  segment: { start_time: number; end_time: number; text: string }
): Promise<SubtitleSegment> {
  const { data } = await api.post<ApiResponse<SubtitleSegment>>(
    `/videos/${videoId}/subtitles`,
    segment
  );
  return data.data!;
}

/** 删除单条字幕 */
export async function deleteSubtitle(segmentId: string): Promise<void> {
  await api.delete(`/subtitles/${segmentId}`);
}

/** 批量更新字幕 */
export async function batchUpdateSubtitles(
  videoId: string,
  updates: { time_offset?: number; segments?: Partial<SubtitleSegment>[] }
): Promise<SubtitleSegment[]> {
  const { data } = await api.put<ApiResponse<SubtitleSegment[]>>(
    `/videos/${videoId}/subtitles/batch`,
    updates
  );
  return data.data!;
}

/** 撤销操作 */
export async function undoAction(videoId: string): Promise<SubtitleSegment[]> {
  const { data } = await api.post<ApiResponse<SubtitleSegment[]>>(
    `/videos/${videoId}/subtitles/undo`
  );
  return data.data!;
}

/** 重做操作 */
export async function redoAction(videoId: string): Promise<SubtitleSegment[]> {
  const { data } = await api.post<ApiResponse<SubtitleSegment[]>>(
    `/videos/${videoId}/subtitles/redo`
  );
  return data.data!;
}

// ==================== 字幕导出 API ====================

/** 导出字幕文件 */
export function getExportUrl(
  videoId: string,
  format: SubtitleFormat
): string {
  return `/api/videos/${videoId}/export?format=${format}`;
}

// ==================== 系统 API ====================

/** 获取系统环境信息 */
export async function getSystemInfo(): Promise<Record<string, unknown>> {
  const { data } = await api.get<ApiResponse<Record<string, unknown>>>(
    '/system/info'
  );
  return data.data!;
}
