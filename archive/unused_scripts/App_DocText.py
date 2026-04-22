import tkinter as tk
from tkinter import messagebox
from Face_draw import FaceDrawer
from SNL import SNLCalculator
from StateManager import StateManager
from Ard_con import ArduinoConnection
import json
from Text2Mouth import Text2Mouth
import threading
from PIL import Image
import time

import random



class AppKaraoke:
    def __init__(self, root):
        self.root = root
        self.root.title("Karaoke Application")
        root.geometry("665x530")

        # Menu setup
        menu_bar = tk.Menu(root)
        karaoke_menu = tk.Menu(menu_bar, tearoff=0)
        karaoke_menu.add_command(label="Thoát", command=self.close_app)
        menu_bar.add_cascade(label="Karaoke", menu=karaoke_menu)
        self.root.config(menu=menu_bar)

        # Load face control points
        with open("data/config/HEAD.json", "r") as file:
            self.control_points = json.load(file)
            self.original_points = {key: value[:] for key, value in self.control_points.items()}

        # Create the main layout
        self.create_main_layout()

        # Initialize required objects
        self.text2mouth = Text2Mouth()
        self.arduino_connection = ArduinoConnection()
        self.face_drawer = FaceDrawer(self.canvas, self.control_points)
        self.face_drawer.draw_face()

        # StateManager for syncing eye and mouth states
        self.snl_calculator = SNLCalculator(self.control_points, self.original_points)
        self.state_manager = StateManager(
            self.snl_calculator,
            self.face_drawer,
            self.original_points,
            None, None, None, None,
            self.send_arduino_data
        )

        # Load mouth states
        self.mouth_states = self.state_manager.read_mouth_file()

    def create_main_layout(self):
        """Create the main layout for the application."""
        # Left frame
        left_frame = tk.Frame(self.root, bg="white", width=400)
        left_frame.pack(side="left", fill="y", padx=5, pady=5)

        # Canvas to display the face
        self.canvas = tk.Canvas(left_frame, width=400, height=430, bg="peachpuff",
                                highlightbackground="black", highlightthickness=1, bd=2)
        self.canvas.pack(fill="both", padx=5, pady=5)

        # Arduino controls
        arduino_frame = tk.Frame(left_frame, bg="lightgrey", highlightbackground="black", highlightthickness=1)
        arduino_frame.pack(fill="x", padx=5, pady=5)

        tk.Label(arduino_frame, text="Kết nối Arduino", font=("Arial", 14), bg="lightgrey").pack(anchor="w")

        arduino_control_frame = tk.Frame(arduino_frame, bg="lightgrey")
        arduino_control_frame.pack(fill="x", pady=5)

        self.connect_button = tk.Button(arduino_control_frame, text="Kết nối",
                                        command=lambda: self.arduino_connection.toggle_connection(
                                            self.connect_button, self.root))
        self.connect_button.pack(side="left", padx=5)

        self.arduino_label = tk.Label(arduino_control_frame,
                                      text="Arduino : chưa kết nối",
                                      font=("Arial", 10), bg="lightgrey")
        self.arduino_label.pack(side="left", padx=5)
        # Checkbox Eye
        self.eye_var = tk.BooleanVar(value=False)  # Biến kiểm soát checkbox Eye
        tk.Checkbutton(arduino_control_frame, text="Mắt", variable=self.eye_var,
                       command=self.toggle_eye, font=("Arial", 10), bg="lightgrey").pack(side="left", padx=5)

        # Right frame
        right_frame = tk.Frame(self.root, bg="lightblue", width=250)
        right_frame.pack(side="right", fill="y", padx=5, pady=5)

        # Textbox and play button
        textbox_frame = tk.Frame(right_frame, bg="lightgrey", highlightbackground="black", highlightthickness=1)
        textbox_frame.pack(fill="x", padx=5, pady=5)

        tk.Label(textbox_frame, text="Nhập text", font=("Arial", 12), bg="lightgrey").pack(anchor="w", padx=5)

        self.textbox = tk.Text(textbox_frame, height=32, wrap="word", font=("Arial", 12))
        self.textbox.pack(fill="x", padx=5, pady=5)

        self.play_button = tk.Button(textbox_frame, text="Đọc", command=self.play_karaoke_text)
        self.play_button.pack(side="left", padx=5)
        self.play_button = tk.Button(textbox_frame, text="Mở")
        self.play_button.pack(side="left", padx=5)
        self.play_button = tk.Button(textbox_frame, text="Tùy chọn")
        self.play_button.pack(side="left", padx=5)

    def play_karaoke_text(self):
        """Play the text in the textbox by converting it to mouth movements."""
        content = self.textbox.get("1.0", tk.END).strip()
        if not content:
            messagebox.showwarning("Warning", "Textbox is empty!")
            return

        try:
            converted_text = self.text2mouth.convert(content)
            self.text2mouth.play_speech(content, converted_text, self.sync_mouth_state)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to play text: {e}")

    def sync_mouth_state(self, part):
        """Synchronize mouth state and send data to Arduino."""
        if part in self.mouth_states:
            snl = self.mouth_states[part]
            self.state_manager.snl_calculator.apply_snl_to_points(
                snl, self.control_points, self.original_points
            )
            self.face_drawer.draw_face()
            mouth_data = f"M_{','.join(map(str, snl))}"
            self.send_arduino_data(mouth_data)

    def send_arduino_data(self, data=None):
        """Send data to Arduino."""
        if hasattr(self, 'arduino_label') and self.arduino_label.winfo_exists():
            self.arduino_label.config(text=data)
        if self.arduino_connection.is_connected:
            self.arduino_connection.send_data(data)

    def toggle_eye(self):
        """Bật hoặc tắt chế độ điều khiển mắt."""
        if self.eye_var.get():  # Nếu checkbox được chọn
            try:
                # Đọc trạng thái DF từ file setup_eye.h
                with open("setup_eye.h", "r") as file:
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
        """Thay đổi trạng thái mắt ngẫu nhiên mỗi 5 giây."""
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

            # Áp dụng trạng thái lên các điểm điều khiển
            self.state_manager.snl_calculator.apply_snl_to_points(
                values, self.control_points, self.original_points
            )

            # Vẽ lại trạng thái mắt trên canvas
            self.face_drawer.draw_eyes()
            self.face_drawer.draw_eyebrows()

            # Gửi dữ liệu qua Arduino
            data_to_send = f"E_{','.join(map(str, values))}"
            self.send_arduino_data(data_to_send)

        except Exception as e:
            print(f"Error in sync_eye_state: {e}")

    def close_app(self):
        """Close the application."""
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = AppKaraoke(root)
    root.mainloop()
