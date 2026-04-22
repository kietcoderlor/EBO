import os
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog
import json
from tkinter import filedialog
from PIL import Image, ImageTk
import pygame
import time
import threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
for rel in ("project_py/core", "project_py/analysis", "project_py/voice", "project_py/ai", "project_py/apps"):
    path = os.path.join(PROJECT_ROOT, rel)
    if path not in sys.path:
        sys.path.insert(0, path)
os.chdir(PROJECT_ROOT)

from Face_draw import FaceDrawer
from Face_move import FaceMover
from SNL import SNLCalculator
from StateManager import StateManager
from Ard_con import ArduinoConnection

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

class SingApp:
    def __init__(self, root):
        if not hasattr(self, 'real_image_canvas'):
            self.real_image_canvas = None
        self.root = root
        pygame.mixer.init()
        self.root.title("Singing Application")
        root.geometry("1100x800")  # Thiết lập kích thước cố định
        root.resizable(True, True)  # Ngăn thay đổi kích thước
        # Load ảnh nền
        self.background_img = Image.open("assets_group/png/Set up 2.png")  # hoặc ảnh bạn muốn
        self.background_img = self.background_img.resize((1200, 900), Image.LANCZOS)
        self.background_photo = ImageTk.PhotoImage(self.background_img)
        # Gán ảnh nền lên Label
        self.background_label = tk.Label(self.root, image=self.background_photo)
        self.background_label.place(x=0, y=0, relwidth=1, relheight=1)
        # Menu Robot
        menu_bar = tk.Menu(root)
        robot_menu = tk.Menu(menu_bar, tearoff=0)
        robot_menu.add_command(label="Back to Home", command=self.back_to_home)
        robot_menu.add_command(label="Setup", command=None)
        robot_menu.add_command(label="Giao tiếp", command=self.open_giaotiep_app)
        robot_menu.add_separator()
        robot_menu.add_command(label="Thoát", command=self.close_app)
        menu_bar.add_cascade(label="Robot", menu=robot_menu)
        self.root.config(menu=menu_bar)

        # Load control points
        with open("data/config/HEAD.json", "r") as file:
            control_points = json.load(file)

        # Dịch control points ngay từ đầu
        for name in control_points:
            control_points[name][0] += 50
            control_points[name][1] += 20

        self.is_paused = False
        self.pause_time = 0.0
        self.is_playing = False
        self.frame_thread = None
        self.audio_duration = 0

        # Create Arduino connection
        self.arduino_connection = ArduinoConnection()

        # Save original points for calculations
        self.original_points = {key: value[:] for key, value in control_points.items()}

        # Create SNL Calculator
        self.snl_calculator = SNLCalculator(control_points, self.original_points)

        # Create main layout (all widgets and listboxes)
        self.create_main_layout(control_points)

        self.state_manager = StateManager(
            self,
            self.snl_calculator,
            self.face_drawer,
            self.original_points,
            None,  # eye_state_listbox
            None,  # mouth_state_listbox
            self.eye_label,
            self.mouth_label,
            self.send_arduino_data
        )

        # Bind keyboard events for moving points
        self.root.bind("<Up>", lambda event: self.move_and_update(0, -1))
        self.root.bind("<Down>", lambda event: self.move_and_update(0, 1))
        self.root.bind("<Left>", lambda event: self.move_and_update(-1, 0))
        self.root.bind("<Right>", lambda event: self.move_and_update(1, 0))

        self.neck_selected = False
        self.eye_images = {}
        self.mouth_images = {}

        self.frames = []  # Danh sách các frame: [{name, eye_state, mouth_state}]
        default_path = "data/frames/frames.json"
        if os.path.exists(default_path):
            try:
                with open(default_path, "r") as f:
                    self.frames = json.load(f)
                self.update_singing_frame_listbox()
                print(f"Đã tự động load {len(self.frames)} frame từ frames.json")
            except Exception as e:
                print(f"[Lỗi] Không thể load frames.json: {e}")

        self.copied_frame = None
        self.singing_frame_listbox.bind("<<ListboxSelect>>", self.load_selected_frame)
        self.keyboard_mode = "point"  # "point" | "neck" | "listbox"
        self.real_image_canvas = None
        self.last_eye_name = None
        self.last_mouth_name = None
        self.frame_interval = 1/3

    def create_main_layout(self, control_points):
        """Create the main layout of the application."""
        # Khung trái và phải
        left_frame = tk.Frame(self.root)
        left_frame.pack(side="left", fill="both", expand=True, padx=10, pady=(20, 20))

        right_frame = tk.Frame(self.root, height=660)  # đúng chiều cao mặt + upload
        right_frame.pack(side="right", fill="y", padx=(0,5), pady=(20, 20))  # anchor top

        right_frame.rowconfigure(0, weight=2)  # Eye States chiếm 2 phần
        right_frame.rowconfigure(1, weight=3)  # Mouth States chiếm 3 phần
        right_frame.columnconfigure(0, weight=1)  # Cho phép Eye và Mouth kéo đều ngang

        # --- Khu vực bên trái: Vẽ mặt + Ảnh robot thực tế ---
        # canvas_area = tk.Frame(top_left_frame) ❌ lỗi vì không có biến này
        # Sửa lại thành:
        canvas_area = tk.Frame(left_frame)
        canvas_area.pack(fill="x", expand=True, padx=(5, 0), pady=5)

        # Canvas vẽ mặt robot
        self.canvas = tk.Canvas(canvas_area, width=500, height=500, bg="peachpuff", highlightbackground="black",
                                highlightthickness=1, bd=2)
        self.canvas.pack(side="left", expand=True, padx=5, pady=5)
        # ✅ Gán giả để tránh lỗi khi StateManager gọi
        self.real_image_canvas = self.canvas
        self.robot_real_photo = None

        # Khung chứa Singing Frames
        self.frame_panel = tk.Frame(canvas_area, width=300, height=500, bg="lavender", highlightbackground="black",
                                    highlightthickness=1)
        self.frame_panel.pack(side="left", padx=10, pady=5, fill="y")


        tk.Label(self.frame_panel, text="Singing Frames", font=("Arial", 14), bg="lavender").pack(anchor="w", padx=5,
                                                                                                  pady=(5, 0))

        listbox_frame = tk.Frame(self.frame_panel, bg="lavender")
        listbox_frame.pack(fill="both", expand=True, padx=5, pady=5)

        scrollbar = tk.Scrollbar(listbox_frame, orient="vertical")
        self.singing_frame_listbox = tk.Listbox(
            listbox_frame, selectmode=tk.EXTENDED, yscrollcommand=scrollbar.set
        )
        scrollbar.config(command=self.singing_frame_listbox.yview)

        self.singing_frame_listbox.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Thanh kéo thời gian (Slider)
        self.audio_slider = tk.Scale(
            self.frame_panel,
            from_=0,
            to=100,
            orient=tk.HORIZONTAL,
            length=250,
            showvalue=False,
            command=self.on_slider_change,
            highlightthickness=0,
            sliderlength=10,
            resolution=0.01,
            troughcolor="#dddddd",
            fg="#000000",
            bg="lavender"
        )
        self.audio_slider.pack(fill="x", padx=5, pady=(0, 0))


        # Khung chứa thời gian hiện tại và tổng thời gian
        time_frame = tk.Frame(self.frame_panel, bg="lavender")
        time_frame.pack(fill="x", padx=5, pady=(0, 5))

        self.current_time_label = tk.Label(time_frame, text="00:00", bg="lavender", font=("Arial", 10))
        self.current_time_label.pack(side="left")

        self.total_time_label = tk.Label(time_frame, text="00:00", bg="lavender", font=("Arial", 10))
        self.total_time_label.pack(side="right")

        # Nút chức năng
        frame_button_panel = tk.Frame(self.frame_panel, bg="lavender")
        frame_button_panel.pack(fill="x", pady=5)

        tk.Button(frame_button_panel, text="New", command=self.new_frame).pack(side="left", padx=3)
        tk.Button(frame_button_panel, text="Save", command=self.save_frame).pack(side="left", padx=3)
        tk.Button(frame_button_panel, text="Del", command=self.delete_frame).pack(side="left", padx=3)
        tk.Button(frame_button_panel, text="Copy", command=self.copy_frame).pack(side="left", padx=3)
        tk.Button(frame_button_panel, text="Paste", command=self.paste_frame).pack(side="left", padx=3)

        self.play_pause_button = tk.Button(frame_button_panel, text=" ▶ ", command=self.toggle_play_pause)
        self.play_pause_button.pack(side="left", padx=3)

        tk.Button(frame_button_panel, text="↑", command=self.move_frame_up).pack(side="left", padx=3)
        tk.Button(frame_button_panel, text="↓", command=self.move_frame_down).pack(side="left", padx=3)

        # Tạo frame chứa 2 cột: (1) Arduino Controls, (2) Neck Grid
        bottom_frame = tk.Frame(left_frame)
        bottom_frame.pack(fill="x", padx=(5,10), pady=(10, 10))

        # (1) Frame bên trái: Kết nối arduino và thông tin trạng thái
        connection_frame = tk.Frame(bottom_frame, bg="lightgrey", highlightbackground="black", highlightthickness=1,
                                    bd=2)
        connection_frame.pack(side="left", fill="both", expand=True)

        # (2) Frame bên phải: chừa chỗ cho lưới Neck Grid
        self.neck_canvas_frame = tk.Frame(bottom_frame, bg="white", width=200, height=200)
        self.neck_canvas_frame.pack(side="right", padx=10, pady=5)
        # Nút gửi tín hiệu cổ riêng
        send_neck_button = tk.Button(self.neck_canvas_frame, text="Send", font=("Arial", 9), width=5, height=2,
                                     command=self.send_neck_only)
        send_neck_button.grid(row=3, column=9, rowspan=3, padx=(10, 5), pady=5, sticky="ns")

        # ✅ TẠO LƯỚI CỔ 7x7 TRONG self.neck_canvas_frame
        self.neck_cells = {}
        self.neck_x = 0
        self.neck_y = 0

        for j, y in enumerate(range(3, -4, -1)):
            for i, x in enumerate(range(-3, 4)):
                cell = tk.Label(self.neck_canvas_frame, width=2, height=1, relief="solid", bg="white", cursor="hand2")
                cell.bind("<Button-1>", lambda e, x=x, y=y: [self.neck_canvas_frame.focus_set(), self.select_neck_cell(x, y)])
                cell.grid(row=j+1, column=i+1, padx=1, pady=1)
                self.neck_cells[(x, y)] = cell

        # Vẽ chỉ số trục X
        for i, x in enumerate(range(-3, 4)):
            tk.Label(self.neck_canvas_frame, text=str(x), bg="white").grid(row=0, column=i+1)
        # Vẽ chỉ số trục Y
        for j, y in enumerate(range(3, -4, -1)):
            tk.Label(self.neck_canvas_frame, text=str(y), bg="white").grid(row=7 - j, column=0)

        # Tô ô trung tâm vàng
        self.neck_cells[(0, 0)].config(bg="yellow")


        tk.Label(connection_frame, text="Arduino Connection & Controls", font=("Arial", 14), bg="lightgrey").pack(
            anchor="w")

        arduino_control_frame = tk.Frame(connection_frame, bg="lightgrey")
        arduino_control_frame.pack(fill="x", pady=2)

        self.connect_button = tk.Button(arduino_control_frame, text="Connect",
                                        command=lambda: self.arduino_connection.toggle_connection(self.connect_button,
                                                                                                  self.root))
        self.connect_button.pack(side="left", padx=5)

        checkbox_labels_frame = tk.Frame(connection_frame, bg="lightgrey")
        checkbox_labels_frame.pack(fill="x", pady=2)

        self.symmetry_var = tk.BooleanVar(value=False)
        tk.Checkbutton(checkbox_labels_frame, text="Symmetry", variable=self.symmetry_var, command=self.toggle_symmetry,
                       font=("Arial", 10), bg="lightgrey").pack(side="left")

        self.eye_label = tk.Label(checkbox_labels_frame, text="E: (0,0,0,0,0,0,0,0,0,0)", font=("Arial", 10),
                                  bg="lightgrey")
        self.eye_label.pack(side="left", padx=5)

        self.mouth_label = tk.Label(checkbox_labels_frame, text="M: (0,0,0,0,0,0,0,0,0,0,0)", font=("Arial", 10),
                                    bg="lightgrey")
        self.mouth_label.pack(side="left", padx=5)

        self.neck_label = tk.Label(checkbox_labels_frame, text="C_0,0", font=("Arial", 10), bg="lightgrey")
        self.neck_label.pack(side="left", padx=5)
        self.song_info_label = tk.Label(
            connection_frame,
            text="🎵 Lazy Song – Bruno Mars",
            font=("Arial", 30),
            bg="lightgrey",
            fg="gray25"
        )
        self.song_info_label.pack(anchor="w", padx=5, pady=(5, 0))

        # Canvas area
        canvas_area = tk.Frame(left_frame)
        canvas_area.pack(fill="x", expand=True, padx=5, pady=5)

        # (code canvas mặt và ảnh robot vẫn để trong canvas_area)

        # Arduino Connection
        connection_frame = tk.Frame(left_frame, bg="lightgrey", highlightbackground="black", highlightthickness=1,
                                    bd=2)
        connection_frame.pack(fill="x", padx=5, pady=(10, 10))

        # Khởi tạo FaceDrawer và FaceMover sau khi canvas đã tồn tại
        self.face_drawer = FaceDrawer(self.canvas, control_points, self)
        # – Vẽ các phần tĩnh (nền, tròng trắng mắt, mũi) chỉ 1 lần
        self.face_drawer.draw_static_parts()
        # – Khởi tạo các phần động (lưỡi, hàm, miệng, con ngươi, …) chỉ 1 lần
        self.face_drawer.init_dynamic_parts()
        self.face_drawer.ensure_layer_order()

        # Lần đầu vẽ xong, cũng cần set lại layering:
        # Khởi tạo lần đầu: hạ răng dưới môi rồi xếp lại các lớp
        self.canvas.tag_lower(self.face_drawer.tags["teeth"])
        self.canvas.tag_raise(self.face_drawer.tags["cover"])  # đảm bảo cover che môi & răng
        self.canvas.tag_raise(self.face_drawer.tags["lips"])
        self.canvas.tag_raise(self.face_drawer.tags["eyelid"])
        self.canvas.tag_raise(self.face_drawer.tags["nose"])
        self.canvas.tag_raise(self.face_drawer.tags["eyebrow"])

        self.face_mover = FaceMover(self.face_drawer)

    def toggle_play_pause(self):
        if not self.is_playing:
            self.play_song_with_frames()
            self.play_pause_button.config(text=" ⏸ ")
        else:
            if self.is_paused:
                pygame.mixer.music.unpause()
                self.is_paused = False
                self.play_pause_button.config(text=" ⏸ ")
            else:
                pygame.mixer.music.pause()
                self.is_paused = True
                self.play_pause_button.config(text=" ▶ ")

    def toggle_symmetry(self):
        enable_symmetry = self.symmetry_var.get()
        self.face_drawer.toggle_symmetry(enable_symmetry)
        print(f"Symmetry Enabled: {enable_symmetry}")

    def initialize_state_manager(self):
        """Initialize the StateManager after all components are created."""
        self.state_manager = StateManager(
            self,
            self.snl_calculator,
            self.face_drawer,
            self.original_points,
            self.eye_label,
            self.mouth_label,
            self.send_arduino_data
        )

        # 👇 Gán file trước rồi mới load (đúng thứ tự)
        self.state_manager.mouth_state_file = "assets_group/h/setup_mouth.h"
        self.state_manager.mouth_states = self.state_manager.read_mouth_file()


    def move_and_update(self, dx, dy):
        point_name = self.face_drawer.selected_point

        if point_name == "Right Lip Corner":
            alpha = 2.0
            current_dx, current_dy = self.snl_calculator.right_corner_value

            if dx == 0 and dy != 0:
                new_dy = max(-3, min(3, current_dy + dy))
                new_dx = current_dx
            elif dy == 0 and dx != 0:
                new_dx = max(-3, min(3, current_dx + dx))
                new_dy = current_dy
            else:
                new_dx = max(-3, min(3, current_dx + dx))
                new_dy = max(-3, min(3, current_dy + dy))

            # ✅ Đổi y nghiêng theo x thay vì x nghiêng theo y
            adjust_y = int(new_dx * alpha)
            x_offset = new_dx
            y_offset = new_dy + adjust_y

            new_x = self.original_points["Right Lip Corner"][0] + x_offset
            new_y = self.original_points["Right Lip Corner"][1] + y_offset

            self.face_drawer.control_points["Right Lip Corner"] = [new_x, new_y]
            self.snl_calculator.set_right_corner(new_dx, new_dy)
            if self.symmetry_var.get():
                # Tự động đối xứng sang mép trái
                mirrored_dx = -new_dx
                mirrored_dy = new_dy
                adjust_y_left = -int(mirrored_dx * alpha)
                x_offset_left = mirrored_dx
                y_offset_left = mirrored_dy + adjust_y_left

                new_x_left = self.original_points["Left Lip Corner"][0] + x_offset_left
                new_y_left = self.original_points["Left Lip Corner"][1] + y_offset_left

                self.face_drawer.control_points["Left Lip Corner"] = [new_x_left, new_y_left]
                self.snl_calculator.set_left_corner(mirrored_dx, mirrored_dy)



        elif point_name == "Left Lip Corner":
            alpha = 2.0
            current_dx, current_dy = self.snl_calculator.left_corner_value

            if dx == 0 and dy != 0:
                new_dy = max(-3, min(3, current_dy + dy))
                new_dx = current_dx
            elif dy == 0 and dx != 0:
                new_dx = max(-3, min(3, current_dx + dx))
                new_dy = current_dy
            else:
                new_dx = max(-3, min(3, current_dx + dx))
                new_dy = max(-3, min(3, current_dy + dy))

            # ✅ Mép trái: y nghiêng NGƯỢC chiều x
            adjust_y = -int(new_dx * alpha)
            x_offset = new_dx
            y_offset = new_dy + adjust_y

            new_x = self.original_points["Left Lip Corner"][0] + x_offset
            new_y = self.original_points["Left Lip Corner"][1] + y_offset

            self.face_drawer.control_points["Left Lip Corner"] = [new_x, new_y]
            self.snl_calculator.set_left_corner(new_dx, new_dy)
            if self.symmetry_var.get():
                # Tự động đối xứng sang mép phải
                mirrored_dx = -new_dx
                mirrored_dy = new_dy
                adjust_y_right = int(mirrored_dx * alpha)
                x_offset_right = mirrored_dx
                y_offset_right = mirrored_dy + adjust_y_right

                new_x_right = self.original_points["Right Lip Corner"][0] + x_offset_right
                new_y_right = self.original_points["Right Lip Corner"][1] + y_offset_right

                self.face_drawer.control_points["Right Lip Corner"] = [new_x_right, new_y_right]
                self.snl_calculator.set_right_corner(mirrored_dx, mirrored_dy)




        else:

            # 🔧 Tăng bước di chuyển lên 3 pixel để phản ánh đúng 1 đơn vị SNL

            self.face_mover.move_selected(dx * 3, dy * 3)
            self.snl_calculator.control_points = self.face_drawer.control_points

        # Cập nhật lại giao diện
        self.face_drawer.draw_face()

        if point_name in [
            "Left Lip Corner", "Right Lip Corner",
            "Upper Left Lip", "Upper Right Lip",
            "Lower Left Lip", "Lower Right Lip",
            "Jaw", "Tongue"
        ]:
            self.state_manager.update_mouth_label()
        elif point_name in [
            "Left Pupil", "Right Pupil",
            "Upper Left Eyelid", "Lower Left Eyelid",
            "Upper Right Eyelid", "Lower Right Eyelid",
            "Left Eyebrow", "Right Eyebrow",
            "Left Eyebrow_end", "Right Eyebrow_end"
        ]:
            self.state_manager.update_eye_label()

    def toggle_arduino_connection(self):
        """Chuyển đổi trạng thái kết nối Arduino."""
        self.arduino_connection.toggle_connection(self.arduino_button, self.root)

    def send_arduino_data(self, data):
        """Gửi dữ liệu qua Arduino."""
        if self.arduino_connection.is_connected:
            # print(f"(1)Sending data to Arduino: {data}")  # Debug
            self.arduino_connection.send_data(data)
        #else:
            #print("Arduino not connected. Data not sent.")

    def open_giaotiep_app(self):
        """Đóng App_setup và mở App_giaotiep."""
        self.root.destroy()  # Hủy cửa sổ hiện tại của Tkinter
        os.system(f'"{sys.executable}" "project_py/apps/Com_app.py"')  # Mở Com_app
        sys.exit(0)  # Thoát ứng dụng hoàn toàn

    def close_app(self):
        """Đóng ứng dụng hiện tại."""
        self.root.destroy()

    def back_to_home(self):
        """Quay về trang chủ."""
        self.root.destroy()
        os.system(f'"{sys.executable}" "project_py/apps/homepage.py"')
        sys.exit(0)

    def new_frame(self):
        # Tạo tên frame mới
        name = f"Frame {len(self.frames) + 1}"

        # Lấy trạng thái trước đó nếu có
        if self.frames:
            last = self.frames[-1]
            eye_snl = last.get("eye_snl", [0] * 10)
            mouth_snl = last.get("mouth_snl", [0] * 11)
            neck = last.get("neck", [0, 0])
        else:
            eye_snl = [0] * 10
            mouth_snl = [0] * 11
            neck = [0, 0]

        # Áp dụng lên mặt
        self.snl_calculator.apply_snl_to_points(eye_snl, self.face_drawer.control_points, self.original_points)
        self.snl_calculator.apply_snl_to_points(mouth_snl, self.face_drawer.control_points, self.original_points)
        self.face_drawer.draw_face()
        self.select_neck_cell(*neck)

        # Tạo frame mới từ trạng thái đó
        new_frame = {
            "name": name,
            "eye_snl": eye_snl,
            "mouth_snl": mouth_snl,
            "neck": neck
        }

        self.frames.append(new_frame)
        self.update_singing_frame_listbox()
        self.singing_frame_listbox.selection_clear(0, tk.END)
        self.singing_frame_listbox.selection_set(len(self.frames) - 1)
        self.save_frames_compact()

    def save_frame(self):
        idxs = self.singing_frame_listbox.curselection()
        if not idxs:
            return
        idx = idxs[0]
        if idx < 0 or idx >= len(self.frames):
            return

        eye_snl = [int(x) for x in self.snl_calculator.calculate_snl_2()]
        mouth_snl = [int(x) for x in self.snl_calculator.calculate_snl()]

        self.frames[idx]["eye_snl"] = eye_snl
        self.frames[idx]["mouth_snl"] = mouth_snl
        self.frames[idx]["neck"] = [self.neck_x, self.neck_y]

        #essagebox.showinfo("Saved", f"Frame {idx + 1} đã được cập nhật.")
        self.save_frames_compact()

    def delete_frame(self):
        idxs = self.singing_frame_listbox.curselection()
        if not idxs:
            return

        #confirm = messagebox.askyesno("Xác nhận xoá", f"Bạn có chắc muốn xoá {len(idxs)} frame?")
        #if not confirm:
        #    return

        # Lưu vị trí đầu tiên trước khi xoá
        first_idx = idxs[0]

        for idx in reversed(idxs):
            if 0 <= idx < len(self.frames):
                del self.frames[idx]

        self.renumber_frame_names()
        self.update_singing_frame_listbox()

        # Nếu vẫn còn frame thì giữ highlight dòng gần nhất
        if self.frames:
            new_idx = min(first_idx, len(self.frames) - 1)
            self.singing_frame_listbox.selection_set(new_idx)
            self.singing_frame_listbox.see(new_idx)
        self.save_frames_compact()

    def copy_frame(self):
        idxs = self.singing_frame_listbox.curselection()
        if not idxs:
            return
        self.copied_frames = [self.frames[i].copy() for i in idxs]
       #messagebox.showinfo("Copied", f"Đã sao chép {len(self.copied_frames)} frame.")

    def paste_frame(self):
        if not hasattr(self, 'copied_frames') or not self.copied_frames:
            return

        idxs = self.singing_frame_listbox.curselection()
        insert_idx = idxs[-1] + 1 if idxs else len(self.frames)

        for i, copied in enumerate(self.copied_frames):
            self.frames.insert(insert_idx + i, copied.copy())

        self.renumber_frame_names()
        self.update_singing_frame_listbox()

        # Sau khi paste, chọn các frame mới vừa dán
        self.singing_frame_listbox.selection_clear(0, tk.END)
        self.save_frames_compact()
        for i in range(insert_idx, insert_idx + len(self.copied_frames)):
            self.singing_frame_listbox.selection_set(i)
            self.singing_frame_listbox.see(i)

    def load_selected_frame(self, event=None):
        idxs = self.singing_frame_listbox.curselection()
        if not idxs:
            return
        if len(idxs) > 1:
            return  # 👉 Nếu chọn nhiều dòng (Shift), thì không làm gì cả

        idx = idxs[-1]

        # Nếu không giữ shift và chỉ chọn 1 dòng → load frame như cũ
        self.highlight_and_show_frame(idx)

        # ✅ Nếu đang pause thì cập nhật lại vị trí phát
        if self.is_paused or not self.is_playing:
            self.frame_index = idx
            current_time = idx * self.frame_interval
            self.audio_slider.set(current_time)
            minutes = int(current_time) // 60
            seconds = int(current_time) % 60
            self.current_time_label.config(text=f"{minutes:02}:{seconds:02}")

            if pygame.mixer.music.get_busy():
                try:
                    pygame.mixer.music.play(start=current_time)
                    pygame.mixer.music.pause()
                except:
                    pass  # Không in log nữa

    def update_singing_frame_listbox(self):
        self.singing_frame_listbox.delete(0, tk.END)
        for frame in self.frames:
            self.singing_frame_listbox.insert(tk.END, frame['name'])

    def save_frames_to_file(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON Files", "*.json")])
        if not file_path:
            return
        try:
            with open(file_path, "w") as f:
                json.dump(self.frames, f, indent=4)
            #messagebox.showinfo("Lưu thành công", f"Đã lưu {len(self.frames)} frame vào {file_path}")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu file: {e}")

    def load_frames_from_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if not file_path:
            return
        try:
            with open(file_path, "r") as f:
                self.frames = json.load(f)
            self.update_singing_frame_listbox()
            messagebox.showinfo("Tải thành công", f"Đã tải {len(self.frames)} frame từ {file_path}")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể mở file: {e}")

    def play_song_with_frames(self):
        file_path = "audio/lazy_song.mp3"
        if not os.path.exists(file_path):
            messagebox.showerror("Lỗi", "Không tìm thấy file audio: audio/lazy_song.mp3")
            return

        if not self.frames:
            messagebox.showwarning("Không có frame", "Bạn chưa tạo frame nào để phát.")
            return

        # Đảm bảo reload lại trạng thái miệng mới nhất từ file
        self.state_manager.mouth_states = self.state_manager.read_mouth_file()

        # Nếu đang chạy rồi thì không khởi tạo lại
        if self.is_playing:
            return

        # Load nhạc
        pygame.mixer.music.load(file_path)
        self.audio_duration = pygame.mixer.Sound(file_path).get_length()
        self.audio_slider.config(to=int(self.audio_duration))
        minutes = int(self.audio_duration) // 60
        seconds = int(self.audio_duration) % 60
        self.total_time_label.config(text=f"{minutes:02}:{seconds:02}")

        start_time = self.audio_slider.get()
        self.start_wall_time = time.time() - start_time
        self.frame_index = int(start_time / self.frame_interval)
        self.is_paused = False
        self.is_playing = True
        # Reset trạng thái cũ để buộc cập nhật lại khuôn miệng mới
        self.last_mouth_name = None
        # ✅ Cập nhật khuôn mặt đúng frame trước khi phát
        self.highlight_and_show_frame(self.frame_index)

        pygame.mixer.music.play(start=start_time)
        self.audio_slider.set(start_time)
        self.current_time_label.config(text=f"{int(start_time) // 60:02}:{int(start_time) % 60:02}")

        self.frame_thread = threading.Thread(target=self.frame_loop)
        self.frame_thread.start()

    def move_frame_up(self):
        idxs = self.singing_frame_listbox.curselection()
        if not idxs or idxs[0] == 0:
            return
        idx = idxs[0]
        self.frames[idx - 1], self.frames[idx] = self.frames[idx], self.frames[idx - 1]
        self.renumber_frame_names()
        self.update_singing_frame_listbox()
        self.singing_frame_listbox.selection_set(idx - 1)

    def move_frame_down(self):
        idxs = self.singing_frame_listbox.curselection()
        if not idxs or idxs[0] >= len(self.frames) - 1:
            return
        idx = idxs[0]
        self.frames[idx + 1], self.frames[idx] = self.frames[idx], self.frames[idx + 1]
        self.renumber_frame_names()
        self.update_singing_frame_listbox()
        self.singing_frame_listbox.selection_set(idx + 1)

    def renumber_frame_names(self):
        for i, frame in enumerate(self.frames):
            frame['name'] = f"Frame {i + 1}"

    def on_slider_change(self, value):
        if not self.frames or self.audio_duration == 0:
            return
        current_sec = float(value)
        minutes = int(current_sec) // 60
        seconds = int(current_sec) % 60
        self.current_time_label.config(text=f"{minutes:02}:{seconds:02}")
        # Tính số frame tương ứng với thời điểm slider
        index = int(current_sec / self.frame_interval)
        if index >= len(self.frames):
            index = len(self.frames) - 1

        if not self.is_playing:
            # Hiển thị ngay frame đó trên canvas và lưu lại vị trí
            self.highlight_and_show_frame(index)
            self.frame_index = index

        if self.is_paused:
            # Khi đang pause và kéo slider, chúng ta muốn dừng hoàn toàn thread cũ
            self.is_playing = False
        if index >= len(self.frames):
            index = len(self.frames) - 1
        if not self.is_playing:
            self.highlight_and_show_frame(index)
            self.frame_index = index
        if self.is_paused:
            self.is_playing = False  # Cho phép Play từ vị trí mới sau khi kéo slider

    def highlight_and_show_frame(self, index):
        frame = self.frames[index]
        eye_snl = frame.get("eye_snl", [0] * 10)
        mouth_snl = frame.get("mouth_snl", [0] * 11)

        # 4. Cập nhật label hiển thị
        self.eye_label.config(
            text=f"E_{','.join(str(int(x)) if x == int(x) else str(x) for x in eye_snl)}"
        )
        self.mouth_label.config(
            text=f"M_{','.join(str(int(x)) if x == int(x) else str(x) for x in mouth_snl)}"
        )

        # 5. Áp dụng SNL lên control_points
        self.snl_calculator.apply_snl_to_points(
            eye_snl, self.face_drawer.control_points, self.original_points
        )
        self.snl_calculator.apply_snl_to_points(
            mouth_snl, self.face_drawer.control_points, self.original_points
        )

        # 6. Áp dụng symmetry nếu đánh dấu
        if self.symmetry_var.get():
            self.snl_calculator.apply_symmetry(self.face_drawer.control_points)

        # 7. Vẽ mặt lần đầu hoặc cập nhật động
        self.face_drawer.draw_face()

        # 8. —— ENSURE LAYERING ——
        # Đảm bảo thứ tự: răng dưới môi, môi dưới mí mắt, mí mắt dưới mũi, mũi dưới chân mày
        # (dù là lần đầu hay update)
        self.canvas.tag_lower(self.face_drawer.tags["teeth"], self.face_drawer.tags["lips"])
        self.canvas.tag_raise(self.face_drawer.tags["cover"])
        self.canvas.tag_raise(self.face_drawer.tags["lips"])
        self.canvas.tag_raise(self.face_drawer.tags["eyelid"])
        self.canvas.tag_raise(self.face_drawer.tags["nose"])
        self.canvas.tag_raise(self.face_drawer.tags["eyebrow"])

        # 9. Gửi data xuống Arduino
        self.send_arduino_data(f"E_{','.join(map(str, eye_snl))}")
        self.send_arduino_data(f"M_{','.join(map(str, mouth_snl))}")

        # 10. Cập nhật neck nếu có
        neck = frame.get('neck', [0, 0])
        self.select_neck_cell(neck[0], neck[1])

        # ✅ 11. Cập nhật highlight khung listbox
        # ✅ 11. Cập nhật highlight khung listbox (luôn làm, không phụ thuộc is_playing)
        self.singing_frame_listbox.selection_clear(0, tk.END)
        self.singing_frame_listbox.selection_set(index)
        self.singing_frame_listbox.see(index)

    def toggle_pause_resume(self):
        if not self.is_playing:
            return

        if not self.is_paused:
            pygame.mixer.music.pause()
            self.is_paused = True
        else:
            pygame.mixer.music.unpause()
            self.is_paused = False

    def frame_loop(self):
        start_time = time.time() - self.frame_index * self.frame_interval
        while self.is_playing:
            if self.is_paused:
                time.sleep(0.01)
                continue

            elapsed = time.time() - start_time
            expected_frame = int(elapsed / self.frame_interval)

            if expected_frame >= len(self.frames):
                # 🔁 Hết nhạc → dừng lại
                self.is_playing = False
                break

            if expected_frame != self.frame_index:
                self.frame_index = expected_frame
                self.audio_slider.set(self.frame_index * self.frame_interval)
                minutes = self.frame_index * self.frame_interval // 60
                seconds = self.frame_index * self.frame_interval % 60
                self.current_time_label.config(text=f"{int(minutes):02}:{int(seconds):02}")
                self.highlight_and_show_frame(self.frame_index)

            self.root.update()
            time.sleep(0.005)  # Cho Tkinter cơ hội xử lý sự kiện

        pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False
        self.play_pause_button.config(text=" ▶ ")


    def select_neck_cell(self, x, y):
        # Reset màu tất cả ô về trắng
        for cell in self.neck_cells.values():
            cell.config(bg="white")

        # Tô lại điểm đang chọn
        self.neck_cells[(x, y)].config(bg="yellow")
        self.neck_x = x
        self.neck_y = y

        # Gửi dữ liệu đến Arduino
        self.send_arduino_data(f"C_{x},{-y}")
        self.neck_label.config(text=f"C_{x},{-y}")
        self.neck_selected = True

        # 👉 Chỉ set keyboard_mode = "neck" nếu người dùng click chuột
        if self.root.focus_get() == self.neck_canvas_frame:
            self.keyboard_mode = "neck"

    def send_neck_only(self):
        """Gửi riêng tín hiệu cổ đến Arduino để test."""
        x, y = self.neck_x, self.neck_y
        self.send_arduino_data(f"C_{x},{-y}")
        messagebox.showinfo("Sent", f"Đã gửi C_{x},{-y} đến Arduino")

    def set_keyboard_mode(self, mode):
        self.keyboard_mode = mode

    def _ensure_layering(self):
        self.canvas.tag_lower(self.face_drawer.tags["teeth"], self.face_drawer.tags["lips"])

    def save_frames_compact(self):
        with open("data/frames/frames.json", "w", encoding="utf-8") as f:
            f.write("[\n")
            for i, frame in enumerate(self.frames):
                json_str = json.dumps(frame, separators=(",", ":"))
                if i < len(self.frames) - 1:
                    f.write(json_str + ",\n")
                else:
                    f.write(json_str + "\n")
            f.write("]")


if __name__ == "__main__":
    root = tk.Tk()
    app = SingApp(root)


    def on_closing():
        app.save_frames_compact()
        root.destroy()


    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()