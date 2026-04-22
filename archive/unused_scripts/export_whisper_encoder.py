import torch
import whisper

# Load model
model = whisper.load_model("base.en")

# Fix positional embedding cho đúng
if model.encoder.positional_embedding.shape[0] < 6000:
    old_pe = model.encoder.positional_embedding
    repeat_times = (6000 + old_pe.shape[0] - 1) // old_pe.shape[0]
    new_pe = old_pe.repeat(repeat_times, 1)[:6000]
    model.encoder.positional_embedding = torch.nn.Parameter(new_pe)

# Gói encoder
class EncoderWrapper(torch.nn.Module):
    def __init__(self, encoder):
        super().__init__()
        self.conv1 = encoder.conv1
        self.conv2 = encoder.conv2
        self.positional_embedding = encoder.positional_embedding
        self.blocks = encoder.blocks

    def forward(self, mel):
        x = self.conv1(mel)
        x = self.conv2(x)
        n_batch, n_channels, n_frames = x.shape
        x = x.permute(0, 2, 1)
        x = x + self.positional_embedding[:n_frames]
        for block in self.blocks:
            x = block(x)
        return x

# Dummy input với 12000 frames
dummy_mel = torch.randn(1, 80, 3000)

wrapped_encoder = EncoderWrapper(model.encoder)

# Export
torch.onnx.export(
    wrapped_encoder,
    dummy_mel,
    "whisper_encoder.onnx",
    input_names=["mel"],
    output_names=["encoded"],
    dynamic_axes={"mel": {2: "n_frames"}, "encoded": {1: "n_frames"}},
    opset_version=14
)

print("✅ Export whisper_encoder.onnx thành công với positional embedding 6000 frames!")
