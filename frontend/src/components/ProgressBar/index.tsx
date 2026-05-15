interface ProgressBarProps {
  progress: number;
  status: string;
  message?: string;
}

const STATUS_LABELS: Record<string, string> = {
  idle: '等待处理',
  extracting: '提取音频中',
  transcribing: '语音识别中',
  completed: '字幕生成完成',
  failed: '生成失败',
};

const STATUS_COLORS: Record<string, string> = {
  idle: 'bg-gray-400',
  extracting: 'bg-blue-500',
  transcribing: 'bg-primary-600',
  completed: 'bg-green-500',
  failed: 'bg-red-500',
};

export function ProgressBar({ progress, status, message }: ProgressBarProps) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-gray-700">
          {STATUS_LABELS[status] || status}
        </span>
        <span className="text-sm text-gray-500">{progress}%</span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2.5">
        <div
          className={`${STATUS_COLORS[status] || 'bg-primary-600'} h-2.5 rounded-full transition-all duration-500`}
          style={{ width: `${Math.min(progress, 100)}%` }}
        />
      </div>
      {message && (
        <p className="text-xs text-gray-500">{message}</p>
      )}
    </div>
  );
}
