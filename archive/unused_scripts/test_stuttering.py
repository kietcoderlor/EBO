# test_stuttering.py
from stuttering_detector import detect_stuttering_from_stt

print("🔎 Nhập câu nói có thể chứa nói lắp (ví dụ: 'in in instrucment'):")
while True:
    try:
        input_text = input("🗣 Nhập câu: ").strip()
        if not input_text:
            continue

        corrected, stutter_words, original = detect_stuttering_from_stt(input_text)

        print(f"\n📥 Gốc:       {original}")
        print(f"🛠 Sửa lại:   {corrected}")
        print(f"⚠ Từ lặp phát hiện: {stutter_words}\n")
    except KeyboardInterrupt:
        print("\n👋 Thoát.")
        break