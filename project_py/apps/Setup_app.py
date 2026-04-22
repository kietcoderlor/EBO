import os
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog
import json
from tkinter import filedialog
from PIL import Image, ImageTk
from tkinter import messagebox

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

class SetupApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Setup Application")
        root.geometry("1200x900")  # Thiết lập kích thước cố định
        root.resizable(False, False)  # Ngăn thay đổi kích thước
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

        # Create Arduino connection
        self.arduino_connection = ArduinoConnection()

        # Save original points for calculations
        self.original_points = {key: value[:] for key, value in control_points.items()}

        # Create SNL Calculator
        self.snl_calculator = SNLCalculator(control_points, self.original_points)

        # Create main layout (all widgets and listboxes)
        self.create_main_layout(control_points)

        # Initialize FaceDrawer
        self.face_drawer = FaceDrawer(self.canvas, control_points, self)
        self.face_drawer.draw_face()

        # Initialize FaceMover
        self.face_mover = FaceMover(self.face_drawer)

        # Initialize State Manager after all required components are created
        self.initialize_state_manager()

        # Bind keyboard events for moving points
        self.root.bind("<Up>", lambda event: self.move_and_update(0, -1))
        self.root.bind("<Down>", lambda event: self.move_and_update(0, 1))
        self.root.bind("<Left>", lambda event: self.move_and_update(-1, 0))
        self.root.bind("<Right>", lambda event: self.move_and_update(1, 0))

        self.eye_images = {}
        self.mouth_images = {}
        self.load_image_mappings()



    def create_main_layout(self, control_points):
        """Create the main layout of the application."""
        # Khung trái và phải
        left_frame = tk.Frame(self.root)
        left_frame.pack(side="left", fill="both", expand=True, padx=10, pady=(50, 100))

        right_frame = tk.Frame(self.root, height=660)  # đúng chiều cao mặt + upload
        right_frame.pack(side="right", fill="y", padx=(0,5), pady=(50, 100))  # anchor top

        right_frame.rowconfigure(0, weight=2)  # Eye States chiếm 2 phần
        right_frame.rowconfigure(1, weight=3)  # Mouth States chiếm 3 phần
        right_frame.columnconfigure(0, weight=1)  # Cho phép Eye và Mouth kéo đều ngang

        # --- Khu vực bên trái: Vẽ mặt + Ảnh robot thực tế ---
        canvas_area = tk.Frame(left_frame)
        canvas_area.pack(fill="x", expand=True, padx=5, pady=5)

        # Canvas vẽ mặt robot
        self.canvas = tk.Canvas(canvas_area, width=500, height=500, bg="peachpuff", highlightbackground="black",
                                highlightthickness=1, bd=2)
        self.canvas.pack(side="left", expand=True, padx=5, pady=5)

        # Canvas hiển thị ảnh robot thực tế
        right_of_canvas_frame = tk.Frame(canvas_area, width=400, height=400, bg="white", highlightbackground="black",
                                         highlightthickness=1)
        right_of_canvas_frame.pack(side="left", expand=True, padx=5, pady=5)

        self.real_image_label = tk.Label(right_of_canvas_frame, text="Robot Image", bg="white")
        self.real_image_label.pack(padx=5, pady=5)

        self.real_image_canvas = tk.Canvas(right_of_canvas_frame, width=500, height=500, bg="lightgray")
        self.real_image_canvas.pack()

        # --- Khu vực dưới cùng bên trái: Kết nối Arduino và thông tin trạng thái ---
        connection_frame = tk.Frame(left_frame, bg="lightgrey", highlightbackground="black", highlightthickness=1, bd=2)
        connection_frame.pack(fill="x", padx=5, pady=(10,10))  # Giảm padding dưới

        # Khung điều khiển Timeout Servo nằm ngay dưới khung kết nối Arduino
        timeout_frame = tk.Frame(left_frame, bg="lightgray", highlightbackground="black", highlightthickness=1, bd=2)
        timeout_frame.pack(fill="x", padx=5, pady=(0, 10))

        tk.Label(timeout_frame, text="Send text to Arduino:", bg="lightgray", font=("Arial", 10)).pack(side="left",
                                                                                                        padx=5)
        self.timeout_entry = tk.Entry(timeout_frame, width=10)
        self.timeout_entry.insert(0, "20000")  # mặc định 20s
        self.timeout_entry.pack(side="left", padx=5)

        send_button = tk.Button(timeout_frame, text="Send", command=self.send_timeout_to_arduino)
        send_button.pack(side="left", padx=5)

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

        # --- Khu vực bên phải: Eye States + Mouth States ---
        eyes_frame = tk.Frame(right_frame, bg="lightblue", highlightbackground="black", highlightthickness=1, bd=2)
        eyes_frame.grid(row=0, column=0, sticky="nsew", pady=(0,10))

        tk.Label(eyes_frame, text="Eye States", font=("Arial", 14), bg="lightblue").pack(anchor="w")
        self.eye_state_listbox = tk.Listbox(eyes_frame)
        self.eye_state_listbox.pack(fill="both", expand=True, padx=5, pady=5)

        button_frame_eye = tk.Frame(eyes_frame)
        button_frame_eye.pack(fill="x", pady=5)
        tk.Button(button_frame_eye, text="New", command=self.new_eye_state).pack(side="left", padx=5)
        tk.Button(button_frame_eye, text="Save", command=self.save_eye_state).pack(side="left", padx=5)
        tk.Button(button_frame_eye, text="Del", command=self.delete_eye_state).pack(side="left", padx=5)

        mouth_frame = tk.Frame(right_frame, bg="lightgreen", highlightbackground="black", highlightthickness=1, bd=2)
        mouth_frame.grid(row=1, column=0, sticky="nsew", pady=(10,0))

        tk.Label(mouth_frame, text="Mouth States", font=("Arial", 14), bg="lightgreen").pack(anchor="w")
        self.mouth_state_listbox = tk.Listbox(mouth_frame)
        self.mouth_state_listbox.pack(fill="both", expand=True, padx=5, pady=5)

        button_frame_mouth = tk.Frame(mouth_frame)
        button_frame_mouth.pack(fill="x", pady=5)
        tk.Button(button_frame_mouth, text="New", command=self.new_mouth_state).pack(side="left", padx=5)
        tk.Button(button_frame_mouth, text="Save", command=self.save_mouth_state).pack(side="left", padx=5)
        tk.Button(button_frame_mouth, text="Del", command=self.delete_mouth_state).pack(side="left", padx=5)

        top_left_frame = tk.Frame(left_frame)
        top_left_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Canvas area
        canvas_area = tk.Frame(top_left_frame)
        canvas_area.pack(fill="x", expand=True, padx=5, pady=5)

        # (code canvas mặt và ảnh robot vẫn để trong canvas_area)

        # Arduino Connection
        connection_frame = tk.Frame(top_left_frame, bg="lightgrey", highlightbackground="black", highlightthickness=1,
                                    bd=2)
        connection_frame.pack(fill="x", padx=5, pady=(10, 10))


    def toggle_symmetry(self):
        enable_symmetry = self.symmetry_var.get()
        self.face_drawer.toggle_symmetry(enable_symmetry)
        print(f"Symmetry Enabled: {enable_symmetry}")

    def upload_real_image(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png;*.jpg;*.jpeg")])
        if file_path:
            img = Image.open(file_path)
            img = img.resize((500, 500), Image.LANCZOS)
            self.robot_real_photo = ImageTk.PhotoImage(img)
            self.real_image_canvas.create_image(0, 0, anchor="nw", image=self.robot_real_photo)

            # Gán ảnh theo trạng thái đang chọn
            eye_selection = self.eye_state_listbox.curselection()
            if eye_selection:
                state_name = self.eye_state_listbox.get(eye_selection[0])
                self.eye_images[state_name] = file_path

            mouth_selection = self.mouth_state_listbox.curselection()
            if mouth_selection:
                state_name = self.mouth_state_listbox.get(mouth_selection[0])
                self.mouth_images[state_name] = file_path

            # Sau khi gán thì lưu mapping luôn
            self.save_image_mappings()

    def initialize_state_manager(self):
        """Initialize the StateManager after all components are created."""
        self.state_manager = StateManager(
            self,  # 🔥 truyền SetupApp vào
            self.snl_calculator,
            self.face_drawer,
            self.original_points,
            self.eye_state_listbox,
            self.mouth_state_listbox,
            self.eye_label,
            self.mouth_label,
            self.send_arduino_data  # Hàm callback để gửi dữ liệu qua Arduino
        )

        self.state_manager.load_eye_states()
        self.state_manager.load_mouth_states()

        # Liên kết sự kiện chọn Listbox để cập nhật trạng thái
        self.eye_state_listbox.bind("<<ListboxSelect>>", self.state_manager.update_eye_state_from_listbox)
        self.mouth_state_listbox.bind("<<ListboxSelect>>", self.state_manager.update_mouth_state_from_listbox)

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

    def new_eye_state(self):  self.state_manager.new_eye_state()

    def save_eye_state(self):
        self.state_manager.save_eye_state()
        self.save_image_mappings()  # <--- thêm dòng này để lưu file eye_images.json
        self.load_image_mappings()  # thêm dòng này

    def new_mouth_state(self):  self.state_manager.new_mouth_state()

    def save_mouth_state(self):
        self.state_manager.save_mouth_state()
        self.save_image_mappings()  # <--- thêm dòng này để lưu file mouth_images.json
        self.load_image_mappings()  # thêm dòng này

    def delete_eye_state(self):
        """Xóa trạng thái mắt hiện hành từ listbox."""
        selection = self.eye_state_listbox.curselection()
        if not selection:
            messagebox.showerror("Error", "No eye state selected.")
            return

        state_name = self.eye_state_listbox.get(selection[0])
        if messagebox.askyesno("Delete Confirmation", f"Are you sure you want to delete '{state_name}'?"):
            del self.state_manager.eye_states[state_name]
            self.state_manager.write_setup_file("assets_group/h/setup_eye.h", self.state_manager.eye_states)
            self.state_manager.load_eye_states()
    def delete_mouth_state(self):
        """Xóa trạng thái miệng hiện hành từ listbox."""
        selection = self.mouth_state_listbox.curselection()
        if not selection:
            messagebox.showerror("Error", "No mouth state selected.")
            return

        state_name = self.mouth_state_listbox.get(selection[0])

        if messagebox.askyesno("Delete Confirmation", f"Are you sure you want to delete '{state_name}'?"):
            del self.state_manager.mouth_states[state_name]
            self.state_manager.write_setup_file("assets_group/h/setup_mouth.h", self.state_manager.mouth_states)
            self.state_manager.load_mouth_states()

    def toggle_arduino_connection(self):
        """Chuyển đổi trạng thái kết nối Arduino."""
        self.arduino_connection.toggle_connection(self.arduino_button, self.root)

    def upload_image_for_state(self, is_eye=True):
        file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png;*.jpg;*.jpeg")])
        if not file_path:
            return

        if is_eye:
            selection = self.eye_state_listbox.curselection()
            if not selection:
                messagebox.showerror("Error", "No eye state selected.")
                return
            state_name = self.eye_state_listbox.get(selection[0])
            self.eye_images[state_name] = file_path
        else:
            selection = self.mouth_state_listbox.curselection()
            if not selection:
                messagebox.showerror("Error", "No mouth state selected.")
                return
            state_name = self.mouth_state_listbox.get(selection[0])
            self.mouth_images[state_name] = file_path

    def save_image_mappings(self):
        with open("data/mappings/eye_images.json", "w") as f:
            json.dump(self.eye_images, f)
        with open("data/mappings/mouth_images.json", "w") as f:
            json.dump(self.mouth_images, f)

    def load_image_mappings(self):
        if os.path.exists("data/mappings/eye_images.json"):
            with open("data/mappings/eye_images.json", "r") as f:
                self.eye_images = json.load(f)
        else:
            # Nếu chưa có file, tự tạo file rỗng
            self.eye_images = {}
            with open("data/mappings/eye_images.json", "w") as f:
                json.dump(self.eye_images, f)

        if os.path.exists("data/mappings/mouth_images.json"):
            with open("data/mappings/mouth_images.json", "r") as f:
                self.mouth_images = json.load(f)
        else:
            # Nếu chưa có file, tự tạo file rỗng
            self.mouth_images = {}
            with open("data/mappings/mouth_images.json", "w") as f:
                json.dump(self.mouth_images, f)

    def send_arduino_data(self, data):
        """Gửi dữ liệu qua Arduino."""
        print(f"[LOG] Send to Arduino: {data}")
        if self.arduino_connection.is_connected:
            self.arduino_connection.send_data(data)
        else:
            print("[LOG] Arduino is not connected.")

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

    def send_timeout_to_arduino(self):
        value = self.timeout_entry.get().strip().lower()

        # Nếu là số → gửi TIMEOUT
        if value.isdigit():
            ms = int(value)
            if 5000 <= ms <= 60000:
                command = f"TIMEOUT:{ms}"
                print(f"[LOG] Sending timeout command to Arduino: {command}")
                self.send_arduino_data(command)
            else:
                messagebox.showwarning("Invalid Input", "Please enter a number between 5000 and 60000.")
        # Nếu là chữ off hoặc reset
        elif value in ["off", "reset"]:
            print(f"[LOG] Sending command to Arduino: {value.upper()}")
            self.send_arduino_data(value.upper())
        else:
            messagebox.showwarning("Invalid Input", "Please enter a number (5000–60000) or type 'off' / 'reset'.")


if __name__ == "__main__":
    root = tk.Tk()
    app = SetupApp(root)
    root.mainloop()
