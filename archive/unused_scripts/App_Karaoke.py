import tkinter as tk
from tkinter import messagebox
from Face_draw import FaceDrawer
from SNL import SNLCalculator
from StateManager import StateManager
from Ard_con import ArduinoConnection
import json
import threading
import time
import random
import pygame
from pygame import mixer

class Text2Mouth:
    def __init__(self):
        self.replacements = {
            'à': 'a', 'á': 'a', 'ả': 'a', 'ã': 'a', 'ạ': 'a', 'ă': 'ă', 'ằ': 'ă', 'ắ': 'ă', 'ẳ': 'ă', 'ẵ': 'ă',
            'ặ': 'ă', 'â': 'â', 'ầ': 'â', 'ấ': 'â', 'ẩ': 'â', 'ẫ': 'â', 'ậ': 'â', 'è': 'e', 'é': 'e', 'ẻ': 'e',
            'ẽ': 'e', 'ẹ': 'e', 'ê': 'ê', 'ề': 'ê', 'ế': 'ê', 'ể': 'ê', 'ễ': 'ê', 'ệ': 'ê', 'ì': 'i', 'í': 'i',
            'ỉ': 'i', 'ĩ': 'i', 'ị': 'i', 'ò': 'o', 'ó': 'o', 'ỏ': 'o', 'õ': 'o', 'ọ': 'o', 'ô': 'ô', 'ồ': 'ô',
            'ố': 'ô', 'ổ': 'ô', 'ỗ': 'ô', 'ộ': 'ô', 'ơ': 'ơ', 'ờ': 'ơ', 'ớ': 'ơ', 'ở': 'ơ', 'ỡ': 'ơ', 'ợ': 'ơ',
            'ù': 'u', 'ú': 'u', 'ủ': 'u', 'ũ': 'u', 'ụ': 'u', 'ư': 'ư', 'ừ': 'ư', 'ứ': 'ư', 'ử': 'ư', 'ữ': 'ư',
            'ự': 'ư', 'ỳ': 'y', 'ý': 'y', 'ỷ': 'y', 'ỹ': 'y', 'ỵ': 'y', 'đ': 'd'
        }
        self.vowel_to_image = {
            "a": "A0", "ă": "AW", "â": "AA", "e": "E0", "ê": "EE", "i": "IY", "y": "IY", "o": "O0",
            "ô": "OO", "ơ": "OW", "u": "U0", "ư": "UW"
        }

    def convert(self, text):
        """Chuyển đổi nội dung thành trạng thái khẩu hình, giữ lại từ gốc."""
        text_without_diacritics = ''.join(
            self.replacements.get(c, c) for c in text.lower()
        )

        words = text.split()  # Chia thành từ gốc để hiển thị
        state_mapping = []  # Lưu trạng thái khẩu hình và từ gốc
        previous_states = ["DF"]  # Trạng thái mặc định ban đầu

        for word, original_word in zip(text_without_diacritics.split(), words):
            if word == "~":
                state_mapping.append((original_word, previous_states))  # Lưu từ gốc và trạng thái trước đó
            elif word == "@":
                state_mapping.append((original_word, ["DF"]))  # Gán trạng thái DF cho từ gốc
                previous_states = ["DF"]
            else:
                word_states = []
                for c in word:
                    if c in self.vowel_to_image:
                        word_states.append(self.vowel_to_image[c])  # Ánh xạ nguyên âm
                    else:
                        word_states.append("DF")  # Ký tự không xác định

                # Loại bỏ DF dư thừa nếu có nguyên âm hợp lệ
                if "DF" in word_states and len(word_states) > 1:
                    word_states = [state for state in word_states if state != "DF"]

                # Nếu không có nguyên âm hợp lệ, thêm DF
                if not word_states:
                    word_states.append("DF")

                state_mapping.append((original_word, word_states))
                previous_states = word_states

        return state_mapping


