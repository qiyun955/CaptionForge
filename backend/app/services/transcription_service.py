"""
CaptionForge - Whisper 语音识别服务
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class TranscriptionService:
    """语音识别服务 - 封装 Whisper 模型调用"""

    def __init__(self):
        self._model = None
        self._model_name = None

    def _get_model(self, model_name: str, device: str):
        """懒加载 Whisper 模型"""
        if self._model is not None and self._model_name == model_name:
            return self._model

        try:
            import whisper
        except ImportError:
            raise RuntimeError(
                "Whisper 未安装，请执行: pip install openai-whisper"
            )

        logger.info(f"加载 Whisper 模型: {model_name}, 设备: {device}")
        self._model = whisper.load_model(model_name, device=device)
        self._model_name = model_name
        logger.info(f"Whisper 模型加载完成: {model_name}")
        return self._model

    def transcribe(
        self,
        audio_path: str,
        model_name: str = "medium",
        language: str = "zh",
        device: str = "cuda",
        initial_prompt: str = "以下是普通话的句子。",
    ) -> list[dict]:
        """
        对音频文件进行语音识别
        返回: [{"start": float, "end": float, "text": str, "confidence": float}]
        """
        # GPU 不可用时回退到 CPU
        effective_device = device
        if device == "cuda":
            try:
                import torch
                if not torch.cuda.is_available():
                    logger.warning("CUDA 不可用，回退到 CPU 模式")
                    effective_device = "cpu"
            except ImportError:
                logger.warning("PyTorch 未安装 CUDA 支持，回退到 CPU 模式")
                effective_device = "cpu"

        model = self._get_model(model_name, effective_device)

        logger.info(f"开始语音识别: {audio_path}")

        result = model.transcribe(
            audio_path,
            language=language,
            initial_prompt=initial_prompt,
            verbose=False,
        )

        # 格式化结果
        segments = []
        for seg in result.get("segments", []):
            # 计算平均置信度
            avg_logprob = seg.get("avg_logprob", 0)
            # 将 log probability 转换为 0-1 的置信度
            confidence = min(1.0, max(0.0, (avg_logprob + 1) / 1))  # 归一化

            # no_speech_prob 高则标记为非语音
            no_speech_prob = seg.get("no_speech_prob", 0)

            segments.append({
                "start": round(seg["start"], 3),
                "end": round(seg["end"], 3),
                "text": seg["text"].strip(),
                "confidence": round(confidence, 3),
                "no_speech_prob": round(no_speech_prob, 3),
            })

        logger.info(f"语音识别完成: 共 {len(segments)} 个片段")
        return segments


# 全局单例
_transcription_service: Optional[TranscriptionService] = None


def get_transcription_service() -> TranscriptionService:
    """获取语音识别服务单例"""
    global _transcription_service
    if _transcription_service is None:
        _transcription_service = TranscriptionService()
    return _transcription_service
