import { useState, useCallback, useRef } from 'react';
import { initUpload, uploadChunk, completeUpload } from '../services/api';
import type { VideoProject } from '../types';

const CHUNK_SIZE = 5 * 1024 * 1024; // 5MB per chunk
const MAX_RETRIES = 3;

interface UseVideoUploadReturn {
  uploadProgress: number;
  uploadStatus: 'idle' | 'uploading' | 'success' | 'error';
  errorMessage: string | null;
  uploadedVideo: VideoProject | null;
  upload: (file: File) => Promise<VideoProject | null>;
  reset: () => void;
}

export function useVideoUpload(): UseVideoUploadReturn {
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadStatus, setUploadStatus] = useState<
    'idle' | 'uploading' | 'success' | 'error'
  >('idle');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [uploadedVideo, setUploadedVideo] = useState<VideoProject | null>(null);
  const abortRef = useRef(false);

  const upload = useCallback(async (file: File): Promise<VideoProject | null> => {
    abortRef.current = false;
    setUploadStatus('uploading');
    setUploadProgress(0);
    setErrorMessage(null);

    try {
      // 1. 初始化上传
      const initResp = await initUpload(file.name, file.size, file.type);

      const totalChunks = Math.ceil(file.size / CHUNK_SIZE);
      let uploadedChunks = 0;

      // 2. 逐片上传
      for (let i = 0; i < totalChunks; i++) {
        if (abortRef.current) {
          throw new Error('上传已取消');
        }

        const start = i * CHUNK_SIZE;
        const end = Math.min(start + CHUNK_SIZE, file.size);
        const chunk = file.slice(start, end);

        let retries = 0;
        let success = false;

        while (retries < MAX_RETRIES && !success) {
          try {
            await uploadChunk(initResp.upload_id, i, chunk);
            success = true;
          } catch (err) {
            retries++;
            if (retries >= MAX_RETRIES) {
              throw new Error(`分片 ${i + 1} 上传失败，已重试 ${MAX_RETRIES} 次`);
            }
            // 指数退避
            await new Promise((r) => setTimeout(r, 1000 * Math.pow(2, retries)));
          }
        }

        uploadedChunks++;
        setUploadProgress(Math.round((uploadedChunks / totalChunks) * 100));
      }

      // 3. 完成上传
      const result = await completeUpload(initResp.upload_id);
      setUploadStatus('success');
      setUploadedVideo(result as unknown as VideoProject);
      return result as unknown as VideoProject;
    } catch (err) {
      const msg = err instanceof Error ? err.message : '上传失败';
      setErrorMessage(msg);
      setUploadStatus('error');
      return null;
    }
  }, []);

  const reset = useCallback(() => {
    abortRef.current = true;
    setUploadProgress(0);
    setUploadStatus('idle');
    setErrorMessage(null);
    setUploadedVideo(null);
  }, []);

  return {
    uploadProgress,
    uploadStatus,
    errorMessage,
    uploadedVideo,
    upload,
    reset,
  };
}
