import os
import tempfile
from gtts import gTTS
from pydub import AudioSegment
import pygame
from threading import Thread
import time
import requests
from g2p_en import G2p

# Thông tin API Oxford
APP_ID = "29c9cd3b"
APP_KEY = "3eee0f640f1de907f67fdc1ca370d260"
BASE_URL = "https://od-api-sandbox.oxforddictionaries.com/api/v2"

class Text2Mouth:
    def __init__(self):
        pygame.mixer.init()  # Khởi tạo pygame mixer
        print("Pygame mixer initialized.")

        self.arpabet_to_mouth_mapping = {
            "iy": "IY", "ih": "IH", "eh": "EH", "ae": "AE", "aa": "AA",
            "ah": "AH", "uh": "UH", "uw": "UW", "ao": "AO", "er": "ER",
            "ey": "EY", "ay": "AY", "aw": "AW", "ow": "OW", "oy": "OY",
            "ax": "AH", "ix": "IH", "ux": "UW", "ex": "EH", "ox": "AO",
            "axr": "ER", "ax-h": "AH",
        }

        self.VOWELS = {
            "IY", "IH", "EH", "AE", "AA", "AH", "UH", "UW", "AO", "ER",
            "EY", "AY", "AW", "OW", "OY", "AX", "IX", "UX", "AXR", "EX", "OX", "AX-H"
        }

        self.LIP_CONSONANTS = {"B", "P", "M"}
        self.g2p = G2p()

    def lookup_phoneme(self, word):
        try:
            phonemes = self.g2p(word)
            clean_phonemes = []
            for p in phonemes:
                if p.isalpha():
                    clean_phonemes.append(p)
                elif len(p) > 2 and p[:-1].isalpha() and p[-1].isdigit():
                    clean_phonemes.append(p[:-1])
            return clean_phonemes
        except Exception as e:
            print(f"Lỗi G2P: {e}")
            return []

    def convert(self, text):
        words = text.strip().split()
        result = []

        for word in words:
            phonemes = self.lookup_phoneme(word)
            print(f"Word: {word} -> Phonemes: {phonemes}")

            for i in range(len(phonemes) - 1):
                curr = phonemes[i].upper()
                next_p = phonemes[i + 1].upper()

                if curr in self.LIP_CONSONANTS and next_p in self.VOWELS:
                    result.append("DF")

                if next_p in self.VOWELS:
                    mapped = self.arpabet_to_mouth_mapping.get(next_p.lower())
                    if mapped:
                        result.append(mapped)

            if len(phonemes) == 1 and phonemes[0].upper() in self.VOWELS:
                mapped = self.arpabet_to_mouth_mapping.get(phonemes[0].lower())
                if mapped:
                    result.append(mapped)

        if not result:
            return "DF"
        return ','.join(result) + ",DF"

    def play_speech(self, text, converted_text, callback):
        is_english = all(ord(c) < 128 for c in text if c.isalpha())
        lang = "en" if is_english else "vi"
        tld = "co.uk" if is_english else "com.vn"

        tts = gTTS(text=text, lang=lang, tld=tld)

        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as temp_mp3_file:
            tts.save(temp_mp3_file.name)

        audio_segment = AudioSegment.from_file(temp_mp3_file.name)
        total_duration_ms = len(audio_segment)
        parts = converted_text.split(",")

        delay_per_part = total_duration_ms / len(parts) / 1000.0  # chuyển sang giây

        wav_path = os.path.join(tempfile.gettempdir(), next(tempfile._get_candidate_names()) + ".wav")
        audio_segment.export(wav_path, format="wav")

        Thread(target=self.sync_animation_with_audio,
               args=(wav_path, parts, delay_per_part, callback, temp_mp3_file.name)).start()

    def sync_animation_with_audio(self, audio_file, parts, delay_per_part, callback, mp3_file):
        pygame.mixer.music.load(audio_file)
        pygame.mixer.music.play()

        def sync_states():
            start_time = time.time()
            for i, part in enumerate(parts):
                while time.time() - start_time < i * delay_per_part:
                    time.sleep(0.005)
                callback(part)
                print(f"gửi : {part}")

            while pygame.mixer.music.get_busy():
                pygame.time.delay(10)
            callback("DF")

            pygame.mixer.music.unload()
            if os.path.exists(audio_file):
                os.remove(audio_file)
            if os.path.exists(mp3_file):
                os.remove(mp3_file)

        Thread(target=sync_states).start()

    def sync_sliders_with_audio(self, converted_parts, delay_per_part, callback):
        for i, part in enumerate(converted_parts):
            pygame.time.set_timer(pygame.USEREVENT + i, int(i * delay_per_part))
            callback(part)

    def convert_mouth_to_arduino_format(self, state_name, mouth_states):
        state_values = mouth_states.get(state_name, [0] * 16)
        return f"M {','.join(map(str, state_values))}"
