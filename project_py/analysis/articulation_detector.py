import difflib
from g2p_en import G2p

import nltk
from nltk import pos_tag
from nltk.data import find

# Đảm bảo dùng đúng mô hình POS tagger
try:
    find('taggers/averaged_perceptron_tagger/averaged_perceptron_tagger.pickle')
except LookupError:
    nltk.download('averaged_perceptron_tagger')

# Đảm bảo cmudict cũng được tải
try:
    find('corpora/cmudict')
except LookupError:
    nltk.download('cmudict')


from g2p_en import G2p
g2p = G2p()



def detect_articulation_errors(expected_text, spoken_text):
    """
    So sánh phiên âm IPA giữa câu mẫu và câu người dùng nói (STT từ Whisper)
    Trả về danh sách các từ sai phát âm và đề xuất sửa
    """
    expected_words = expected_text.strip().lower().split()
    spoken_words = spoken_text.strip().lower().split()

    errors = []

    # Gắn từng từ người dùng nói với từ mẫu gần nhất
    matcher = difflib.SequenceMatcher(None, expected_words, spoken_words)
    for opcode in matcher.get_opcodes():
        tag, i1, i2, j1, j2 = opcode

        if tag == 'equal':
            continue

        for i, j in zip(range(i1, i2), range(j1, j2)):
            if i >= len(expected_words) or j >= len(spoken_words):
                continue

            expected_word = expected_words[i]
            spoken_word = spoken_words[j]

            expected_phonemes = g2p(expected_word)
            spoken_phonemes = g2p(spoken_word)

            phoneme_diff = list(difflib.ndiff(expected_phonemes, spoken_phonemes))
            errors.append({
                "expected": expected_word,
                "spoken": spoken_word,
                "expected_phonemes": expected_phonemes,
                "spoken_phonemes": spoken_phonemes,
                "phoneme_diff": phoneme_diff
            })

    return errors


if __name__ == "__main__":
    expected = "I think this is a thing"
    spoken = "I tink dis is a ting"

    result = detect_articulation_errors(expected, spoken)
    for err in result:
        print(f"❌ '{err['spoken']}' vs '{err['expected']}'")
        print("  Expected IPA:", err['expected_phonemes'])
        print("  Spoken IPA  :", err['spoken_phonemes'])
        print("  Diff:")
        for d in err['phoneme_diff']:
            print("   ", d)
        print()
