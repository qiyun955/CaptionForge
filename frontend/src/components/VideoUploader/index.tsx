import React, { useCallback, useState } from 'react';
import { useVideoUpload } from '../../hooks/useVideoUpload';
import { formatFileSize } from '../../utils/timeFormat';
import type { VideoProject } from '../../types';

interface VideoUploaderProps {
  onUploadComplete: (video: VideoProject) => void;
}

const ACCEPTED_FORMATS = [
  '.mp4', '.avi', '.mkv', '.mov', '.webm',
  '.flv', '.wmv', '.m4v', '.mpg', '.mpeg',
];

const MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024; // 2GB

export function VideoUploader({ onUploadComplete }: VideoUploaderProps) {
  const { uploadProgress, uploadStatus, errorMessage, upload, reset } =
    useVideoUpload();
  const [isDragOver, setIsDragOver] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);

  const validateFile = useCallback((file: File): string | null => {
    const ext = '.' + file.name.split('.').pop()?.toLowerCase();
    if (!ACCEPTED_FORMATS.includes(ext)) {
      return `不支持的文件格式 ${ext}，请上传 ${ACCEPTED_FORMATS.join(', ')} 格式的视频`;
    }
    if (file.size > MAX_FILE_SIZE) {
      return `文件大小超过 2GB 限制（当前 ${formatFileSize(file.size)}）`;
    }
    return null;
  }, []);

  const handleFileSelect = useCallback(
    (file: File) => {
      const error = validateFile(file);
      if (error) {
        setValidationError(error);
        setSelectedFile(null);
        return;
      }
      setValidationError(null);
      setSelectedFile(file);
    },
    [validateFile]
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragOver(false);
      const file = e.dataTransfer.files[0];
      if (file) handleFileSelect(file);
    },
    [handleFileSelect]
  );

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(true);
  }, []);

  const handleDragLeave = useCallback(() => {
    setIsDragOver(false);
  }, []);

  const handleInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) handleFileSelect(file);
    },
    [handleFileSelect]
  );

  const handleUpload = useCallback(async () => {
    if (!selectedFile) return;
    const result = await upload(selectedFile);
    if (result) {
      onUploadComplete(result);
    }
  }, [selectedFile, upload, onUploadComplete]);

  const isUploading = uploadStatus === 'uploading';

  return (
    <div className="card">
      <h2 className="text-lg font-semibold text-gray-900 mb-4">上传视频</h2>

      {/* 拖拽区域 */}
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        className={`
          border-2 border-dashed rounded-xl p-8 text-center cursor-pointer
          transition-all duration-200
          ${isDragOver
            ? 'border-primary-500 bg-primary-50'
            : 'border-gray-300 hover:border-primary-400 hover:bg-gray-50'
          }
          ${isUploading ? 'pointer-events-none opacity-60' : ''}
        `}
        onClick={() => {
          if (!isUploading) {
            document.getElementById('file-input')?.click();
          }
        }}
      >
        <input
          id="file-input"
          type="file"
          accept={ACCEPTED_FORMATS.join(',')}
          onChange={handleInputChange}
          className="hidden"
          disabled={isUploading}
        />

        <div className="flex flex-col items-center gap-3">
          <svg
            className="w-12 h-12 text-gray-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={1.5}
              d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
            />
          </svg>

          {selectedFile ? (
            <div>
              <p className="text-sm font-medium text-gray-900">
                {selectedFile.name}
              </p>
              <p className="text-xs text-gray-500 mt-1">
                {formatFileSize(selectedFile.size)}
              </p>
            </div>
          ) : (
            <div>
              <p className="text-sm font-medium text-gray-700">
                拖拽视频文件到此处，或点击选择文件
              </p>
              <p className="text-xs text-gray-500 mt-1">
                支持 MP4、AVI、MKV、MOV、WebM 等格式，最大 2GB
              </p>
            </div>
          )}
        </div>
      </div>

      {/* 校验错误 */}
      {validationError && (
        <div className="mt-3 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-700">{validationError}</p>
        </div>
      )}

      {/* 上传进度 */}
      {isUploading && (
        <div className="mt-4">
          <div className="flex justify-between text-sm text-gray-600 mb-1">
            <span>上传中...</span>
            <span>{uploadProgress}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className="bg-primary-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${uploadProgress}%` }}
            />
          </div>
        </div>
      )}

      {/* 上传错误 */}
      {errorMessage && (
        <div className="mt-3 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-700">{errorMessage}</p>
        </div>
      )}

      {/* 操作按钮 */}
      <div className="mt-4 flex gap-3">
        <button
          onClick={handleUpload}
          disabled={!selectedFile || isUploading}
          className="btn-primary"
        >
          {isUploading ? '上传中...' : '开始上传'}
        </button>
        {(uploadStatus === 'success' || uploadStatus === 'error') && (
          <button onClick={reset} className="btn-secondary">
            重新上传
          </button>
        )}
      </div>
    </div>
  );
}
