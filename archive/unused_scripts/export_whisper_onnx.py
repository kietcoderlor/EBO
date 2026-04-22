# export_whisper_onnx.py

import torch
import whisper

# Load model Whisper gốc
model = whisper.load_model("tiny.en")  # Bạn có thể thay "tiny" nếu muốn lớn hơn

# Dummy data để xuất onnx
dummy_audio = torch.randn(1, 80, 3000)  # (batch, mel, frames)
dummy_tokens = torch.randint(low=0, high=50257, size=(1, 1), dtype=torch.int64)
dummy_encoded = torch.randn(1, 3000, model.dims.n_text_state)

# --- 1. Export Encoder ---
torch.onnx.export(
    model.encoder,
    dummy_audio,
    "whisper_encoder.onnx",
    input_names=["mel"],
    output_names=["encoded"],
    dynamic_axes={"mel": {2: "n_frames"}, "encoded": {1: "n_frames"}},
    opset_version=14
)
print("[✓] Xuất encoder thành công")

# --- 2. Export Decoder ---
torch.onnx.export(
    model.decoder,
    (dummy_tokens, dummy_encoded),
    "whisper_decoder.onnx",
    input_names=["tokens", "encoded"],
    output_names=["logits"],
    opset_version=17
)
print("[✓] Xuất decoder thành công")
