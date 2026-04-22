from onnxruntime.quantization import quantize_dynamic, QuantType

# Lượng tử hóa encoder
quantize_dynamic(
    model_input="whisper_encoder.onnx",
    model_output="whisper_encoder_int8.onnx",
    weight_type=QuantType.QInt8,
    op_types_to_quantize=["MatMul", "Gemm"]
)

# Lượng tử hóa decoder
quantize_dynamic(
    model_input="whisper_decoder.onnx",
    model_output="whisper_decoder_int8.onnx",
    weight_type=QuantType.QInt8,
    op_types_to_quantize=["MatMul", "Gemm"]
)
