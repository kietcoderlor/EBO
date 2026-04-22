# SpeechRecognizer.py

import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel
import uuid
import os  # nếu chưa có, để dùng os.remove
import difflib


class SpeechRecognizer:
    def __init__(self, model_size="tiny", device="cpu", compute_type="int8"):
        """
        Khởi tạo mô hình Whisper với FasterWhisper.
        - model_size: "tiny", "base", "small", ...
        - device: "cpu" hoặc "cuda"
        - compute_type: "int8" (quantization), "float16" hoặc "float32"
        """
        self.model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type
        )

    def transcribe(self, audio_array, sample_rate=16000):
        try:
            # Ghi file tạm
            temp_filename = f"temp_full_{uuid.uuid4().hex[:8]}.wav"
            sf.write(temp_filename, audio_array, sample_rate)

            # Nhận diện bằng Whisper
            segments, _ = self.model.transcribe(temp_filename, beam_size=5)

            # Gộp văn bản từ các segment
            full_text = " ".join([s.text.strip() for s in segments])

            os.remove(temp_filename)
            return full_text.strip()

        except Exception as e:
            print(f"Lỗi khi nhận diện STT (full): {e}")
            return ""


