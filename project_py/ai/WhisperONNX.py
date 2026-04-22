import onnxruntime as ort
import numpy as np
import soundfile as sf
import torch
from whisper.tokenizer import get_tokenizer

class WhisperONNX:
    def __init__(self, encoder_path, decoder_path):
        self.encoder_session = ort.InferenceSession(encoder_path, providers=["CPUExecutionProvider"])
        self.decoder_session = ort.InferenceSession(decoder_path, providers=["CPUExecutionProvider"])

        self.tokenizer = get_tokenizer(multilingual=False)

    def transcribe(self, audio_path):
        audio, sr = sf.read(audio_path)
        if len(audio.shape) == 2:
            audio = np.mean(audio, axis=1)

        # Chuẩn hóa lại tín hiệu audio
        audio = torch.from_numpy(audio).float()
        audio = audio / max(np.abs(audio))

        # Chuyển sang dạng log-Mel spectrogram
        mel = self.log_mel_spectrogram(audio)

        # Bước 1: Encoder
        encoder_out = self.encoder_session.run(
            None,
            # Đúng:
            {"mel": mel.numpy()[None, :, :]}
        )[0]

        # Bước 2: Khởi tạo token BOS
        tokens = torch.tensor([[self.tokenizer.sot_sequence[0]]], dtype=torch.long)

        output_tokens = []

        for _ in range(448):  # Giới hạn độ dài 448 tokens cho nhanh
            decoder_inputs = {
                "tokens": tokens.numpy(),
                "encoded": encoder_out,
            }
            logits = self.decoder_session.run(None, decoder_inputs)[0]

            next_token = np.argmax(logits[:, -1, :], axis=-1)[0]
            output_tokens.append(next_token)

            if next_token == self.tokenizer.eot:  # Kết thúc
                break

            tokens = torch.cat([tokens, torch.tensor([[next_token]], dtype=torch.long)], dim=-1)

        result = self.tokenizer.decode(output_tokens)
        return result

    def log_mel_spectrogram(self, audio):
        import torchaudio
        mel = torchaudio.transforms.MelSpectrogram(
            sample_rate=16000,
            n_fft=400,
            win_length=400,
            hop_length=160,
            n_mels=80,
            f_min=0,
            f_max=8000,
        )(audio)
        mel = mel.clamp(min=1e-10).log10()
        return mel
