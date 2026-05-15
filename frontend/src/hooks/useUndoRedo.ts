import { useState, useCallback, useRef } from 'react';
import type { SubtitleSegment, EditAction, EditActionType } from '../types';

interface UseUndoRedoReturn {
  segments: SubtitleSegment[];
  setSegments: (segments: SubtitleSegment[]) => void;
  executeAction: (action: {
    type: EditActionType;
    segmentId?: string;
    newState?: Partial<SubtitleSegment>;
  }) => void;
  undo: () => void;
  redo: () => void;
  canUndo: boolean;
  canRedo: boolean;
}

export function useUndoRedo(
  initialSegments: SubtitleSegment[]
): UseUndoRedoReturn {
  const [segments, setSegmentsState] = useState<SubtitleSegment[]>(initialSegments);
  const undoStack = useRef<EditAction[]>([]);
  const redoStack = useRef<EditAction[]>([]);

  const setSegments = useCallback((newSegments: SubtitleSegment[]) => {
    setSegmentsState(newSegments);
  }, []);

  const executeAction = useCallback(
    (action: {
      type: EditActionType;
      segmentId?: string;
      newState?: Partial<SubtitleSegment>;
    }) => {
      const timestamp = Date.now();

      setSegmentsState((prev) => {
        let previousState: Partial<SubtitleSegment> | undefined;

        switch (action.type) {
          case 'update_text':
          case 'update_time': {
            const segment = prev.find((s) => s.id === action.segmentId);
            if (segment) {
              previousState = { ...segment };
            }
            const updated = prev.map((s) =>
              s.id === action.segmentId ? { ...s, ...action.newState, is_edited: true } : s
            );
            // 记录到 undo 栈
            undoStack.current.push({
              type: action.type,
              segment_id: action.segmentId,
              previous_state: previousState,
              new_state: action.newState,
              timestamp,
            });
            redoStack.current = []; // 新操作清空 redo 栈
            return updated;
          }

          case 'delete': {
            const segment = prev.find((s) => s.id === action.segmentId);
            if (segment) {
              previousState = { ...segment };
            }
            undoStack.current.push({
              type: 'delete',
              segment_id: action.segmentId,
              previous_state: previousState,
              timestamp,
            });
            redoStack.current = [];
            return prev.filter((s) => s.id !== action.segmentId);
          }

          case 'add': {
            if (action.newState) {
              undoStack.current.push({
                type: 'add',
                segment_id: action.newState.id,
                timestamp,
              });
              redoStack.current = [];
              return [...prev, action.newState as SubtitleSegment];
            }
            return prev;
          }

          default:
            return prev;
        }
      });
    },
    []
  );

  const undo = useCallback(() => {
    const action = undoStack.current.pop();
    if (!action) return;

    setSegmentsState((prev) => {
      switch (action.type) {
        case 'update_text':
        case 'update_time': {
          redoStack.current.push(action);
          return prev.map((s) =>
            s.id === action.segment_id
              ? { ...s, ...action.previous_state! }
              : s
          );
        }

        case 'delete': {
          redoStack.current.push(action);
          if (action.previous_state) {
            return [...prev, action.previous_state as SubtitleSegment];
          }
          return prev;
        }

        case 'add': {
          redoStack.current.push(action);
          return prev.filter((s) => s.id !== action.segment_id);
        }

        default:
          return prev;
      }
    });
  }, []);

  const redo = useCallback(() => {
    const action = redoStack.current.pop();
    if (!action) return;

    setSegmentsState((prev) => {
      switch (action.type) {
        case 'update_text':
        case 'update_time': {
          undoStack.current.push(action);
          return prev.map((s) =>
            s.id === action.segment_id
              ? { ...s, ...action.new_state!, is_edited: true }
              : s
          );
        }

        case 'delete': {
          undoStack.current.push(action);
          return prev.filter((s) => s.id !== action.segment_id);
        }

        case 'add': {
          undoStack.current.push(action);
          if (action.new_state) {
            return [...prev, action.new_state as SubtitleSegment];
          }
          return prev;
        }

        default:
          return prev;
      }
    });
  }, []);

  return {
    segments,
    setSegments,
    executeAction,
    undo,
    redo,
    canUndo: undoStack.current.length > 0,
    canRedo: redoStack.current.length > 0,
  };
}
