import os
import sys
import openai
import tkinter as tk
from tkinter import messagebox, simpledialog
import json
import time
import speech_recognition as sr
import threading
import random
from PIL import Image, ImageTk
import cv2
import dlib
import sounddevice as sd
import numpy as np
import queue
import speech_recognition as sr
import soundfile as sf
import nltk
import mediapipe as mp
import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'  # 0 = all, 1 = info, 2 = warning, 3 = error only
from moviepy.video.io.VideoFileClip import VideoFileClip
import speech_recognition as sr
from gtts import gTTS
import pygame
import customtkinter as ctk
from PIL import ImageDraw, ImageOps
import datetime
import re
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
for rel in ("project_py/core", "project_py/analysis", "project_py/voice", "project_py/ai", "project_py/apps"):
    path = os.path.join(PROJECT_ROOT, rel)
    if path not in sys.path:
        sys.path.insert(0, path)
os.chdir(PROJECT_ROOT)
load_dotenv()

from Face_draw import FaceDrawer
from Face_move import FaceMover
from SNL import SNLCalculator
from StateManager import StateManager
from Ard_con import ArduinoConnection
from Text2Mouth import Text2Mouth
from Chatbox import ChatBox
from Chatbox import processor
from User import UserManager
from EvaluationManager import Evaluator
from WhisperONNX import WhisperONNX
from voice_feature_extractor import extract_features
from voice_disorder_detector import predict_voice_disorder
from voice_therapy_guide import suggest_voice_therapy
from articulation_detector import detect_articulation_errors
from articulation_from_wav import detect_articulation_from_wav
from ScreeningManager import ScreeningManager
from emotion_detector import detect_emotion_with_mediapipe

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

