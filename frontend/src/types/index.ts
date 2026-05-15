// 视频项目状态类型
export type VideoStatus = 
  | 'uploaded' 
  | 'extracting' 
  | 'transcribing' 
  | 'completed' 
  | 'failed';

// 视频项目
export interface VideoProject {
  id: string;
  filename: string;
  file_path: string;
  file_size: number;
  duration: number | null;
  format: string;
  status: VideoStatus;
  created_at: string;
  updated_at: string;
}

// 字幕片段
export interface SubtitleSegment {
  id: string;
  project_id: string;
  index: number;
  start_time: number;
  end_time: number;
  text: string;
  confidence: number;
  is_edited: boolean;
  created_at: string;
  updated_at: string;
}

// 任务记录
export interface TaskRecord {
  id: string;
  project_id: string;
  task_type: 'audio_extract' | 'speech_recognize';
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
}

// API 统一响应
export interface ApiResponse<T = unknown> {
  code: string;
  message: string;
  data?: T;
}

// 分片上传相关
export interface UploadInitResponse {
  upload_id: string;
  chunk_size: number;
  total_chunks: number;
}

export interface ChunkUploadResponse {
  chunk_index: number;
  received: boolean;
}

export interface UploadCompleteResponse {
  project_id: string;
  filename: string;
  status: VideoStatus;
}

// 字幕导出格式
export type SubtitleFormat = 'srt' | 'vtt';

// 编辑操作类型（用于 Undo/Redo）
export type EditActionType = 'update_text' | 'update_time' | 'add' | 'delete';

export interface EditAction {
  type: EditActionType;
  segment_id?: string;
  previous_state?: Partial<SubtitleSegment>;
  new_state?: Partial<SubtitleSegment>;
  timestamp: number;
}

// 进度状态
export interface TranscriptionProgress {
  status: VideoStatus;
  progress: number;
  message: string;
}
