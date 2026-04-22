import torch
import whisper

# Load model base.en
model = whisper.load_model("base.en")

# Gói decoder
class DecoderWrapper(torch.nn.Module):
    def __init__(self, decoder):
        super().__init__()
        self.token_embedding = decoder.token_embedding
        self.blocks = decoder.blocks
        self.ln = decoder.ln
        self.mask = decoder.mask
        self.positional_embedding = decoder.positional_embedding

    def forward(self, tokens, encoded):
        x = self.token_embedding(tokens) + self.positional_embedding[:tokens.shape[-1]]
        for block in self.blocks:
            x = block(x, encoded, mask=self.mask)
        x = self.ln(x)
        logits = x @ self.token_embedding.weight.T
        return logits

dummy_tokens = torch.randint(0, 51864, (1, 1), dtype=torch.long)  # BOS token
dummy_encoded = torch.randn(1, 3000, 512)  # base.en: dimension 512

wrapped_decoder = DecoderWrapper(model.decoder)

torch.onnx.export(
    wrapped_decoder,
    (dummy_tokens, dummy_encoded),
    "whisper_decoder.onnx",
    input_names=["tokens", "encoded"],
    output_names=["logits"],
    dynamic_axes={"tokens": {1: "seq_len"}, "logits": {1: "seq_len"}, "encoded": {1: "n_frames"}},
    opset_version=14
)

print("✅ Export whisper_decoder.onnx thành công!")
