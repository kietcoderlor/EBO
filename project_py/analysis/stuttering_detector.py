import re

def detect_stuttering_from_stt(text: str):
    """
    Phát hiện và sửa lỗi nói lắp:
    - s-s-s-style: lặp phụ âm đầu
    - word word word-style: lặp từ liên tiếp
    """
    original_text = text  # lưu để highlight

    # --- Phát hiện lặp phụ âm đầu ---
    pattern1 = r"\b((?:[bcdfghjklmnpqrstvwxyz]-){1,})([a-zA-Z]+)\b"

    def repl1(match):
        return match.group(2)

    matches1 = list(re.finditer(pattern1, text, flags=re.IGNORECASE))
    stutter_words1 = [match.group(0) for match in matches1]
    text = re.sub(pattern1, repl1, text, flags=re.IGNORECASE)

    # --- Phát hiện lặp từ ---
    pattern2 = r"\b(\w+)(?:\s+\1\b)+"

    def repl2(match):
        return match.group(1)

    matches2 = list(re.finditer(pattern2, text, flags=re.IGNORECASE))
    stutter_words2 = [match.group(0) for match in matches2]
    text = re.sub(pattern2, repl2, text, flags=re.IGNORECASE)

    return text.strip(), stutter_words1 + stutter_words2, original_text