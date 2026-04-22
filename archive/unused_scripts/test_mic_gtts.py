import speech_recognition as sr
from gtts import gTTS
import os
import pygame

# Khởi tạo pygame mixer để phát âm thanh
pygame.mixer.init()

def play_audio(file_path):
    pygame.mixer.music.load(file_path)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        continue

def main():
    recognizer = sr.Recognizer()

    with sr.Microphone() as source:
        print("🎤 Hãy nói gì đó...")
        recognizer.adjust_for_ambient_noise(source)
        audio = recognizer.listen(source)

    try:
        print("🔍 Đang nhận diện...")
        text = recognizer.recognize_google(audio)
        print(f"✅ Bạn đã nói: {text}")

        # Tạo giọng đọc từ văn bản
        tts = gTTS(text=text, lang='en')
        tts.save("output.mp3")

        print("🔊 Đang phát lại...")
        play_audio("output.mp3")

    except sr.UnknownValueError:
        print("⚠ Không nhận diện được lời nói.")
    except sr.RequestError as e:
        print(f"🚫 Lỗi kết nối API: {e}")

if __name__ == "__main__":
    main()
