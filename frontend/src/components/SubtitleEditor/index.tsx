import { useState, useRef, useEffect, useCallback } from 'react';
import type { SubtitleSegment } from '../../types';
import { formatDuration } from '../../utils/timeFormat';

interface SubtitleEditorProps {
  segments: SubtitleSegment[];
  activeSegmentId: string | null;
  onSegmentClick: (id: string) => void;
  onTextChange: (id: string, text: string) => void;
  onTimeChange: (id: string, start: number, end: number) => void;
  onAdd: () => void;
  onDelete: (id: string) => void;
  onUndo: () => void;
  onRedo: () => void;
  canUndo: boolean;
  canRedo: boolean;
}

export function SubtitleEditor({
  segments,
  activeSegmentId,
  onSegmentClick,
  onTextChange,
  onTimeChange,
  onAdd,
  onDelete,
  onUndo,
  onRedo,
  canUndo,
  canRedo,
}: SubtitleEditorProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editText, setEditText] = useState('');
  const [editStart, setEditStart] = useState('');
  const [editEnd, setEditEnd] = useState('');
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const autoSaveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // 滚动到激活字幕
  useEffect(() => {
    if (!activeSegmentId || !listRef.current) return;
    const el = listRef.current.querySelector(`[data-segment-id="${activeSegmentId}"]`);
    el?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }, [activeSegmentId]);

  const startEditing = useCallback((seg: SubtitleSegment) => {
    setEditingId(seg.id);
    setEditText(seg.text);
    setEditStart(formatDuration(seg.start_time));
    setEditEnd(formatDuration(seg.end_time));
    setConfirmDeleteId(null);
  }, []);

  const saveEdit = useCallback(() => {
    if (!editingId) return;
    onTextChange(editingId, editText);
    // 解析时间
    const startParts = editStart.split(':').map(Number);
    const endParts = editEnd.split(':').map(Number);
    if (startParts.length >= 2 && endParts.length >= 2) {
      const startSec =
        startParts.length === 3
          ? startParts[0]! * 3600 + startParts[1]! * 60 + startParts[2]!
          : startParts[0]! * 60 + startParts[1]!;
      const endSec =
        endParts.length === 3
          ? endParts[0]! * 3600 + endParts[1]! * 60 + endParts[2]!
          : endParts[0]! * 60 + endParts[1]!;
      onTimeChange(editingId, startSec, endSec);
    }
    setEditingId(null);
  }, [editingId, editText, editStart, editEnd, onTextChange, onTimeChange]);

  const cancelEdit = useCallback(() => {
    setEditingId(null);
    setConfirmDeleteId(null);
  }, []);

  // 自动保存：编辑文本时 5 秒无操作自动保存
  useEffect(() => {
    if (autoSaveTimerRef.current) clearTimeout(autoSaveTimerRef.current);
    if (editingId) {
      autoSaveTimerRef.current = setTimeout(() => {
        saveEdit();
      }, 5000);
    }
    return () => {
      if (autoSaveTimerRef.current) clearTimeout(autoSaveTimerRef.current);
    };
  }, [editText, editStart, editEnd, editingId, saveEdit]);

  // 键盘快捷键
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (editingId) {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          saveEdit();
        } else if (e.key === 'Escape') {
          cancelEdit();
        }
        return;
      }
      // Ctrl+Z / Ctrl+Shift+Z
      if (e.ctrlKey || e.metaKey) {
        if (e.key === 'z' && !e.shiftKey) {
          e.preventDefault();
          onUndo();
        } else if ((e.key === 'z' && e.shiftKey) || e.key === 'y') {
          e.preventDefault();
          onRedo();
        }
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [editingId, saveEdit, cancelEdit, onUndo, onRedo]);

  return (
    <div className="card flex flex-col h-full">
      {/* 工具栏 */}
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-gray-200">
        <h2 className="text-lg font-semibold text-gray-900">
          字幕编辑器
          <span className="ml-2 text-sm font-normal text-gray-500">
            ({segments.length} 条)
          </span>
        </h2>
        <div className="flex items-center gap-2">
          <button
            onClick={onUndo}
            disabled={!canUndo}
            className="btn-secondary text-sm px-3 py-1.5"
            title="撤销 (Ctrl+Z)"
          >
            ↩ 撤销
          </button>
          <button
            onClick={onRedo}
            disabled={!canRedo}
            className="btn-secondary text-sm px-3 py-1.5"
            title="重做 (Ctrl+Shift+Z)"
          >
            ↪ 重做
          </button>
          <button
            onClick={onAdd}
            className="btn-primary text-sm px-3 py-1.5"
          >
            + 添加字幕
          </button>
        </div>
      </div>

      {/* 字幕列表 */}
      <div
        ref={listRef}
        className="flex-1 overflow-y-auto custom-scrollbar space-y-1"
        style={{ maxHeight: '600px' }}
      >
        {segments.length === 0 ? (
          <div className="text-center py-12 text-gray-400">
            <p>暂无字幕数据</p>
            <p className="text-sm mt-1">请先上传视频并生成字幕</p>
          </div>
        ) : (
          segments.map((seg) => {
            const isActive = seg.id === activeSegmentId;
            const isEditing = seg.id === editingId;
            const isConfirmDelete = seg.id === confirmDeleteId;
            const isLowConfidence = seg.confidence < 0.7;

            return (
              <div
                key={seg.id}
                data-segment-id={seg.id}
                onClick={() => !isEditing && onSegmentClick(seg.id)}
                className={`
                  group relative rounded-lg p-3 cursor-pointer transition-all duration-150
                  ${isActive
                    ? 'bg-primary-50 border border-primary-300 shadow-sm'
                    : 'bg-white border border-gray-200 hover:bg-gray-50 hover:border-gray-300'
                  }
                  ${isLowConfidence ? 'border-l-4 border-l-orange-400' : ''}
                  ${seg.is_edited ? 'bg-yellow-50' : ''}
                `}
              >
                {isEditing ? (
                  /* 编辑模式 */
                  <div className="space-y-2">
                    <div className="flex gap-2">
                      <input
                        type="text"
                        value={editStart}
                        onChange={(e) => setEditStart(e.target.value)}
                        className="input-field w-24 text-xs"
                        placeholder="00:00"
                      />
                      <span className="text-gray-400 self-center">→</span>
                      <input
                        type="text"
                        value={editEnd}
                        onChange={(e) => setEditEnd(e.target.value)}
                        className="input-field w-24 text-xs"
                        placeholder="00:00"
                      />
                    </div>
                    <textarea
                      value={editText}
                      onChange={(e) => setEditText(e.target.value)}
                      className="input-field w-full text-sm resize-none"
                      rows={2}
                      autoFocus
                    />
                    <div className="flex gap-2">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          saveEdit();
                        }}
                        className="btn-primary text-xs px-2 py-1"
                      >
                        保存 (Enter)
                      </button>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          cancelEdit();
                        }}
                        className="btn-secondary text-xs px-2 py-1"
                      >
                        取消 (Esc)
                      </button>
                    </div>
                  </div>
                ) : (
                  /* 展示模式 */
                  <div>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs text-gray-500 font-mono">
                        {formatDuration(seg.start_time)} → {formatDuration(seg.end_time)}
                      </span>
                      <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            startEditing(seg);
                          }}
                          className="text-xs px-2 py-0.5 text-primary-600 hover:bg-primary-50 rounded"
                          title="编辑"
                        >
                          编辑
                        </button>
                        {isConfirmDelete ? (
                          <>
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                onDelete(seg.id);
                                setConfirmDeleteId(null);
                              }}
                              className="text-xs px-2 py-0.5 text-red-600 hover:bg-red-50 rounded font-medium"
                            >
                              确认删除
                            </button>
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                setConfirmDeleteId(null);
                              }}
                              className="text-xs px-2 py-0.5 text-gray-600 hover:bg-gray-50 rounded"
                            >
                              取消
                            </button>
                          </>
                        ) : (
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              setConfirmDeleteId(seg.id);
                            }}
                            className="text-xs px-2 py-0.5 text-red-500 hover:bg-red-50 rounded"
                            title="删除"
                          >
                            删除
                          </button>
                        )}
                      </div>
                    </div>
                    <p className="text-sm text-gray-800 leading-relaxed">
                      {seg.text}
                      {isLowConfidence && (
                        <span className="ml-2 text-xs text-orange-500" title="置信度较低，建议校对">
                          ⚠ {(seg.confidence * 100).toFixed(0)}%
                        </span>
                      )}
                      {seg.is_edited && (
                        <span className="ml-2 text-xs text-yellow-600">已编辑</span>
                      )}
                    </p>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