class AppKaraoke:
    def __init__(self, root):
        self.root = root
        self.root.title("Karaoke Application")
        root.geometry("665x530")

        # Menu setup
        menu_bar = tk.Menu(root)
        karaoke_menu = tk.Menu(menu_bar, tearoff=0)
        karaoke_menu.add_command(label="Back to Home", command=self.back_to_home)
        karaoke_menu.add_command(label="Thoát", command=self.close_app)
        menu_bar.add_cascade(label="Karaoke", menu=karaoke_menu)
        self.root.config(menu=menu_bar)

        # Load face control points
        with open("data/config/HEAD.json", "r") as file:
            self.control_points = json.load(file)
            self.original_points = {key: value[:] for key, value in self.control_points.items()}

        # Initialize components
        self.create_main_layout()
        self.text2mouth = Text2Mouth()
        self.arduino_connection = ArduinoConnection()
        self.face_drawer = FaceDrawer(self.canvas, self.control_points)
        self.face_drawer.draw_face()

        self.snl_calculator = SNLCalculator(self.control_points, self.original_points)
        self.state_manager = StateManager(
            self.snl_calculator,
            self.face_drawer,
            self.original_points,
            None, None, None, None,
            self.send_arduino_data
        )
        self.mouth_states = self.state_manager.read_mouth_file()

        # Load default karaoke file
        self.load_default_karaoke()
        mixer.init()
        self.is_playing = False
        self.current_position = 0
        self.sync_current_state()

    def toggle_eye(self):
        """Bật hoặc tắt chế độ điều khiển mắt và lông mày."""
        if self.eye_var.get():  # Nếu checkbox Eye được chọn
            try:
                # Đọc trạng thái DF từ file setup_eye.h
                with open("setup_eye.h", "r") as file:
                    lines = file.readlines()
                    df_line = lines[0].strip()  # Lấy dòng đầu tiên (DF)

                # Hiển thị trạng thái DF và gửi đến Arduino
                self.sync_eye_state(df_line)

                # Khởi động luồng thay đổi trạng thái mắt ngẫu nhiên
                self.eye_thread = threading.Thread(target=self.random_eye_states, daemon=True)
                self.eye_thread.start()

            except Exception as e:
                print(f"Error in toggle_eye: {e}")  # Debug lỗi
        else:
            # Dừng luồng thay đổi trạng thái nếu checkbox bị bỏ chọn
            self.eye_thread = None

    def random_eye_states(self):
        """Thay đổi trạng thái mắt và lông mày ngẫu nhiên mỗi vài giây."""
        try:
            while self.eye_var.get():  # Chỉ chạy khi checkbox Eye được chọn
                with open("setup_eye.h", "r") as file:
                    lines = file.readlines()[1:]  # Bỏ qua dòng đầu tiên (DF)
                    if not lines:
                        print("No random states available in setup_eye.h")
                        break
                    random_state = random.choice(lines).strip()  # Chọn trạng thái ngẫu nhiên
                    self.sync_eye_state(random_state)  # Hiển thị trạng thái ngẫu nhiên
                    time.sleep(0.5)  # Giữ trạng thái trong 0.5 giây
                    self.sync_eye_state("DF 0,0,-3,-3,3,3,0,0,0,0")  # Quay về trạng thái DF
                time.sleep(5)  # Chờ 5 giây trước khi chọn trạng thái tiếp theo
        except Exception as e:
            print(f"Error in random_eye_states: {e}")  # Debug lỗi

    def sync_eye_state(self, state_line):
        """Đồng bộ trạng thái mắt và gửi dữ liệu qua Arduino."""
        try:
            # Phân tích dòng trạng thái
            state_name, raw_values = state_line.split(maxsplit=1)
            values = list(map(int, raw_values.split(',')))

            # Cập nhật các điểm điều khiển của mắt
            self.state_manager.snl_calculator.apply_snl_to_points(
                values, self.control_points, self.original_points
            )

            # Vẽ lại mắt và lông mày trên canvas
            self.face_drawer.draw_eyes()
            self.face_drawer.draw_eyebrows()

            # Gửi dữ liệu đến Arduino
            data_to_send = f"E_{','.join(map(str, values))}"
            self.send_arduino_data(data_to_send)

        except Exception as e:
            print(f"Error in sync_eye_state: {e}")

    def sync_current_state(self):
        """Đồng bộ khẩu hình và từ hiện hành với thời gian."""
        time_in_seconds = self.current_position + mixer.music.get_pos() / 1000  # Thời gian hiện hành
        current_state, current_word, context = self.calculate_current_state(time_in_seconds)

        # Hiển thị đoạn chữ karaoke
        self.karaoke_label.config(
            text=context
        )
        self.sync_mouth_state(current_state)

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
        self.eye_var = tk.BooleanVar(value=False)  # Biến kiểm soát checkbox Eye
        tk.Checkbutton(arduino_control_frame, text="Eye", variable=self.eye_var,
                       command=self.toggle_eye, font=("Arial", 10), bg="lightgrey").pack(side="left", padx=5)

        # Khung điều khiển phát nhạc và slider
        # Tạo Frame chính để chứa tất cả các thành phần
        main_frame = tk.Frame(self.root, bg="lightgrey")
        main_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Thêm Label hiển thị đoạn chữ karaoke trên cùng
        self.karaoke_label = tk.Label(main_frame, text="", font=("Arial", 24, "bold"), bg="blue", fg="blue",
                                      wraplength=500)
        self.karaoke_label.pack(fill="x", pady=10)

        # Thêm Thanh trượt (Slider) bên dưới karaoke_label
        self.slider = tk.Scale(
            main_frame, from_=0, to=100, orient="horizontal", length=500,
            label="Đường tới ngày vinh quang",  font=("Arial", 16, "bold"), sliderlength=15
        )
        self.slider.pack(fill="x", pady=10)
        self.slider.bind("<ButtonRelease-1>", self.on_slider_change)

        # Tạo Frame để chứa nút Play và Save
        button_frame = tk.Frame(main_frame, bg="lightgrey")
        button_frame.pack(fill="x", pady=10)

        # Nút Play/Pause
        self.play_button = tk.Button(button_frame, text="Play", command=self.toggle_play_pause)
        self.play_button.pack(side="left", padx=10)

        # Nút Save
        self.save_button = tk.Button(button_frame, text="Save", command=self.save_and_reset)
        self.save_button.pack(side="left", padx=10)

        # Thêm Textbox bên dưới các nút
        self.textbox = tk.Text(main_frame, height=25, wrap="word", font=("Arial", 12))
        self.textbox.pack(fill="both", padx=10, pady=10)

    def save_and_reset(self):
        """Lưu nội dung chỉnh sửa vào file Default.kar và reset ứng dụng."""
        try:
            content = self.textbox.get("1.0", tk.END).strip()
            if not content:
                messagebox.showwarning("Warning", "Textbox is empty! Cannot save.")
                return

            # Ghi nội dung vào file Default.kar
            with open("Default.kar", "w") as file:
                file.write(content)

            # Hiển thị thông báo thành công
            messagebox.showinfo("Success", "File saved successfully!")

            # Gọi reset_karaoke
            self.reset_karaoke()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save file: {e}")

    def reset_karaoke(self):
        """Reset ứng dụng để bắt đầu lại từ đầu."""
        try:
            # Dừng nhạc nếu đang phát
            self.is_playing = False
            mixer.music.stop()
            self.play_button.config(text="Play")

            # Xóa nội dung textbox
            self.textbox.delete("1.0", tk.END)

            # Reset slider và trạng thái
            self.current_position = 0
            self.slider.set(0)

            # Load lại file Default.kar
            self.load_default_karaoke()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to reset application: {e}")

    def calculate_current_state(self, time_in_seconds):
        """Tính trạng thái miệng và từ hiện hành dựa trên thời gian."""
        content = self.textbox.get("1.0", tk.END).strip()
        if not content:
            return "DF", "", ""

        state_mapping = self.text2mouth.convert(content)
        total_states = sum(len(states) for _, states in state_mapping)
        state_index = int(time_in_seconds / 0.1)

        if state_index >= total_states:
            return "DF", "", ""

        cumulative_states = 0
        for i, (word, states) in enumerate(state_mapping):
            if cumulative_states <= state_index < cumulative_states + len(states):
                current_word = word
                current_state = states[state_index - cumulative_states]

                # Lấy ngữ cảnh 2 từ trước và 3 từ sau
                context = []
                for j in range(max(0, i - 2), min(len(state_mapping), i + 4)):
                    if state_mapping[j][0] == "~":
                        context.append(" ")
                    else:
                        context.append(state_mapping[j][0])
                context_str = " ".join(context)

                return current_state, current_word, context_str

            cumulative_states += len(states)

        return "DF", "", ""

    def calculate_total_duration(self, text):
        """Tính tổng thời gian của lời bài hát."""
        converted_text = self.text2mouth.convert(text)
        states = converted_text.split(",")  # Tách thành các trạng thái miệng
        return len(states) * 0.5  # Mỗi trạng thái kéo dài 0.1 giây

    def load_default_karaoke(self):
        """Tải lời bài hát mặc định và thiết lập giá trị Max slider value."""
        try:
            with open("Default.kar", "r") as file:
                content = file.read().strip()
                self.textbox.insert("1.0", content)

            # Chuyển đổi nội dung thành trạng thái khẩu hình
            state_mapping = self.text2mouth.convert(content)

            # Tính tổng số trạng thái khẩu hình từ state_mapping
            num_states = sum(len(states) for _, states in state_mapping)

            # Cập nhật slider với giá trị max
            self.slider.config(from_=0, to=num_states)
            self.max_audio_duration = num_states * 0.1  # Tính tổng thời gian phát nhạc

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load default karaoke file: {e}")

    def toggle_play_pause(self):
        """Chuyển đổi giữa trạng thái Play và Pause."""
        if not self.is_playing:
            slider_value = self.slider.get()
            max_value = int(self.slider['to'])  # Lấy Max slider value

            # Nếu slider đạt giá trị tối đa, không cho phép phát nhạc
            if slider_value >= max_value:
                messagebox.showinfo("Thông báo", "Đã hết nội dung để phát!")
                return

            self.is_playing = True
            self.play_button.config(text="Pause")

            # Phát nhạc từ vị trí hiện hành
            if self.current_position < self.max_audio_duration:
                self.play_audio("Default.mp3", start_position=self.current_position)
                self.update_slider()
                self.sync_karaoke_label()  # Gọi hàm hiển thị karaoke
            else:
                self.is_playing = False
                self.play_button.config(text="Play")
                messagebox.showinfo("Thông báo", "Đã hết nội dung để phát!")
        else:
            self.is_playing = False
            self.play_button.config(text="Play")
            mixer.music.pause()
            self.current_position = self.slider.get() * 0.10  # Lưu vị trí hiện hành

    def play_audio(self, audio_file, start_position=0):
        """Phát tệp âm thanh từ vị trí cụ thể."""
        try:
            mixer.music.load(audio_file)
            mixer.music.play(start=start_position)
            # Đảm bảo không thay đổi slider khi phát nhạc
        except Exception as e:
            messagebox.showerror("Error", f"Failed to play audio: {e}")

    def play_karaoke_text(self, start_time=0):
        """Phát lời karaoke từ vị trí hiện hành."""
        content = self.textbox.get("1.0", tk.END).strip()
        if not content:
            messagebox.showwarning("Warning", "Textbox is empty!")
            return

        try:
            converted_text = self.text2mouth.convert(content)
            state_sequence = converted_text.split(",")
            words = content.split()

            # Tính toán từ bắt đầu dựa trên thời gian
            start_index = int(start_time / 0.1)

            def display_mouth_states():
                for idx, part in enumerate(state_sequence[start_index:], start=start_index):
                    if not self.is_playing:  # Dừng khi không phát
                        break
                    self.sync_mouth_state(part)
                    time.sleep(0.1)
                self.sync_mouth_state("DF")
                self.current_word_label.config(text="Từ hiện hành: ")  # Xóa từ sau khi hoàn tất

            threading.Thread(target=display_mouth_states, daemon=True).start()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to process text: {e}")

    def update_state_display(self, time_in_seconds):
        """Cập nhật giao diện hiển thị trạng thái miệng và chữ hiện hành."""
        current_state, current_word = self.calculate_current_state(time_in_seconds)
        self.current_word_label.config(
            text=f"Trạng thái: {current_state}, Chữ: \"{current_word}\""
        )
        self.sync_mouth_state(current_state)

    def sync_mouth_state(self, state):
        """Đồng bộ trạng thái miệng trên giao diện."""
        if state in self.mouth_states:
            snl = self.mouth_states[state]
            self.state_manager.snl_calculator.apply_snl_to_points(snl, self.control_points, self.original_points)

            # Cập nhật hiển thị khuôn mặt
            self.root.after(0, self.face_drawer.draw_face)

            # Gửi dữ liệu tới Arduino (nếu cần)
            self.send_arduino_data(f"M_{','.join(map(str, snl))}")

    def send_arduino_data(self, data=None):
        if self.arduino_label.winfo_exists():
            self.arduino_label.config(text=data)
        if self.arduino_connection.is_connected:
            self.arduino_connection.send_data(data)

    def on_slider_change(self, event):
        """Cập nhật trạng thái nhạc và khẩu hình khi slider thay đổi."""
        slider_value = self.slider.get()  # Lấy giá trị slider
        self.current_position = slider_value * 0.1  # Chuyển đổi từ bước slider sang giây

        # Nếu slider đạt giá trị tối đa, đặt trạng thái cuối
        if slider_value >= int(self.slider['to']):
            self.sync_mouth_state("DF")  # Trạng thái mặc định
            self.current_word_label.config(text="Đã hết nội dung.")
            return

        # Đồng bộ khẩu hình và từ hiện hành
        self.sync_current_state()

        # Nếu đang phát nhạc, phát từ vị trí hiện hành
        if self.is_playing:
            self.play_audio("Default.mp3", start_position=self.current_position)

    def update_slider(self):
        """Cập nhật slider, khẩu hình và giao diện theo tiến trình nhạc."""
        if self.is_playing:
            current_playing_position = mixer.music.get_pos() / 1000  # Thời gian nhạc đã phát (giây)
            total_time = self.current_position + current_playing_position

            # Nếu thời gian vượt quá giới hạn, dừng nhạc và đặt slider về 1
            if total_time >= self.max_audio_duration:
                self.is_playing = False
                mixer.music.stop()
                self.play_button.config(text="Play")
                self.sync_mouth_state("DF")  # Đặt khẩu hình về trạng thái mặc định
                self.slider.set(1)  # Đặt slider về 1
                self.current_position = 0  # Đặt lại vị trí hiện hành
                return

            # Cập nhật giá trị slider
            slider_value = total_time / 0.1  # 0.1 giây mỗi bước
            if slider_value > int(self.slider['to']):  # Đảm bảo không vượt Max slider value
                slider_value = int(self.slider['to'])
            self.slider.set(int(slider_value))  # Cập nhật giá trị hiện tại

            # Cập nhật khẩu hình và từ hiện hành
            self.sync_current_state()

            # Tiếp tục cập nhật mỗi 100ms
            self.root.after(100, self.update_slider)

    def sync_karaoke_label(self):
        """Cập nhật hiển thị Label karaoke theo thời gian phát nhạc."""
        time_in_seconds = self.current_position + mixer.music.get_pos() / 1000  # Thời gian hiện tại
        content = self.textbox.get("1.0", tk.END).strip()

        if not content:
            self.karaoke_label.config(text="")  # Nếu không có nội dung, xóa Label
            return

        # Lấy danh sách trạng thái khẩu hình
        state_mapping = self.text2mouth.convert(content)

        # Tính tổng thời gian của từng đoạn
        cumulative_states = 0
        current_index = -1  # Chỉ số của từ hiện tại
        for idx, (original_word, states) in enumerate(state_mapping):
            duration = len(states) * 0.10  # Mỗi trạng thái kéo dài 0.10 giây
            if cumulative_states <= time_in_seconds < cumulative_states + duration:
                current_index = idx  # Lưu chỉ số từ hiện tại
                break
            cumulative_states += duration

        if current_index == -1:
            # Nếu không tìm thấy từ hiện tại, xóa Label
            self.karaoke_label.config(text="")
            return

        # Tạo danh sách hiển thị
        display_words = []
        for i in range(current_index - 2, current_index + 4):  # 2 trước, hiện tại, và 3 sau
            if i < 0 or i >= len(state_mapping):  # Nếu vượt giới hạn, bỏ qua
                continue
            word, _ = state_mapping[i]
            display_words.append(word if word != "~" else ' ')  # Thay ~ bằng ""

        # Ghép danh sách thành chuỗi
        display_text = " ".join(display_words)

        # Hiển thị trên Label
        self.karaoke_label.config(text=display_text, fg="white")

        # Tiếp tục cập nhật sau mỗi 100ms
        if self.is_playing:
            self.root.after(100, self.sync_karaoke_label)

    def close_app(self):
        """Đóng ứng dụng và dừng các luồng."""
        self.is_playing = False
        if hasattr(self, 'pause_event'):  # Dừng bất kỳ sự kiện hoặc luồng nào
            self.pause_event.set()
        self.root.destroy()

    def back_to_home(self):
        """Quay về trang chủ."""
        self.root.destroy()
        os.system(f'"{sys.executable}" homepage.py')
        sys.exit(0)

if __name__ == "__main__":
    root = tk.Tk()
    app = AppKaraoke(root)
    root.mainloop()

