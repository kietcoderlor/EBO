# ScreeningManager.py
import datetime
import json
import soundfile as sf
import numpy as np
from stuttering_detector import detect_stuttering_from_stt
from articulation_from_wav import detect_articulation_from_wav
from voice_feature_extractor import extract_features
from voice_disorder_detector import predict_voice_disorder
from grammar_analyzer import grammar_score
import tkinter as tk

class ScreeningManager:
    def __init__(self, app):
        self.app = app  # Tham chiếu về class GiaotiepApp

    def show_countdown(self, title, message, seconds, callback):
        win = self.app.root
        countdown_win = tk.Toplevel(win)
        countdown_win.title(title)
        countdown_win.geometry("400x200")
        countdown_win.grab_set()
        countdown_win.configure(bg="white")

        label1 = tk.Label(countdown_win, text=message, font=("Arial", 14), bg="white")
        label1.pack(pady=10)

        countdown_label = tk.Label(countdown_win, text=str(seconds), font=("Arial", 40, "bold"), fg="red", bg="white")
        countdown_label.pack(pady=10)

        def count():
            nonlocal seconds
            if seconds > 0:
                countdown_label.config(text=str(seconds))
                seconds -= 1
                countdown_win.after(1000, count)
            else:
                countdown_win.destroy()
                callback()

        count()

    def show_rainbow_passage(self, result):
        win = tk.Toplevel(self.app.root)
        win.title("📘 The Rainbow Passage")
        win.geometry("700x400")
        win.configure(bg="white")

        tk.Label(win, text="📘 The Rainbow Passage", font=("Arial", 16, "bold"), bg="white").pack(pady=5)

        text_widget = tk.Text(win, wrap="word", font=("Arial", 12), bg="lavender", height=15)
        text_widget.pack(expand=True, fill="both", padx=10, pady=10)

        try:
            with open("assets_group/txt/rainbow_passage.txt", "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            content = "Không tìm thấy file assets_group/txt/rainbow_passage.txt.\n\nError: " + str(e)

        text_widget.insert("1.0", content)
        text_widget.config(state="disabled")

        def proceed():
            win.destroy()
            self.app.run_passage_record(result)

        tk.Button(win, text="✅ Tôi đã sẵn sàng", command=proceed, font=("Arial", 12, "bold"),
                  bg="#4CAF50", fg="white", padx=10, pady=5).pack(pady=10)

        win.attributes("-topmost", True)
        win.lift()

    def run_passage(self, result):
        self.show_rainbow_passage(result)

    def run_voice(self, result):
        def after_record():
            feats = extract_features("vowel.wav")
            result["voice"] = {
                "class": predict_voice_disorder({
                    "Jitter": feats[0], "Shimmer": feats[1], "GNE": feats[2],
                    "Irregularity": feats[3], "Noise": feats[4],
                    "OverallSeverity": feats[5], "mean_F0": feats[6],
                    "SD_F0": feats[7], "Max_F0": feats[8], "Min_F0": feats[9]
                }),
                "jitter": feats[0], "shimmer": feats[1]
            }

            self.app.show_countdown("Grammar Test", "Mô tả bức tranh Cookie Theft", 5,
                                    lambda: self.run_grammar(result))

        self.app._record_and_then("vowel.wav", after_record)

    def run_grammar(self, result):
        self.app.record_and_save("picture.wav")
        audio_data, sr = sf.read("picture.wav")
        picture_text = self.app.speech_recognizer.transcribe(audio_data, sr)
        result["grammar"] = grammar_score(picture_text)

        username = self.app.user_manager.current_user
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

        with open(f"results/{username}_screening_{timestamp}.json", "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

        plan = self.app.generate_personal_plan(result)
        with open(f"results/{username}_plan_{timestamp}.json", "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2)

        tk.messagebox.showinfo("✅ Xong", "Hoàn tất bài test đầu vào. Lộ trình luyện tập đã được tạo.")

    def start_screening(self):
        result = {}
        self.show_countdown("Fluency Test", "Đọc đoạn văn: The Rainbow Passage", 5,
                            lambda: self.run_passage(result))