class GiaotiepApp:
    def __init__(self, root):
        self.root = root
        self.bg_img = Image.open("assets_group/png/Set up 2.png").resize((1200, 900))
        self.bg_photo = ImageTk.PhotoImage(self.bg_img)
        self.bg_label = tk.Label(self.root, image=self.bg_photo)
        self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        self.root.title("Communication App")
        root.geometry("1200x800")  # hoặc root.attributes('-fullscreen', True) nếu muốn full tuyệt đối
        root.resizable(False, False)  # Ngăn thay đổi kích thước
        # Menu Robot
        menu_bar = tk.Menu(root)
        robot_menu = tk.Menu(menu_bar, tearoff=0)
        robot_menu.add_command(label="Setup", command=self.open_setup_app)
        robot_menu.add_command(label="Giao tiếp", command=None)  # Bỏ trống vì đã đang ở giao tiếp
        robot_menu.add_command(label="Back to Home", command=self.back_to_home)
        robot_menu.add_separator()
        robot_menu.add_command(label="Thoát", command=self.close_app)
        menu_bar.add_cascade(label="Robot", menu=robot_menu)
        self.root.config(menu=menu_bar)
        # Khởi tạo camera
        self.cap = None


        # Giá trị servo ban đầu
        self.cam_pan = 90
        self.cam_tilt = 90

        # Tải dữ liệu điểm điều khiển khuôn mặt
        with open("data/config/HEAD.json", "r") as file:
            self.control_points = json.load(file)
            self.original_points = {key: value[:] for key, value in self.control_points.items()}

        # Khởi tạo đối tượng ChatBox
        self.chat_app = ChatBox(api_key=os.getenv("OPENAI_API_KEY", ""), processor=processor)

        # Tạo kết nối Arduino
        self.arduino_connection = ArduinoConnection(app=self)
        self.arduino_update_callback = self.send_arduino_data  # Callback gửi dữ liệu qua Arduino

        # Khởi tạo Text2Mouth
        self.text2mouth = Text2Mouth()

        self.screening_manager = ScreeningManager(self)

        # Khởi tạo Evaluator
        self.evaluator = Evaluator()

        # Tạo giao diện chính
        self.create_main_layout()
        self.bg_label.lower()

        # Khởi tạo các lớp khác
        self.face_drawer = FaceDrawer(self.canvas, self.control_points)
        self.face_drawer.draw_static_parts()
        self.face_drawer.init_dynamic_parts()

        self.snl_calculator = SNLCalculator(self.control_points, self.original_points)

        # Dummy widgets nếu không dùng thật trong giao tiếp
        dummy_listbox = tk.Listbox(self.root)
        dummy_label = tk.Label(self.root)

        self.state_manager = StateManager(
            app=self,
            face_drawer=self.face_drawer,
            snl_calculator=self.snl_calculator,
            original_points=self.original_points,
            eye_state_listbox=dummy_listbox,
            mouth_state_listbox=dummy_listbox,
            eye_label=dummy_label,
            mouth_label=dummy_label,
            arduino_update_callback=self.send_arduino_data
        )

        # Trạng thái ứng dụng
        self.running = True
        # Đọc trạng thái miệng từ file
        self.mouth_states = self.state_manager.read_mouth_file()

        # Khởi tạo UserManager
        self.user_manager = UserManager()
        self.chatbox_label = tk.Label(self.root)  # dummy label để tránh lỗi
        # Khởi tạo người dùng mặc định và danh sách đánh giá
        self.user_manager.initialize_user("Default", self.chat_inner_frame, self.chatbox_label, self)
        # Tạo thư mục lưu suggestions nếu chưa tồn tại
        os.makedirs("suggestions", exist_ok=True)
        os.makedirs("assets_group/txt", exist_ok=True)
        username = self.user_manager.current_user
        if not os.path.exists(f"assets_group/txt/{username}.txt"):
            with open(f"assets_group/txt/{username}.txt", "w", encoding="utf-8") as f:
                pass  # tạo file trống để load về sau không lỗi
        self.load_chat_history()
        self.load_correction_log()

        # ➕ Hiển thị mốc thời gian mỗi lần mở mới
        now = datetime.datetime.now().strftime("%H:%M %p %A")
        self.create_chat_bubble(self.chat_inner_frame, f"🕒 {now}", "#D9D9D9", "black", anchor="w")

        # Thiết lập trạng thái mặc định cho mắt và miệng
        self.set_default_states()

        self.audio_queue = queue.Queue()
        self.recording = False

        # Cập nhật danh sách đánh giá ban đầu
        self.update_evaluation_listbox()
        self.stt_processing = False
        self.error_counts = {}
        self.camera_running = False
        self.last_failed_phrase = None
        self.grammar_log = {}

        pygame.mixer.init()
        self.send_arduino_data("C_0,0")

    def set_default_states(self):
        """Thiết lập trạng thái mặc định cho mắt và miệng khi bắt đầu ứng dụng."""
        try:
            # Thiết lập trạng thái mặc định cho mắt từ setup_eye.h
            with open("assets_group/h/setup_eye.h", "r") as eye_file:
                eye_lines = eye_file.readlines()
                if eye_lines:
                    eye_df_line = eye_lines[0].strip()  # Lấy dòng trạng thái mặc định (DF)
                    self.sync_eye_state(eye_df_line)

            # Thiết lập trạng thái mặc định cho miệng từ setup_mouth.h
            with open("assets_group/h/setup_mouth.h", "r") as mouth_file:
                mouth_lines = mouth_file.readlines()
                if mouth_lines:
                    mouth_df_line = mouth_lines[0].strip()  # Lấy dòng trạng thái mặc định (DF)
                    self.sync_mouth_state(mouth_df_line)
                else:
                    print("assets_group/h/setup_mouth.h is empty. No default mouth state found.")

        except FileNotFoundError as e:
            print(f"File not found: {e}")  # Debug: không tìm thấy file
        except Exception as e:
            print(f"Error in set_default_states: {e}")  # Debug lỗi

    def open_user_manager(self):
        """Mở cửa sổ quản lý người dùng."""
        self.user_manager.open_user_window(self.chat_inner_frame, self.chatbox_label, self)


    def toggle_recording(self):
        """Chuyển đổi giữa ghi âm và dừng ghi âm."""
        if self.recording:
            self.stop_recording()
            self.record_button.config(text="Record")  # Đổi lại thành nút "Record"
        else:
            self.start_recording()
            self.record_button.config(text="Stop")  # Đổi thành nút "Dừng"

    def create_main_layout(self):
        """Tạo giao diện chính của ứng dụng."""
        # Khung bên trái
        left_frame = tk.Frame(self.root, bg="white", width=400)
        left_frame.pack(side="left", fill="y", padx=5, pady=5)

        # Canvas hiển thị khuôn mặt
        self.canvas = tk.Canvas(left_frame, width=400, height=430, bg="peachpuff",
                                highlightbackground="black", highlightthickness=1, bd=2)
        self.canvas.pack(fill="both", padx=5, pady=5)

        # Khung trạng thái Arduino
        arduino_frame = tk.Frame(left_frame, bg="lightgrey", highlightbackground="black", highlightthickness=1)
        arduino_frame.pack(fill="x", padx=5, pady=5)

        tk.Label(arduino_frame, text="Arduino Connection & Controls", font=("Arial", 14), bg="lightgrey").pack(
            anchor="w"
        )

        arduino_control_frame = tk.Frame(arduino_frame, bg="lightgrey")
        arduino_control_frame.pack(fill="x", pady=5)

        # Nút kết nối Arduino
        self.connect_button = tk.Button(arduino_control_frame, text="Connect",
                                        command=lambda: self.arduino_connection.toggle_connection(
                                            self.connect_button, self.root))
        self.connect_button.pack(side="left", padx=5)

        # Nhãn hiển thị trạng thái Arduino
        self.arduino_label = tk.Label(arduino_control_frame,
                                      text="Arduino Status: Not Connected",
                                      font=("Arial", 10), bg="lightgrey")
        self.arduino_label.pack(side="left", padx=5)

        # Checkbox Eye
        self.eye_var = tk.BooleanVar(value=False)  # Biến kiểm tra trạng thái checkbox Eye
        tk.Checkbutton(arduino_control_frame, text="Eye", variable=self.eye_var,
                       command=self.toggle_eye, font=("Arial", 10), bg="lightgrey").pack(side="left", padx=5)

        # Chat Frame
        chat_frame = tk.Frame(self.root, bg="white")
        chat_frame.pack(fill="both", expand=True, padx=5, pady=(5, 5))

        # Khung chat kiểu Messenger
        self.chat_canvas = tk.Canvas(chat_frame, bg="white", highlightthickness=0)
        self.chat_scrollbar = tk.Scrollbar(chat_frame, orient="vertical", command=self.chat_canvas.yview)
        self.chat_inner_frame = tk.Frame(self.chat_canvas, bg="white")

        self.chat_inner_frame.bind(
            "<Configure>",
            lambda e: self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all"))
        )

        self.chat_window_id = self.chat_canvas.create_window(
            (0, 0),
            window=self.chat_inner_frame,
            anchor="nw"
        )

        self.chat_canvas.configure(yscrollcommand=self.chat_scrollbar.set)
        self.chat_inner_frame.bind("<Configure>",
                                   lambda e: self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all"),
                                                                        width=e.width))

        self.chat_canvas.pack(side="left", fill="both", expand=True)
        self.chat_scrollbar.pack(side="right", fill="y")

        # Control Frame
        control_frame = tk.Frame(self.root, bg="lightgray")
        control_frame.pack(fill="x", padx=5)

        # Nút Record và thanh âm lượng
        record_frame = tk.Frame(control_frame, bg="lightgray")
        record_frame.pack(fill="x", pady=2)

        self.record_button = tk.Button(record_frame, text="Record", command=self.toggle_recording)
        self.record_button.pack(side="left")

        self.volume_meter = tk.Canvas(record_frame, width=200, height=20, bg="lightgrey")
        self.volume_meter.pack(side="left")

        # Các nút User, Evaluate và Cam
        button_row = tk.Frame(control_frame, bg="lightgray")
        button_row.pack(fill="x", pady=2)

        user_button = tk.Button(button_row, text="User", command=self.open_user_manager)
        user_button.pack(side="left")

        evaluate_button = tk.Button(button_row, text="Evaluate", command=self.evaluate_and_display)
        evaluate_button.pack(side="left")

        self.cam_button = tk.Button(button_row, text="Cam [On]", command=self.toggle_camera)
        self.cam_button.pack(side="left")

        # Listbox Frame
        listbox_frame = tk.Frame(self.root, bg="white")
        listbox_frame.pack(fill="both", expand=True, padx=5,pady=10)

        self.evaluation_listbox = tk.Text(listbox_frame, height=8, font=("Arial", 12), wrap="word")
        self.evaluation_listbox.config(state="disabled")  # Chặn sửa
        self.evaluation_listbox.pack(fill="both", expand=True, padx=5)
        self.evaluation_listbox.bind("<Double-1>", self.on_listbox_double_click)
        self.evaluation_listbox.bind("<Enter>", lambda e: self.evaluation_listbox.bind_all(
            "<MouseWheel>", lambda e: self.evaluation_listbox.yview_scroll(int(-1 * (e.delta / 120)), "units")))
        self.evaluation_listbox.bind("<Leave>", lambda e: self.evaluation_listbox.unbind_all("<MouseWheel>"))

        # Camera Frame (ẩn theo mặc định)
        # Camera Frame (ẩn theo mặc định)
        self.camera_frame = tk.Frame(left_frame, width=400, height=300, bg="black")  # đổi self.root → left_frame
        self.camera_label = tk.Label(self.camera_frame)
        self.camera_label.pack()

        self.camera_enabled = False  # Trạng thái của camera
        # Khung nhập để phát âm đoạn text với khẩu hình
        speak_frame = tk.Frame(self.root, bg="lightgray")
        speak_frame.pack(fill="x", padx=5, pady=5)

        tk.Label(speak_frame, text="Practice Shadowing:", font=("Arial", 10)).pack(side="left", padx=5)
        self.speak_entry = tk.Entry(speak_frame, font=("Arial", 12), width=60)
        self.speak_entry.pack(side="left", padx=5)

        speak_button = tk.Button(speak_frame, text="Send", command=self.speak_text_with_mouth)
        speak_button.pack(side="left", padx=5)
        # Thêm khung nhập text test nhanh

        # --- Thêm vào trong button_row ---
        self.error_mode = tk.StringVar(value="none")
        modes = [
            ("None", "none"),
            ("Fluency (Stuttering)", "fluency"),
            ("Articulation", "articulation"),
            ("Voice Disorder", "voice"),
            ("Grammar", "grammar"),
        ]

        for label, val in modes:
            tk.Radiobutton(button_row, text=label, variable=self.error_mode,
                           value=val, indicatoron=False, bg="lightyellow", font=("Arial", 10)).pack(side="left", padx=2)

        def reposition_chat_frame(event):
            canvas_width = event.width
            self.chat_canvas.itemconfig(self.chat_window_id, width=canvas_width)

        self.chat_canvas.bind("<Configure>", reposition_chat_frame)
        # Chỉ bind khi con trỏ chuột nằm trong vùng chat_canvas
        self.chat_canvas.bind("<Enter>", lambda e: self.chat_canvas.bind_all("<MouseWheel>",
                                                                             lambda e: self.chat_canvas.yview_scroll(
                                                                                 int(-1 * (e.delta / 120)), "units")))
        self.chat_canvas.bind("<Leave>", lambda e: self.chat_canvas.unbind_all("<MouseWheel>"))

    def on_listbox_double_click(self, event):
        """Phát lại câu nói khi nhấn double-click trong ô thống kê lỗi."""
        try:
            index = self.evaluation_listbox.index(f"@{event.x},{event.y}")
            line_start = self.evaluation_listbox.index(f"{index} linestart")
            line_end = self.evaluation_listbox.index(f"{index} lineend")
            line_text = self.evaluation_listbox.get(line_start, line_end).strip()

            # Tách lấy phần nội dung lời nói
            import re
            match = re.search(r"'(.+?)'", line_text)
            if not match:
                return
            phrase = match.group(1)

            # Phát âm và hiện khẩu hình
            phonemes = self.text2mouth.convert(phrase)
            self.text2mouth.play_speech(phrase, phonemes, self.sync_mouth_state)

            if phrase in self.mouth_states:
                self.sync_mouth_state(phrase)

        except Exception as e:
            print(f"Lỗi khi xử lý double click: {e}")

    def run_passage_record(self, result):
        def after_record():
            self.show_submit_popup_for_passage(result)

        self._record_and_then("passage.wav", after_record)

    def show_submit_popup_for_passage(self, result):
        win = tk.Toplevel(self.root)
        win.title("📤 Gửi bài đọc")
        win.geometry("700x400")
        win.configure(bg="white")
        win.grab_set()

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

        def submit_and_process():
            win.destroy()
            audio_data, sr = sf.read("passage.wav")
            recognizer = WhisperONNX(
                encoder_path="ml/models/whisper/whisper_encoder_int8.onnx",
                decoder_path="ml/models/whisper/whisper_decoder_int8.onnx"
            )
            passage_text = recognizer.transcribe("passage.wav")

            from stuttering_detector import detect_stuttering_from_stt
            _, stutter_words, _ = detect_stuttering_from_stt(passage_text)
            result["fluency"] = {
                "error_rate": round(len(stutter_words) / max(1, len(passage_text.split())) * 100, 2)
            }

            predicted_class, confidence = detect_articulation_from_wav("passage.wav")
            result["articulation"] = {"class": predicted_class, "confidence": confidence}

            self.show_countdown("Voice Test", "Giữ âm /a/ trong 3 giây", 3,
                                lambda: self.screening_manager.run_voice(result))

        tk.Button(win, text="📤 Gửi bài", font=("Arial", 12, "bold"),
                  command=submit_and_process, bg="#2196F3", fg="white", padx=20, pady=8).pack(pady=15)

        win.attributes("-topmost", True)
        win.lift()

    def _record_and_then(self, filename, callback):
        """Ghi âm và sau đó chạy callback"""
        self.audio_data = []
        self.recording = True
        stream = sd.InputStream(samplerate=16000, channels=1, callback=self.audio_callback)
        stream.start()
        self.root.after(5000, lambda: self._stop_and_save(stream, filename, callback))

    def _stop_and_save(self, stream, filename, callback):
        stream.stop()
        stream.close()
        self.recording = False
        audio_array = np.concatenate(self.audio_data)
        sf.write(filename, audio_array, 16000)
        callback()

    def run_vowel_test(self, result):
        self.record_and_save("vowel.wav")
        feats = extract_features("vowel.wav")
        voice_class = predict_voice_disorder({
            "Jitter": feats[0], "Shimmer": feats[1], "GNE": feats[2], "Irregularity": feats[3],
            "Noise": feats[4], "OverallSeverity": feats[5], "mean_F0": feats[6], "SD_F0": feats[7],
            "Max_F0": feats[8], "Min_F0": feats[9]
        })
        result["voice"] = {"class": voice_class, "jitter": feats[0], "shimmer": feats[1]}

        self.show_countdown("Grammar Test", "Mô tả bức tranh (Cookie Theft)", 5,
                            lambda: self.run_grammar_test(result))

    def run_grammar_test(self, result):
        self.record_and_save("picture.wav")
        audio_data, sr = sf.read("picture.wav")
        recognizer = WhisperONNX(
            encoder_path="ml/models/whisper/whisper_encoder_int8.onnx",
            decoder_path="ml/models/whisper/whisper_decoder_int8.onnx"
        )
        picture_text = recognizer.transcribe("picture.wav")
        result["grammar"] = grammar_score(picture_text)

        # Lưu kết quả
        username = self.user_manager.current_user
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

        with open(f"results/{username}_screening_{timestamp}.json", "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

        plan = self.generate_personal_plan(result)
        with open(f"results/{username}_plan_{timestamp}.json", "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2)

        messagebox.showinfo("✅ Hoàn tất",
                            "Đã hoàn thành kiểm tra đầu vào.\nLộ trình luyện tập cá nhân hóa đã được tạo.")

    def close_camera(self):
        if self.cap.isOpened():
            self.cap.release()

    def evaluate_content(self, content):
        """Đánh giá nội dung từ file hiện tại và cập nhật listbox."""
        evaluations = self.evaluator.evaluate(content)  # Đánh giá nội dung
        # Xóa nội dung cũ trong listbox
        self.evaluation_listbox.delete(0, tk.END)  # Đảm bảo sử dụng đúng tên
        # Cập nhật nội dung mới vào listbox
        for item, count in evaluations.items():
            self.evaluation_listbox.insert(tk.END, f"'{item}' [{count} lần]")

    def update_evaluation_listbox(self):
        """Cập nhật danh sách đánh giá dưới dạng Text có tag màu."""
        if self.user_manager.current_user:
            username = self.user_manager.current_user
            try:
                # Ưu tiên đọc từ file JSON nếu có
                suggestion_path = f"suggestions/{username}_suggestions.json"
                if os.path.exists(suggestion_path):
                    with open(suggestion_path, "r", encoding="utf-8") as f:
                        self.evaluator.suggestions = json.load(f)
                else:
                    # Nếu không có thì phân tích lại từ file .txt
                    self.evaluator.analyze_file(f"assets_group/txt/{username}.txt")

                evaluations = self.evaluator.suggestions
                if hasattr(self, "correction_log"):
                    for phrase, count in self.correction_log.items():
                        key = phrase.strip()
                        if count > 0:
                            evaluations[key] = {"type": "fluency", "count": count}
                        elif key in evaluations:
                            del evaluations[key]  # Xóa nếu đã hết lỗi

                # Xóa nội dung cũ
                self.evaluation_listbox.config(state="normal")
                self.evaluation_listbox.delete("1.0", tk.END)

                colors = {
                    "fluency": "#fff4b2",
                    "articulation": "#cce5ff",
                    "voice": "#fcd3e1",
                    "grammar": "#e1ccfc",
                    "none": "#f2f2f2"
                }

                for tag, color in colors.items():
                    self.evaluation_listbox.tag_config(tag, background=color, font=("Arial", 11, "italic"))
                # ✅ Nếu có lịch sử nói đúng, loại bỏ khỏi danh sách lỗi

                # Gộp các lỗi trùng key bất chấp viết hoa/thường
                # Gộp lỗi trùng key, phân biệt đúng type
                merged_evaluations = {}
                for phrase, data in evaluations.items():
                    norm_phrase = phrase.lower().strip()
                    error_type = data.get("type", "none")
                    count = data.get("count", 1)

                    if norm_phrase in merged_evaluations:
                        merged_evaluations[norm_phrase]["count"] += count
                    else:
                        merged_evaluations[norm_phrase] = {
                            "type": error_type,
                            "count": count
                        }

                # Hiển thị listbox từ merged_evaluations
                for phrase, data in merged_evaluations.items():
                    tag = data.get("type", "none")
                    count = data.get("count", 1)

                    tag_text = tag.capitalize()
                    line_text = f"{tag_text:<10}  '{phrase}'  ({count} times)\n"

                    start_idx = self.evaluation_listbox.index(tk.INSERT)
                    self.evaluation_listbox.insert(tk.END, line_text)
                    end_idx = f"{start_idx} + {len(tag_text)}c"
                    self.evaluation_listbox.tag_add(tag, start_idx, end_idx)

                self.evaluation_listbox.config(state="disabled")

            except FileNotFoundError:
                print(f"File assets_group/txt/{username}.txt không tồn tại.")

    def show_evaluation(self):
        """Hiển thị trạng thái miệng khi nói câu đánh giá."""
        evaluation_text = "Tôi đánh giá bạn như sau"
        print(f"Evaluation text: {evaluation_text}")  # Debug

        # Chuyển đổi văn bản thành trạng thái miệng
        converted_text = self.text2mouth.convert(evaluation_text)
        print(f"Converted Text for evaluation: {converted_text}")  # Debug

        # Phát âm và đồng bộ trạng thái miệng
        self.text2mouth.play_speech(evaluation_text, converted_text, self.sync_mouth_state)

    def toggle_eye(self):
        """Bật hoặc tắt chế độ điều khiển mắt và lông mày."""
        if self.eye_var.get():  # Nếu checkbox được chọn
            try:
                # Đọc trạng thái DF từ file setup_eye.h
                with open("assets_group/h/setup_eye.h", "r") as file:
                    lines = file.readlines()
                    df_line = lines[0].strip()  # Lấy dòng đầu tiên (DF)


                # Hiển thị trạng thái DF và gửi đến Arduino
                self.sync_eye_state(df_line)

                # Khởi động luồng để thay đổi trạng thái mắt ngẫu nhiên
                self.eye_thread = threading.Thread(target=self.random_eye_states, daemon=True)
                self.eye_thread.start()

            except Exception as e:
                print(f"Error in toggle_eye: {e}")  # Debug lỗi
        else:
            # Dừng luồng thay đổi trạng thái nếu checkbox bị bỏ chọn
            self.eye_thread = None

    def random_eye_states(self):
        """Hiển thị trạng thái mắt và lông mày ngẫu nhiên mỗi 10 giây."""
        try:
            while self.eye_var.get():  # Chỉ chạy khi checkbox Eye được chọn
                with open("assets_group/h/setup_eye.h", "r") as file:
                    lines = file.readlines()[1:]  # Bỏ qua dòng đầu tiên (DF)
                    if not lines:
                        print("No random states available in assets_group/h/setup_eye.h")
                        break
                    random_state = random.choice(lines).strip()  # Chọn ngẫu nhiên một trạng thái
                    self.sync_eye_state(random_state)  # Hiển thị trạng thái ngẫu nhiên
                    time.sleep(0.15)  # Giữ trạng thái trong 0.5 giây
                    self.sync_eye_state("DF 0,0,-3,-3,3,3,0,0,0,0")  # Quay về trạng thái DF
                time.sleep(3)  # Chờ 5 giây trước khi chọn trạng thái tiếp theo
        except Exception as e:
            print(f"Error in random_eye_states: {e}")  # Debug lỗi

    def sync_eye_state(self, state_line):
        """Đồng bộ trạng thái mắt và lông mày, gửi dữ liệu qua callback đến Arduino."""
        try:
            # Phân tích dòng trạng thái
            state_name, raw_values = state_line.split(maxsplit=1)
            values = list(map(int, raw_values.split(',')))

            # Cập nhật các điểm điều khiển
            self.state_manager.snl_calculator.apply_snl_to_points(
                values, self.control_points, self.original_points
            )

            # ✅ Xóa trước khi vẽ lại để tránh chồng hình
            self.canvas.delete("eyes")
            self.canvas.delete("eyebrows")
            self.canvas.delete("nose")

            # ✅ Vẽ lại các bộ phận
            self.face_drawer.draw_eyes()
            self.face_drawer.draw_eyebrows()
            self.face_drawer.draw_nose()

            # Gửi dữ liệu đến Arduino
            data_to_send = f"E_{','.join(map(str, values))}"
            self.arduino_update_callback(data_to_send)

        except Exception as e:
            print(f"Error in sync_eye_state: {e}")

    def sync_mouth_state(self, part):
        """Đồng bộ trạng thái miệng và gửi dữ liệu qua Arduino."""
        if part in self.mouth_states:
            # Lấy trạng thái SNL tương ứng
            snl = self.mouth_states[part]
            # Cập nhật control_points dựa trên original_points
            self.state_manager.snl_calculator.apply_snl_to_points(
                snl, self.control_points, self.original_points
            )
            self.face_drawer.update_dynamic_parts()
            # Tạo chuỗi dữ liệu để gửi
            mouth_data = f"M_{','.join(map(str, snl[:11]))}"
            self.send_arduino_data(mouth_data)  # Gửi dữ liệu qua Arduino

    def display_states_sequentially(self, states):
        """Display mouth states sequentially on the canvas."""
        for state_code in states:
            if state_code in self.mouth_states:
                snl = self.mouth_states[state_code]
                self.state_manager.snl_calculator.apply_snl_to_points(
                    snl, self.control_points, self.original_points
                )
                self.face_drawer.update_dynamic_parts()
                self.send_arduino_data()
                time.sleep(0.5)  # 150ms delay

    def send_arduino_data(self, data=None):
        """Gửi dữ liệu qua Arduino."""
        if hasattr(self, 'arduino_label') and self.arduino_label.winfo_exists():
            # Cập nhật nhãn hiển thị trên giao diện nếu tồn tại
            self.arduino_label.config(text=data)
        if self.arduino_connection.is_connected:
            self.arduino_connection.send_data(data)

    def speak_and_process(self):
        """Ghi âm trực tiếp và nhận diện STT bằng WhisperONNX."""
        self.audio_data = []
        self.recording = True
        self.record_stream = sd.InputStream(samplerate=16000, channels=1, callback=self.audio_callback)
        self.record_stream.start()

        self.root.after(5000, self.stop_and_recognize)

    def stop_and_recognize(self):
        self.process_audio("temp_record.wav")

    def run_screening(self):
        self.screening_manager.start_screening()

    def show_countdown(self, title, message, seconds, callback):
        countdown_win = tk.Toplevel(self.root)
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

    def generate_personal_plan(self, result):
        flu = result["fluency"]["error_rate"] / 10
        art = 1 if result["articulation"]["error"] else 0
        voi = (result["voice"]["jitter"] / 2) + (result["voice"]["shimmer"] / 5)
        gra = (100 - result["grammar"]["score"]) / 20

        total = flu + art + voi + gra + 0.001
        weights = {
            "fluency": round(flu / total * 12),
            "articulation": round(art / total * 12),
            "voice": round(voi / total * 12),
            "grammar": round(gra / total * 12)
        }

        return weights

    def run_daily_practice(self):
        username = self.user_manager.current_user
        latest_plan = sorted([f for f in os.listdir("results") if f.startswith(username + "_plan")])[-1]
        with open("results/" + latest_plan, "r") as f:
            plan = json.load(f)

        for module, minutes in plan.items():
            if minutes == 0:
                continue
            messagebox.showinfo("Practice", f"Luyện {module} trong {minutes} phút")
            # Tùy theo module, gọi tương ứng
            if module == "fluency":
                self.text2mouth.play_speech("Let’s speak slowly together", ["A0", "E0", "IY"], self.sync_mouth_state)
            elif module == "articulation":
                self.text2mouth.play_speech("Say: three, father, think", ["A0", "AW", "AA"], self.sync_mouth_state)
            elif module == "voice":
                self.text2mouth.play_speech("Hold: aaaaaa", ["AA"] * 10, self.sync_mouth_state)
            elif module == "grammar":
                self.text2mouth.play_speech("Say: He went to school", ["IY", "OW", "U0"], self.sync_mouth_state)

    def show_custom_popup_to_record(self, callback):
        popup = tk.Toplevel(self.root)
        popup.title("🎙 Chuẩn bị ghi âm")
        popup.geometry("300x150")
        popup.configure(bg="white")
        popup.grab_set()

        tk.Label(popup, text="Bấm nút bên dưới để bắt đầu nói", font=("Arial", 12), bg="white").pack(pady=10)

        def start_recording():
            popup.destroy()
            callback()

        tk.Button(popup, text="🎤 Bắt đầu ghi", command=start_recording,
                  bg="green", fg="white", font=("Arial", 12)).pack(pady=10)

    def record_and_save(self, filename):
        messagebox.showinfo("Ghi âm", "Bấm OK và bắt đầu nói.")
        self.audio_data = []
        self.recording = True
        self.record_stream = sd.InputStream(samplerate=16000, channels=1, callback=self.audio_callback)
        self.record_stream.start()
        time.sleep(5)
        self.record_stream.stop()
        self.record_stream.close()
        self.recording = False
        audio_array = np.concatenate(self.audio_data)
        sf.write(filename, audio_array, 16000)

    def evaluate_and_display(self):
        """Đánh giá nội dung từ file chatbox, hiển thị trên chatbox và canvas."""
        # Đọc nội dung từ chatbox
        username = self.user_manager.current_user
        with open(f"assets_group/txt/{username}.txt", "r", encoding="utf-8") as f:
            chat_content = f.read()

        # Tìm câu gần cuối có thẻ [đánh giá] trong nội dung chatbox
        old_text = ""
        for line in reversed(chat_content.split("\n")):
            if line.startswith("[đánh giá]"):
                old_text = line.replace("[đánh giá] ", "")
                break

        # Tính toán tỷ lệ nói sai và các câu nói sai nhiều nhất
        lines = chat_content.split("\n")
        total_robot_lines = sum(1 for line in lines if line.startswith("Robot:"))
        incorrect_robot_lines = sum(1 for line in lines if "try saying" in line.lower())

        error_rate = (incorrect_robot_lines / total_robot_lines) * 100 if total_robot_lines > 0 else 0

        incorrect_phrases = {}
        pattern = r'Try saying "(.*?)"'
        matches = re.findall(pattern, chat_content)

        for phrase in matches:
            if phrase in incorrect_phrases:
                incorrect_phrases[phrase] += 1
            else:
                incorrect_phrases[phrase] = 1

        # Chuyển các cụm từ sai thành chuỗi
        incorrect_phrases_str = ", ".join(
            [f"'{phrase}' [{count} lần]" for phrase, count in incorrect_phrases.items()]
        )

        # Nội dung mới để đánh giá
        evaluation_text = (
            f"Tỷ lệ nói sai của bạn là {error_rate:.2f}%; "
            f"Các câu nói sai nhiều nhất là: {incorrect_phrases_str}."
        )

        # Gộp tình trạng cũ và tình trạng mới
        ai_input = f"Tình trạng cũ: {old_text}\nTình trạng mới: {evaluation_text}"

        # Gửi yêu cầu tới OpenAI API
        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a friendly speech therapist. Your task is to evaluate the progress of a child in overcoming stuttering or speech errors. Respond in English in no more than 50 words."
                        ),
                    },
                    {"role": "user", "content": ai_input},
                ],
                max_tokens=100,
            )
            ai_evaluation = response['choices'][0]['message']['content'].strip()
        except Exception as e:
            ai_evaluation = f"Lỗi khi gọi API: {e}"

        # Thêm đánh giá mới vào chatbox
        evaluation_with_tag = f"[đánh giá]{evaluation_text}"
        self.update_chat_display("[Evaluation]", ai_evaluation)

        # **Cập nhật trạng thái canvas từ phản hồi**
        converted_text = self.text2mouth.convert(ai_evaluation)
        self.text2mouth.play_speech(ai_evaluation, converted_text, self.sync_mouth_state)
        self.evaluator.analyze_file(f"assets_group/txt/{self.user_manager.current_user}.txt")
        self.save_suggestions_to_file()
        # ➕ Lưu evaluator.suggestions vào file JSON khi đánh giá xong
        try:
            with open(f"suggestions/{self.user_manager.current_user}_suggestions.json", "w", encoding="utf-8") as f:
                json.dump(self.evaluator.suggestions, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Lỗi] Không thể lưu evaluator.suggestions: {e}")


    def save_current_user_chat(self):
        if self.user_manager.current_user:
            username = self.user_manager.current_user
            # ➕ Nếu có file suggestions thì load lại
            suggestion_path = f"suggestions/{username}_suggestions.json"
            if os.path.exists(suggestion_path):
                try:
                    with open(suggestion_path, "r", encoding="utf-8") as f:
                        self.evaluator.suggestions = json.load(f)
                    evaluations = self.evaluator.suggestions  # Gán lại cho đoạn hiển thị
                except Exception as e:
                    print(f"[Lỗi] Không thể load suggestions từ file: {e}")

            chat_lines = []
            for frame in self.chat_inner_frame.winfo_children():
                if not frame.winfo_children():
                    continue
                role = getattr(frame, "role", None)
                # Duyệt tất cả children vì có thể không phải label đơn
                text = ""

                def find_text_recursive(widget):
                    nonlocal text
                    for child in widget.winfo_children():
                        try:
                            t = child.cget("text").strip()
                            # Bỏ qua tên bot "TalkiEVbot"
                            if t and t != "TalkiEVbot":
                                text = t
                        except Exception:
                            pass
                        find_text_recursive(child)

                find_text_recursive(frame)
                if not text:
                    continue  # Không tìm được text → bỏ qua

                if role == "time":
                    chat_lines.append(f"Time: {text}")
                elif role == "bot":
                    chat_lines.append(f"Robot: {text}")
                elif role == "user":
                    chat_lines.append(f"User: {text}")

            with open(f"assets_group/txt/{username}.txt", "w", encoding="utf-8") as file:
                for line in chat_lines:
                    file.write(line + "\n")
    def setup_camera(self):
        """Khởi tạo camera và bắt đầu luồng."""
        if self.cap is None or not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 800)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 600)

        if not self.cap.isOpened():
            tk.messagebox.showerror("Error", "Cannot access camera")
            return

        self.camera_running = True
        self.camera_thread = threading.Thread(target=self.update_camera_feed, daemon=True)
        self.camera_thread.start()
    def update_camera_feed(self):
        mp_face_mesh = mp.solutions.face_mesh
        face_mesh = mp_face_mesh.FaceMesh(static_image_mode=False, max_num_faces=1)

        def camera_thread():
            prev_command = None
            while self.running:
                ret, frame = self.cap.read()
                if not ret or frame is None:
                    time.sleep(0.05)  # chờ nhẹ tránh CPU cao
                    continue

                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = face_mesh.process(frame_rgb)

                if results.multi_face_landmarks:
                    # Phát hiện cảm xúc
                    from emotion_detector import detect_emotion_with_mediapipe

                    frame = detect_emotion_with_mediapipe(frame)

                    face_landmarks = results.multi_face_landmarks[0]

                    # Lấy điểm mốc trung tâm mặt (mũi): điểm 1
                    nose_landmark = face_landmarks.landmark[1]  # bạn có thể đổi thành 168 để lấy mắt
                    frame_h, frame_w, _ = frame.shape
                    x = int(nose_landmark.x * frame_w)
                    y = int(nose_landmark.y * frame_h)

                    # Tính sai lệch so với tâm màn hình
                    error_x = x - frame_w // 2
                    error_y = y - frame_h // 2

                    threshold = 15  # pixel lệch tối thiểu mới điều chỉnh

                    if abs(error_x) > threshold:
                        self.cam_pan = error_x * 0.02
                    else:
                        self.cam_pan = 90  # reset về giữa nếu lệch nhỏ

                    if abs(error_y) > threshold:
                        self.cam_tilt += error_y * 0.02
                    else:
                        self.cam_tilt = 90  # reset về giữa nếu lệch nhỏ

                    self.cam_pan = max(0, min(180, self.cam_pan))
                    self.cam_tilt = max(0, min(180, self.cam_tilt))

                    def convert(v):
                        return round((v - 1) / 179 * 6 - 3)

                    a = max(-3, min(3, int(convert(self.cam_pan))))
                    b = max(-3, min(3, int(convert(self.cam_tilt))))
                    command = f"C_{a},{b}"

                    if command != prev_command and self.cam_button.cget("text") == "Cam [Off]":
                        self.send_arduino_data(command)
                        prev_command = command

                    # Vẽ điểm mũi
                    cv2.circle(frame, (x, y), 6, (0, 255, 0), -1)

                # Resize hiển thị
                frame_resized = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), (400, 300))
                img = Image.fromarray(frame_resized)
                imgtk = ImageTk.PhotoImage(image=img)
                self.camera_label.config(image=imgtk)
                self.camera_label.imgtk = imgtk

        threading.Thread(target=camera_thread, daemon=True).start()

    def start_recording(self):
        """Bắt đầu ghi âm và hiển thị thanh âm lượng."""
        self.recording = True
        self.audio_data = []
        self.update_volume_meter(0)  # Reset thanh âm lượng
        self.record_stream = sd.InputStream(
            samplerate=16000,
            channels=1,
            callback=self.audio_callback
        )
        self.record_stream.start()
        self.root.after(100, self.update_volume_display)  # Cập nhật hiển thị âm lượng

    def stop_recording(self):
        """Dừng ghi âm và xử lý dữ liệu."""
        if self.recording:
            self.recording = False
            time.sleep(0.3)
            self.record_stream.stop()
            self.record_stream.close()

            if len(self.audio_data) == 0:
                print("Không có dữ liệu âm thanh được ghi.")
                return

            # Ghi âm thanh thành file tạm
            full_audio = np.concatenate(self.audio_data)
            self.audio_data = []
            sf.write("temp_record.wav", full_audio, 16000)

            # Xử lý STT từ file
            self.process_audio("temp_record.wav")

            self.record_button.config(text="Record")

    def audio_callback(self, indata, frames, time, status):
        """Nhận dữ liệu âm thanh từ microphone."""
        if status:
            print(f"Audio status: {status}")
        volume_norm = np.linalg.norm(indata) * 10
        self.audio_queue.put(volume_norm)
        if not hasattr(self, 'skip_frames'):
            self.skip_frames = 5

        if self.skip_frames > 0:
            self.skip_frames -= 1
            return

        volume_norm = np.linalg.norm(indata) * 10
        if volume_norm < 2:
            return

        if self.recording:
            self.audio_data.append(indata.copy())
        self.audio_queue.put(volume_norm)

    def update_volume_display(self):
        """Cập nhật thanh hiển thị âm lượng trong giao diện."""
        if self.recording:
            try:
                volume = self.audio_queue.get_nowait()
                self.update_volume_meter(volume)
            except queue.Empty:
                pass
            self.root.after(100, self.update_volume_display)  # Lặp lại sau 100ms

    def update_volume_meter(self, volume):
        """Cập nhật chiều dài thanh âm lượng."""
        self.volume_meter.delete("all")
        width = int(min(max(volume, 0), 100))  # Giới hạn từ 0 đến 100
        self.volume_meter.create_rectangle(0, 0, width * 2, 20, fill="green")

    def process_audio(self, file_path):
        """Xử lý STT từ file .wav trong thread."""

        def run_inference():
            if self.stt_processing:
                print("Đã có một quá trình STT đang chạy, bỏ qua lần này.")
                return
            self.stt_processing = True

            try:
                recognizer = sr.Recognizer()
                with sr.AudioFile(file_path) as source:
                    audio = recognizer.record(source, duration=None)  # Ghi đầy đủ, tránh tự cắt

                input_text = recognizer.recognize_google(audio)
                print(f"Nhận diện giọng nói: {input_text}")

                mode = self.error_mode.get()

                if mode == "fluency":
                    from stuttering_detector import detect_stuttering_from_stt
                    corrected_text, stutter_words, original = detect_stuttering_from_stt(input_text)
                    # ✅ Ghi lại lịch sử đúng/sai
                    if not hasattr(self, "correction_log"):
                        self.correction_log = {}

                    key = corrected_text.lower().strip()
                    if key not in self.correction_log:
                        self.correction_log[key] = 0

                    # Nếu nói sai → cộng
                    if stutter_words:
                        self.correction_log[key] += 1
                        self.save_correction_log()
                    # Nếu nói đúng → trừ (không âm)
                    else:
                        self.correction_log[key] = max(0, self.correction_log[key] - 1)
                        self.save_correction_log()

                    corrected_phrase_key = corrected_text.lower().strip()  # ✅ Gán biến này sớm để dùng sau
                    if not hasattr(self, "recent_corrected_phrases"):
                        self.recent_corrected_phrases = set()
                    if stutter_words:
                        self.recent_corrected_phrases.add(corrected_phrase_key)

                    phrase_key = original.lower().strip()

                    # Nếu nói đúng lại cụm từng nói sai
                    self.save_current_user_chat()
                    self.evaluator.analyze_file(f"assets_group/txt/{self.user_manager.current_user}.txt")

                    # Áp dụng lại correction_log để không mất số lỗi thực tế
                    if hasattr(self, "correction_log"):
                        for phrase, count in self.correction_log.items():
                            if phrase in self.evaluator.suggestions:
                                self.evaluator.suggestions[phrase]["count"] = count
                            else:
                                self.evaluator.suggestions[phrase] = {"type": "fluency", "count": count}

                    self.evaluator.previous_counts = {
                        k: v["count"] for k, v in self.evaluator.suggestions.items()
                    }

                    previous_count = self.evaluator.previous_counts.get(corrected_phrase_key, 0)
                    new_count = self.evaluator.suggestions.get(corrected_phrase_key, {}).get("count", 0)

                    if corrected_phrase_key in self.evaluator.previous_counts and previous_count > new_count:
                        praise_prompt = (
                            f"The child just said the correct phrase: '{corrected_phrase_key}', which they previously stuttered on.\n"
                            f"Praise them in English using a short, cheerful sentence (under 20 words). "
                            f"Say something encouraging like: 'Great job!' or 'You said it perfectly!'"
                        )
                        try:
                            praise_response = openai.ChatCompletion.create(
                                model="gpt-3.5-turbo",
                                messages=[
                                    {
                                        "role": "system",
                                        "content": (
                                            "You are a cheerful speech therapist for children. "
                                            "Always praise the child in English when they say a previously incorrect phrase correctly. "
                                            "Use exclamation marks. Avoid repeating instructions. Focus on encouragement."
                                        )
                                    },
                                    {"role": "user", "content": praise_prompt}
                                ],
                                max_tokens=60,
                                temperature=0.9
                            )
                            ai_response = praise_response["choices"][0]["message"]["content"].strip()
                        except:
                            ai_response = f"🎉 You said '{corrected_phrase_key}' correctly! Great job!"

                        self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))
                        self.save_current_user_chat()
                        self.update_evaluation_listbox()
                        return  # ✅ Ngắt vì đã khen

                    if not stutter_words:
                        corrected_phrase_key = corrected_text.lower().strip()
                        if (hasattr(self, 'recent_corrected_phrases')
                                and corrected_phrase_key in self.recent_corrected_phrases
                                and corrected_phrase_key in self.evaluator.suggestions):

                            praise_prompt = (
                                f"The child just said the correct phrase: '{corrected_phrase_key}', which they previously stuttered on.\n"
                                f"Praise them in English using a short, cheerful sentence (under 20 words). "
                                f"Say something encouraging like: 'Great job!' or 'You said it perfectly!'"
                            )

                            try:
                                praise_response = openai.ChatCompletion.create(
                                    model="gpt-3.5-turbo",
                                    messages=[
                                        {
                                            "role": "system",
                                            "content": (
                                                "You are a cheerful speech therapist for children. "
                                                "Always praise the child in English when they say a previously incorrect phrase correctly. "
                                                "Use exclamation marks. Avoid repeating instructions. Focus on encouragement."
                                            )
                                        },
                                        {"role": "user", "content": praise_prompt}
                                    ],
                                    max_tokens=60,
                                    temperature=0.9
                                )
                                ai_response = praise_response["choices"][0]["message"]["content"].strip()

                                if f"'{corrected_phrase_key}'" not in ai_response.lower():
                                    ai_response = f"You said '{corrected_phrase_key}' correctly! " + ai_response

                            except Exception:
                                ai_response = f"✅ Great job saying '{correct_key}'!"

                            self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))
                            self.recent_corrected_phrases.remove(corrected_phrase_key)
                            self.save_current_user_chat()
                            self.update_evaluation_listbox()

                            del self.last_failed_phrase
                            return
                        elif (corrected_phrase_key not in self.evaluator.suggestions or
                              self.evaluator.suggestions.get(corrected_phrase_key, {}).get("count", 0) == 0):
                            # ✅ Câu nói đúng chưa từng sai → phản hồi như mode none
                            ai_response = self.chat_app.quydoi(input_text, mode="none")
                            self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))
                            self.save_current_user_chat()
                            return

                    # Nếu nói sai (stutter)
                    if stutter_words:
                        self.evaluator.suggestions[corrected_text.strip()] = {
                            "type": "fluency",
                            "count": self.evaluator.suggestions.get(corrected_text.strip(), {}).get("count", 0) + 1
                        }
                        self.root.after(0, lambda: self.highlight_stuttered_words(None, stutter_words))
                        self.save_suggestions_to_file()
                        phrase_key = original.lower().strip()
                        self.error_counts[phrase_key] = self.error_counts.get(phrase_key, 0) + 1
                        count = self.error_counts[phrase_key]

                        # Phản hồi theo mức độ
                        if count == 1:
                            tone = "gentle encouragement"
                        elif count <= 3:
                            tone = "friendly reminder with light correction"
                        elif count <= 6:
                            tone = "clear and firm guidance"
                        else:
                            tone = "motivational and confident support for repeated mistakes"

                        prompt = (
                            f"The child just stuttered by saying: '{original}', and the correct fluent phrase is: '{corrected_text}'."
                            f"Respond in English with a {tone} tone. Give a kind correction to help the child speak fluently. Avoid mentioning specific phonemes. End with a motivating phrase. Keep under 30 words."
                            f"End with an encouraging sentence. Use English only. Keep it under 30 words."
                        )

                        try:
                            response = openai.ChatCompletion.create(
                                model="gpt-3.5-turbo",
                                messages=[
                                    {"role": "system",
                                     "content": "You are a supportive speech therapy robot for children. Always respond in English with empathy and clarity."},
                                    {"role": "user", "content": prompt}
                                ],
                                max_tokens=80,
                                temperature=0.9
                            )
                            try_saying = f"Try saying \"{corrected_text}\" slowly."
                            paraphrase1 = random.choice([
                                "Let's try it together.",
                                "We can practice it together.",
                                "Let's say it step by step.",
                                "Try repeating it with me.",
                                "We'll say it together slowly."
                            ])

                            ai_response = f"{try_saying} {paraphrase1}"
                        except Exception:
                            ai_response = f"Try saying '{corrected_text}' slowly and clearly. You can do it!"

                        self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))
                        self.save_current_user_chat()
                        self.update_evaluation_listbox()
                        return


                elif mode == "voice":
                    from voice_feature_extractor import extract_features
                    from voice_disorder_detector import predict_voice_disorder
                    from voice_therapy_guide import suggest_voice_therapy

                    features = extract_features(file_path)

                    if features is None:
                        ai_response = "⚠️ Unable to analyze voice features. Please try again with a clearer recording."
                    else:
                        features_dict = {
                            "Jitter": features[0], "Shimmer": features[1], "GNE": features[2],
                            "Irregularity": features[3], "Noise": features[4], "OverallSeverity": features[5],
                            "mean_F0": features[6], "SD_F0": features[7], "Max_F0": features[8], "Min_F0": features[9]
                        }

                        result = predict_voice_disorder(features_dict)

                        if result == "healthy":
                            ai_response = "✅ Your voice sounds healthy! Keep up the good work."
                        else:
                            therapy = "\n".join(suggest_voice_therapy())
                            ai_response = f"⚠️ Detected voice disorder: {result}.\n\nRecommended Exercises:\n{therapy}"

                    self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))

                elif mode == "articulation":
                    try:
                        from deep_articulation_detector import detect_articulation_from_wav
                        result = detect_articulation_from_wav(file_path)

                        if result is True:
                            ai_response = "❌ Articulation error detected. Let's practice again!"
                        elif result is False:
                            ai_response = "✅ Good pronunciation! Keep it up!"
                        else:
                            ai_response = "⚠️ Unable to analyze. Please try again."
                    except Exception as e:
                        ai_response = f"❌ Error analyzing articulation: {e}"

                    self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))

                elif mode == "grammar":
                    self.save_current_user_chat()
                    self.evaluator.analyze_file(f"assets_group/txt/{self.user_manager.current_user}.txt")

                    def normalize(text):
                        return re.sub(r'[^\w\s]', '', text).strip().lower()

                    normalized_input = normalize(input_text)

                    # ✅ Lưu lại trạng thái lỗi cũ
                    previous_counts = {
                        k: v["count"] for k, v in self.evaluator.suggestions.items() if v.get("type") == "grammar"
                    }

                    found_match = False

                    # ✅ Check nếu câu đúng lại → giảm lỗi
                    for phrase, data in list(self.evaluator.suggestions.items()):
                        if data.get("type") == "grammar" and normalize(phrase) == normalized_input:
                            self.evaluator.suggestions[phrase]["count"] -= 1
                            if self.evaluator.suggestions[phrase]["count"] <= 0:
                                del self.evaluator.suggestions[phrase]
                            self.save_suggestions_to_file()
                            self.update_evaluation_listbox()

                            prev = previous_counts.get(phrase, 0)
                            curr = self.evaluator.suggestions.get(phrase, {}).get("count", 0)

                            if prev > curr:
                                praise_prompt = (
                                    f"The child just said the correct sentence: '{phrase}', which they previously said incorrectly. "
                                    f"Praise them in English with a short cheerful sentence without punctuation"
                                )
                                try:
                                    praise_response = openai.ChatCompletion.create(
                                        model="gpt-3.5-turbo",
                                        messages=[
                                            {"role": "system",
                                             "content": "You are a cheerful English tutor for children."},
                                            {"role": "user", "content": praise_prompt}
                                        ],
                                        max_tokens=60
                                    )
                                    ai_response = praise_response["choices"][0]["message"]["content"].strip()
                                except Exception:
                                    ai_response = f"✅ Great job saying '{phrase}' correctly"
                                self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))
                            else:
                                ai_response = self.chat_app.quydoi(input_text, mode="none")
                                self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))
                            return  # ⛔ Ngừng tại đây vì đã xử lý xong

                    # ✅ Nếu không trùng lỗi cũ → kiểm tra có sai không
                    ai_response = self.chat_app.quydoi(f"*{input_text.strip()}*")
                    match = re.search(r"\*(.*?)\*", ai_response)

                    if match:
                        corrected = match.group(1).strip()
                        if normalize(corrected) != normalize(input_text):
                            key = corrected.lower().strip()
                            self.evaluator.suggestions[key] = {
                                "type": "grammar",
                                "count": self.evaluator.suggestions.get(key, {}).get("count", 0) + 1
                            }
                            self.save_suggestions_to_file()
                            self.update_evaluation_listbox()
                            self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))
                            return

                    else:
                        # ✅ GPT không trả về *...* → fallback dùng fix_grammar
                        corrected = self.chat_app.fix_grammar(input_text).strip()
                        if normalize(corrected) != normalize(input_text):
                            key = corrected.lower().strip()
                            self.evaluator.suggestions[key] = {
                                "type": "grammar",
                                "count": self.evaluator.suggestions.get(key, {}).get("count", 0) + 1
                            }
                            self.save_suggestions_to_file()
                            self.update_evaluation_listbox()
                            self.root.after(0, lambda: self.update_chat_display(input_text, f"*{corrected}*"))
                            return

                    # ✅ Không có lỗi → trả lời như mode none
                    ai_response = self.chat_app.quydoi(input_text, mode="none")
                    self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))

                else:  # mode == "none"
                    ai_response = self.chat_app.quydoi(input_text, mode="none")
                    self.root.after(0, lambda: self.update_chat_display(input_text, ai_response))

            except Exception as e:
                print(f"Lỗi khi nhận diện STT: {e}")
                self.root.after(0, lambda err=e: messagebox.showerror("Lỗi", f"Đã xảy ra lỗi: {err}"))
            finally:
                self.stt_processing = False

        threading.Thread(target=run_inference, daemon=True).start()

    def update_chat_display(self, input_text, ai_response):
        # 👤 Bubble người dùng
        self.create_chat_bubble(self.chat_inner_frame, input_text, "#C23545", "white", anchor="e")

        # 🤖 Bubble hệ thống (phải tạo xong trước rồi mới cập nhật avatar)
        self.create_chat_bubble(self.chat_inner_frame, ai_response, "#f0f0f0", "black", anchor="w")

        # ✅ Đổi avatar đúng theo nội dung phản hồi bot (sau khi bubble đã tồn tại)
        if any(x in ai_response.lower() for x in
               ["great job", "you said", "✅", "perfectly", "keep it up", "well done"]):
            self.update_avatar("happy")
        elif any(x in ai_response.lower() for x in
                 ["try saying", "did you mean", "mistake", "error", "❌", "⚠️", "say it again"]):
            self.update_avatar("sad")
        else:
            self.update_avatar("neutral")

        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)

        # Đồng bộ khẩu hình
        converted_text = self.text2mouth.convert(ai_response)
        self.text2mouth.play_speech(ai_response, converted_text, self.sync_mouth_state)

        self.save_current_user_chat()
        self.update_evaluation_listbox()

    def toggle_camera(self):
        """Bật hoặc tắt camera hoàn toàn, vẫn giữ tính năng tracking khi bật lại."""
        if self.camera_enabled:
            # 🛑 Tắt camera
            self.camera_enabled = False
            self.cam_button.config(text="Cam [On]")
            self.camera_frame.pack_forget()

            if self.cap and self.cap.isOpened():
                self.cap.release()  # Giải phóng tài nguyên camera
            self.camera_running = False
        else:
            # ✅ Bật lại camera + khởi động tracking
            self.camera_enabled = True
            self.cam_button.config(text="Cam [Off]")
            self.camera_frame.pack(padx=5, pady=0)

            # Reset lại tracking
            self.tracker = dlib.correlation_tracker()
            self.tracking_face = False

            # Bật lại camera nếu trước đó đã tắt
            if not self.camera_running:
                self.setup_camera()

    def close_app(self):
        """Dừng camera và đóng ứng dụng."""
        self.running = False  # Dừng luồng camera
        if self.cap.isOpened():
            self.cap.release()  # Giải phóng tài nguyên camera
        self.root.destroy()  # Đóng cửa sổ Tkinter

        if self.recording:
            self.stop_recording()  # Dừng ghi âm nếu đang ghi

    def open_setup_app(self):
        """Mở ứng dụng Setup."""
        self.camera_running = False
        if self.cap and self.cap.isOpened():
            self.cap.release()
        os.system(f'"{sys.executable}" "project_py/apps/Setup_app.py"')
        sys.exit(0)

    def highlight_stuttered_words(self, original_text, stuttered_words):
        if original_text:
            self.create_chat_bubble(self.chat_inner_frame, original_text, "#C23545", "white", anchor="e")


    def test_manual_text(self):
        input_text = self.manual_entry.get().strip()
        if not input_text:
            return

        if self.error_mode.get() == "fluency":
            from stuttering_detector import detect_stuttering_from_stt
            corrected_text, stutter_words, original = detect_stuttering_from_stt(input_text)

            if stutter_words:
                self.create_chat_bubble(self.chat_inner_frame, original, "#C23545", "white", anchor="e")

                phrase_key = original.lower().strip()
                self.error_counts[phrase_key] = self.error_counts.get(phrase_key, 0) + 1
                count = self.error_counts[phrase_key]

                if count == 1:
                    tone = "gentle and encouraging"
                elif count <= 3:
                    tone = "friendly but slightly more serious"
                elif count <= 6:
                    tone = "clear, firm but still supportive"
                else:
                    tone = "motivational and confident to help the child overcome repeated mistakes"

                prompt = (
                    f"A child just stuttered. They said: '{original}', but the correct fluent phrase is: '{corrected_text}'.\n"
                    f"Generate a short English response in a {tone} tone. "
                    f"Make sure to include the correct phrase '{corrected_text}' in single quotes. "
                    f"Keep it under 30 words. Avoid discussing phonemes."
                )

                try:
                    try_saying = f"Try saying \"{corrected_text}\" slowly."
                    paraphrase1 = random.choice([
                        "Let's try it together.",
                        "We can practice it together.",
                        "Let's say it step by step.",
                        "Try repeating it with me.",
                        "We'll say it together slowly."
                    ])
                    paraphrase2 = random.choice([
                        "You're doing great—keep practicing!",
                        "Practice makes perfect.",
                        "Keep trying, you're making progress.",
                        "You're on the right track.",
                        "Stay confident and keep practicing!"
                    ])

                    ai_response = f"{try_saying} {paraphrase1} {paraphrase2}"

                except Exception as e:
                    ai_response = f"Say: '{corrected_text}'. You're doing great!"

                self.show_bot_response_only(ai_response)
                self.save_current_user_chat()


            else:
                count = self.error_counts.get(corrected_text.lower().strip(), 1)
                ai_response = self.chat_app.quydoi(input_text, error_count=count)
                self.update_chat_display(input_text, ai_response)
        elif self.error_mode.get() == "grammar":
            ai_response = self.chat_app.quydoi(f"*{input_text.strip()}*")
            self.update_chat_display(input_text, ai_response)

        elif self.error_mode.get() == "articulation":
            try:
                result = detect_articulation_errors(input_text)
                if result:
                    ai_response = "❌ Articulation error detected. Let's practice again!"
                else:
                    ai_response = "✅ Good pronunciation! Keep it up!"
            except Exception as e:
                ai_response = f"❌ Error analyzing articulation: {e}"

            self.update_chat_display(input_text, ai_response)

    def speak_text_with_mouth(self):
        """Đọc đoạn văn nhập tay với khẩu hình tương ứng."""
        text = self.speak_entry.get().strip()
        if not text:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập nội dung.")
            return
        try:
            phonemes = self.text2mouth.convert(text)
            self.text2mouth.play_speech(text, phonemes, self.sync_mouth_state)
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể phát âm: {e}")

    def show_bot_response_only(self, ai_response):
        # 🤖 Bubble hệ thống
        self.create_chat_bubble(self.chat_inner_frame, ai_response, "#f0f0f0", "black", anchor="w")

        # Tự động cuộn
        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)

        # Đồng bộ khẩu hình
        converted_text = self.text2mouth.convert(ai_response)
        self.text2mouth.play_speech(ai_response, converted_text, self.sync_mouth_state)

        # Lưu & cập nhật
        self.save_current_user_chat()
        self.update_evaluation_listbox()

    def create_chat_bubble(self, parent, text, bg_color, fg_color, anchor):
        if text.startswith("🕒"):  # Mốc thời gian
            wrapper = tk.Frame(parent, bg="white")
            setattr(wrapper, "role", "time")

            label = tk.Label(wrapper, text=text.replace("🕒", "").strip(), font=("Arial", 9, "bold"),
                             fg="gray", bg="white", pady=5)
            label.pack(anchor="center")
            wrapper.pack(in_=parent, anchor="center")
            return

        wrapper = tk.Frame(parent, bg="white")
        setattr(wrapper, "role", "bot" if anchor == "w" else "user")
        if anchor == "w":
            # Khung chứa avatar + bubble
            row_frame = tk.Frame(wrapper, bg="white")

            # Load và bo tròn avatar
            raw_avatar = Image.open("assets_group/png/avatar_bot.png").resize((35, 35))
            mask = Image.new("L", (35, 35), 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, 35, 35), fill=255)
            rounded_avatar = ImageOps.fit(raw_avatar, (35, 35), centering=(0.5, 0.5))
            rounded_avatar.putalpha(mask)
            self.avatar_bot_photo = ImageTk.PhotoImage(rounded_avatar)

            # Hiển thị avatar + tên bot
            avatar_label = tk.Label(row_frame, image=self.avatar_bot_photo, bg="white")
            self.avatar_label = avatar_label
            avatar_label.pack(side="left", padx=(0, 5), anchor="n")

            message_frame = tk.Frame(row_frame, bg="white")

            name_label = tk.Label(message_frame, text="TalkiEVbot", font=("Arial", 9, "bold"),
                                  fg="gray", bg="white", anchor="w", justify="left")
            name_label.pack(anchor="w")

            bubble = ctk.CTkLabel(
                message_frame,
                text=text,
                fg_color=bg_color,
                text_color=fg_color,
                font=("Segoe UI", 16),
                corner_radius=25,
                justify="left",
                wraplength=300,
                padx=15,
                pady=10
            )
            bubble.pack(anchor="w")
            message_frame.pack(side="left", fill="both", expand=True)
            row_frame.pack(anchor="w", padx=10, pady=5)
            wrapper.pack(in_=parent, anchor="w", fill="x")
        else:
            row_frame = tk.Frame(wrapper, bg="white")

            # Load avatar user nếu có file ảnh tương ứng
            avatar_path = os.path.join("assets_group/png/avatars", f"{self.user_manager.current_user}.png")
            if os.path.exists(avatar_path):
                raw_avatar = Image.open(avatar_path).resize((35, 35))
                mask = Image.new("L", (35, 35), 0)
                draw = ImageDraw.Draw(mask)
                draw.ellipse((0, 0, 35, 35), fill=255)
                rounded_avatar = ImageOps.fit(raw_avatar, (35, 35), centering=(0.5, 0.5))
                rounded_avatar.putalpha(mask)
                self.avatar_user_photo = ImageTk.PhotoImage(rounded_avatar)

                avatar_label = tk.Label(row_frame, image=self.avatar_user_photo, bg="white")
                avatar_label.pack(side="right", padx=(5, 0), anchor="n")

            bubble = ctk.CTkLabel(
                row_frame,
                text=text,
                fg_color=bg_color,
                text_color=fg_color,
                font=("Segoe UI", 16),
                corner_radius=25,
                justify="left",
                wraplength=300,
                padx=15,
                pady=10
            )
            bubble.pack(side="right")

            row_frame.pack(anchor="e", padx=10, pady=5)
            wrapper.pack(in_=parent, anchor="e", fill="x")

    def back_to_home(self):
        """Quay về trang chủ."""
        self.running = False
        if self.cap.isOpened():
            self.cap.release()
        self.root.destroy()
        os.system(f'"{sys.executable}" "project_py/apps/homepage.py"')
        sys.exit(0)

    def open_study(self):
        self.study_app.root.deiconify()
        self.root.withdraw()  # Ẩn homepage

    def load_chat_history(self):
        username = self.user_manager.current_user
        try:
            with open(f"assets_group/txt/{username}.txt", "r", encoding="utf-8") as file:
                lines = file.readlines()

            self.render_chat_lines(lines)

        except FileNotFoundError:
            pass

    def add_bot_bubble(self, text):
        # Tạo bubble như bot thông thường
        wrapper = tk.Frame(self.chat_inner_frame, bg="white")
        setattr(wrapper, "role", "bot")  # ✅ GÁN ROLE ở đây

        # Khung chứa avatar + bubble
        row_frame = tk.Frame(wrapper, bg="white")

        # Load avatar bot và bo tròn
        raw_avatar = Image.open("assets_group/png/avatar_bot.png").resize((35, 35))
        mask = Image.new("L", (35, 35), 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, 35, 35), fill=255)
        rounded_avatar = ImageOps.fit(raw_avatar, (35, 35), centering=(0.5, 0.5))
        rounded_avatar.putalpha(mask)
        self.avatar_bot_photo = ImageTk.PhotoImage(rounded_avatar)

        avatar_label = tk.Label(row_frame, image=self.avatar_bot_photo, bg="white")
        avatar_label.pack(side="left", padx=(0, 5), anchor="n")

        message_frame = tk.Frame(row_frame, bg="white")
        name_label = tk.Label(message_frame, text="TalkiEVbot", font=("Arial", 9, "bold"),
                              fg="gray", bg="white", anchor="w", justify="left")
        name_label.pack(anchor="w")

        bubble = ctk.CTkLabel(
            message_frame,
            text=text,
            fg_color="#f0f0f0",
            text_color="black",
            font=("Segoe UI", 16),
            corner_radius=25,
            justify="left",
            wraplength=300,
            padx=15,
            pady=10
        )
        bubble.pack(anchor="w")
        message_frame.pack(side="left", fill="both", expand=True)
        row_frame.pack(anchor="w", padx=10, pady=5)
        wrapper.pack(in_=self.chat_inner_frame, anchor="w", fill="x")

        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)

    def render_chat_lines(self, lines):
        for widget in self.chat_inner_frame.winfo_children():
            widget.destroy()

        # ✅ Giới hạn hiển thị 30 dòng cuối
        last_30_lines = lines[-30:] if len(lines) > 30 else lines

        for line in last_30_lines:
            if line.startswith("User:"):
                text = line[5:].strip()
                self.create_chat_bubble(self.chat_inner_frame, text, "#C23545", "white", "e")
            elif line.startswith("Robot:"):
                text = line[6:].strip()
                self.create_chat_bubble(self.chat_inner_frame, text, "#F0F0F0", "black", "w")
            elif line.startswith("Time:"):
                text = "🕒 " + line[5:].strip()
                self.create_chat_bubble(self.chat_inner_frame, text, None, None, "center")
        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)

    def save_correction_log(self):
        if hasattr(self, "correction_log"):
            with open(f"data/logs/{self.user_manager.current_user}_correction_log.json", "w", encoding="utf-8") as f:
                json.dump(self.correction_log, f)
        if hasattr(self, "grammar_log"):
            with open(f"data/logs/{self.user_manager.current_user}_grammar_log.json", "w", encoding="utf-8") as f:
                json.dump(self.grammar_log, f)

    def load_correction_log(self):
        try:
            with open(f"data/logs/{self.user_manager.current_user}_correction_log.json", "r", encoding="utf-8") as f:
                self.correction_log = json.load(f)
        except FileNotFoundError:
            self.correction_log = {}
        try:
            with open(f"data/logs/{self.user_manager.current_user}_grammar_log.json", "r", encoding="utf-8") as f:
                self.grammar_log = json.load(f)
        except FileNotFoundError:
            self.grammar_log = {}

    def save_suggestions_to_file(self):
        """Tự động lưu suggestions vào file JSON khi có thay đổi."""
        try:
            with open(f"suggestions/{self.user_manager.current_user}_suggestions.json", "w", encoding="utf-8") as f:
                json.dump(self.evaluator.suggestions, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Lỗi] Không thể lưu suggestions: {e}")

    def update_avatar(self, mood="neutral"):
        avatar_map = {
            "happy": "assets_group/png/avatar_happy.png",
            "sad": "assets_group/png/avatar_sad.png",
            "neutral": "assets_group/png/avatar_bot.png"
        }
        path = avatar_map.get(mood, "assets_group/png/avatar_bot.png")
        if os.path.exists(path):
            raw_avatar = Image.open(path).resize((35, 35))
            mask = Image.new("L", (35, 35), 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, 35, 35), fill=255)
            rounded_avatar = ImageOps.fit(raw_avatar, (35, 35), centering=(0.5, 0.5))
            rounded_avatar.putalpha(mask)
            self.avatar_bot_photo = ImageTk.PhotoImage(rounded_avatar)
            if hasattr(self, "avatar_label"):
                self.avatar_label.config(image=self.avatar_bot_photo)
                self.avatar_label.image = self.avatar_bot_photo


if __name__ == "__main__":
    root = tk.Tk()
    app = GiaotiepApp(root)
    root.mainloop()

