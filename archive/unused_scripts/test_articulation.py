from deep_articulation_detector import detect_articulation_from_fileid

result = detect_articulation_from_fileid(
    base_dir="articulation_model",     # nơi chứa sample_data/, model/, normalisers/
    file_id="07F-028A",                # tên file MFCC & ultrasound
    timestamp=2.83,                    # thời điểm lấy khung
    expected_class="velar",
    competing_class="alveolar"
)

print("Detected articulation error:", result)
