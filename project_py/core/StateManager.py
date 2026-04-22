import tkinter as tk
from tkinter import messagebox, simpledialog
import os
from PIL import Image, ImageTk
import json

class StateManager:
    def __init__(self, app, snl_calculator, face_drawer, original_points,
                 eye_state_listbox=None, mouth_state_listbox=None,
                 eye_label=None, mouth_label=None, arduino_update_callback=None):
        self.app = app  # 🔥 Lưu SetupApp vào
        self.snl_calculator = snl_calculator
        self.face_drawer = face_drawer
        self.original_points = original_points
        self.eye_state_listbox = eye_state_listbox
        self.mouth_state_listbox = mouth_state_listbox
        self.eye_label = eye_label
        self.mouth_label = mouth_label
        self.arduino_update_callback = arduino_update_callback  # Callback để gửi dữ liệu qua Arduino

        # Khởi tạo các trạng thái từ file
        self.eye_states = self.read_eye_file()
        self.mouth_states = self.read_mouth_file()

        # Nếu listbox tồn tại, tải các trạng thái vào
        if self.eye_state_listbox:
            self.load_eye_states()
        if self.mouth_state_listbox:
            self.load_mouth_states()


    def update_eye_state(self, event=None):
        """Cập nhật trạng thái mắt, gửi Arduino và load ảnh."""
        selection = self.eye_state_listbox.curselection()
        if not selection:
            return
        state_name = self.eye_state_listbox.get(selection[0])


        snl = self.eye_states.get(state_name, [0] * 10)
        self.snl_calculator.apply_snl_to_points(snl, self.face_drawer.control_points, self.original_points)
        self.load_control_points_from_file(state_name, is_eye=False)  # 🔥 Load control points từ file
        self.face_drawer.draw_face()
        self.update_eye_label()

        if hasattr(self.app, 'eye_images') and state_name in self.app.eye_images:
            img_path = self.app.eye_images[state_name]
            if os.path.exists(img_path):
                img = Image.open(img_path)
                img = img.resize((500, 500), Image.LANCZOS)
                if hasattr(self.app, 'real_image_canvas') and self.app.real_image_canvas is not None:
                    try:
                        self.app.real_image_canvas.delete("all")
                    except:
                        pass
                if hasattr(self.app, "real_image_canvas") and self.app.real_image_canvas:
                    self.app.real_image_canvas.delete("all")
                    try:
                        self.app.robot_real_photo = ImageTk.PhotoImage(img)
                        self.app.real_image_canvas.create_image(0, 0, anchor="nw", image=self.app.robot_real_photo)
                    except:
                        pass
            else:
                if hasattr(self.app, 'real_image_canvas') and self.app.real_image_canvas is not None:
                    try:
                        self.app.real_image_canvas.delete("all")
                    except:
                        pass
        else:
            if hasattr(self.app, 'real_image_canvas') and self.app.real_image_canvas is not None:
                try:
                    self.app.real_image_canvas.delete("all")
                except:
                    pass

    def update_mouth_state(self, event=None):
        self.mouth_states = self.read_mouth_file()
        """Cập nhật trạng thái miệng, gửi Arduino và load ảnh."""
        selection = self.mouth_state_listbox.curselection()
        if not selection:
            return
        state_name = self.mouth_state_listbox.get(selection[0])

        self.app.load_image_mappings()  # 🔥 Gọi đúng app

        snl = self.mouth_states.get(state_name, [0] * 11)
        self.snl_calculator.apply_snl_to_points(snl, self.face_drawer.control_points, self.original_points)
        self.face_drawer.draw_face()
        self.update_mouth_label()

        if hasattr(self.app, 'mouth_images') and state_name in self.app.mouth_images:
            img_path = self.app.mouth_images[state_name]
            if os.path.exists(img_path):
                img = Image.open(img_path)
                img = img.resize((500, 500), Image.LANCZOS)
                if hasattr(self.app, 'real_image_canvas') and self.app.real_image_canvas is not None:
                    try:
                        self.app.real_image_canvas.delete("all")
                    except:
                        pass

                if hasattr(self.app, 'real_image_canvas') and self.app.real_image_canvas is not None:
                    try:
                        self.app.real_image_canvas.delete("all")
                    except:
                        pass
                    try:
                        self.app.robot_real_photo = ImageTk.PhotoImage(img)
                        self.app.real_image_canvas.create_image(0, 0, anchor="nw", image=self.app.robot_real_photo)
                    except:
                        pass

            else:
                if hasattr(self.app, 'real_image_canvas') and self.app.real_image_canvas is not None:
                    try:
                        self.app.real_image_canvas.delete("all")
                    except:
                        pass
        else:
            if hasattr(self.app, 'real_image_canvas') and self.app.real_image_canvas is not None:
                try:
                    self.app.real_image_canvas.delete("all")
                except:
                    pass
    def read_eye_file(self):
        """Đọc trạng thái mắt từ file setup_eye.h."""
        try:
            with open("assets_group/h/setup_eye.h", "r") as file:
                states = {}
                for line in file:
                    if line.strip():
                        name, values = line.split(maxsplit=1)
                        states[name] = list(map(int, values.split(',')))
                return states
        except FileNotFoundError:
            messagebox.showwarning("Warning", "File assets_group/h/setup_eye.h not found. Defaulting to empty states.")
            return {}

    def read_mouth_file(self):
        """Đọc setup_mouth.h thành dict mouth_states."""
        states = {}
        try:
            with open("assets_group/h/setup_mouth.h", "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    name, values = line.strip().split(maxsplit=1)

                    if name.endswith("_corners"):
                        continue  # ⛔ Bỏ qua các dòng lưu tọa độ mép

                    data = list(map(int, values.split(',')))
                    states[name] = data
        except Exception as e:
            print(f"Error reading mouth file: {e}")
        return states

    def write_setup_file(self, filename, states):
        """Ghi trạng thái vào file."""
        try:
            with open(filename, "w") as file:
                for name, data in states.items():
                    file.write(f"{name} {','.join(map(str, data))}\n")
        except IOError:
            messagebox.showerror("Error", f"Failed to write to {filename}.")

    def load_eye_states(self):
        """Hiển thị trạng thái mắt trong Listbox."""
        self.eye_state_listbox.delete(0, tk.END)
        for state in self.eye_states:
            self.eye_state_listbox.insert(tk.END, state)
        self.update_eye_label()

    def load_mouth_states(self):
        """Hiển thị trạng thái miệng trong Listbox."""
        self.mouth_state_listbox.delete(0, tk.END)
        for state in self.mouth_states:
            self.mouth_state_listbox.insert(tk.END, state)
        self.update_mouth_label()

    def new_eye_state(self):
        """Tạo trạng thái mắt mới."""
        state_name = simpledialog.askstring("New Eye State", "Enter state name:")
        if not state_name or state_name in self.eye_states:
            messagebox.showerror("Error", "Invalid or duplicate state name.")
            return
        self.eye_states[state_name] = [0] * 10
        self.write_setup_file("assets_group/h/setup_eye.h", self.eye_states)
        self.load_eye_states()

    def new_mouth_state(self):
        """Tạo trạng thái miệng mới."""
        state_name = simpledialog.askstring("New Mouth State", "Enter a name for the new mouth state:")
        if not state_name or state_name in self.mouth_states:
            messagebox.showerror("Error", "Invalid or duplicate state name.")
            return
        # Mặc định giá trị trạng thái miệng mới là tất cả 0
        self.mouth_states[state_name] = [0] * 11
        self.update_mouth_listbox()

    def update_mouth_listbox(self):
        """Cập nhật danh sách trạng thái miệng trong Listbox."""
        self.mouth_state_listbox.delete(0, tk.END)
        for state in self.mouth_states:
            self.mouth_state_listbox.insert(tk.END, state)

    def save_eye_state(self):
        """Lưu trạng thái mắt hiện tại và giữ lại selection."""
        selection = self.eye_state_listbox.curselection()
        if not selection:
            selection = (0,)
        state_name = self.eye_state_listbox.get(selection[0])

        snl = self.snl_calculator.calculate_snl_2()
        if len(snl) != 10:
            messagebox.showerror("Error", "Eye SNL must have exactly 10 elements.")
            return
        self.eye_states[state_name] = snl
        self.write_setup_file("assets_group/h/setup_eye.h", self.eye_states)
        self.save_control_points(state_name, is_eye=True)
        self.load_eye_states()
        messagebox.showinfo("Success", f"Eye state '{state_name}' saved successfully.")

        # 🔥 Sau khi load lại, chọn lại trạng thái
        if state_name in self.eye_states:
            index = list(self.eye_states.keys()).index(state_name)
            self.eye_state_listbox.selection_clear(0, tk.END)
            self.eye_state_listbox.selection_set(index)
            self.eye_state_listbox.activate(index)

    def save_mouth_state(self):
        selection = self.mouth_state_listbox.curselection()
        if not selection:
            selection = (0,)
        state_name = self.mouth_state_listbox.get(selection[0])

        snl = list(self.snl_calculator.calculate_snl())
        if len(snl) != 11:
            messagebox.showerror("Error", "Mouth SNL must have exactly 11 elements.")
            return

        self.mouth_states[state_name] = snl

        # ✅ Lưu thêm 2 mép trái/phải vào file
        self.mouth_states[state_name + "_corners"] = {
            "Left Lip Corner": self.face_drawer.control_points["Left Lip Corner"][:],
            "Right Lip Corner": self.face_drawer.control_points["Right Lip Corner"][:]
        }

        self.write_setup_file("assets_group/h/setup_mouth.h", self.mouth_states)
        self.save_control_points(state_name, is_eye=False)

        self.load_control_points_from_file(state_name, is_eye=False)
        self.snl_calculator.apply_snl_to_points(self.mouth_states[state_name],
                                                self.face_drawer.control_points,
                                                self.original_points)

        # ✅ Phục hồi lại tọa độ mép trái/phải để không bị nhích
        corner_data = self.mouth_states.get(state_name + "_corners", {})
        for name in ["Left Lip Corner", "Right Lip Corner"]:
            if name in corner_data:
                self.face_drawer.control_points[name] = corner_data[name][:]

        self.face_drawer.draw_face()
        self.update_mouth_label()

        messagebox.showinfo("Success", f"Mouth state '{state_name}' saved successfully.")

        if state_name in self.mouth_states:
            index = list(self.mouth_states.keys()).index(state_name)
            self.mouth_state_listbox.selection_clear(0, tk.END)
            self.mouth_state_listbox.selection_set(index)
            self.mouth_state_listbox.activate(index)

    def update_eye_label(self):
        """Cập nhật nhãn eye_label và gửi dữ liệu qua Arduino."""
        snl = self.snl_calculator.calculate_snl_2()  # Lấy chuỗi trạng thái mắt
        self.eye_label.config(text=f"E_{','.join(map(str, snl))}")  # Cập nhật nhãn
        # Gửi dữ liệu qua Arduino
        if self.arduino_update_callback:
            self.arduino_update_callback(self.eye_label["text"])  # Truyền dữ liệu qua callback

    def update_mouth_label(self):
        """Cập nhật nhãn mouth_label và gửi dữ liệu qua Arduino."""
        snl = list(self.snl_calculator.calculate_snl())
        snl_11 = snl[:11]  # chỉ lấy 11 giá trị đầu
        # ⚠️ Thêm dòng hoán đổi ở đây
        self.mouth_label.config(text=f"M_{','.join(map(str, snl_11))}")
        if self.arduino_update_callback:
            self.arduino_update_callback(f"M_{','.join(map(str, snl_11))}")

    def update_eye_state_from_listbox(self, event):
        self.eye_states = self.read_eye_file()  # 🔥 thêm dòng này
        selection = self.eye_state_listbox.curselection()
        if not selection:
            return
        state_name = self.eye_state_listbox.get(selection[0])
        snl = self.eye_states.get(state_name, [0] * 10)

        self.eye_label.config(text=f"E_{','.join(map(str, snl))}")
        if self.arduino_update_callback:
            self.arduino_update_callback(f"E_{','.join(map(str, snl))}")
        self.snl_calculator.apply_snl_to_points(snl, self.face_drawer.control_points, self.original_points)
        self.face_drawer.draw_face()
        # ✅ Load lại mapping ảnh từ file json
        self.app.load_image_mappings()

        # ✅ Hiển thị ảnh nếu có trong eye_images
        img_path = os.path.join("assets_group/png/eye_images", f"{state_name}.png")
        if os.path.exists(img_path):
            img = Image.open(img_path)
            img = img.resize((500, 500), Image.LANCZOS)
            if hasattr(self.app, 'real_image_canvas'):
                self.app.real_image_canvas.delete("all")
            try:
                self.app.robot_real_photo = ImageTk.PhotoImage(img)
                self.app.real_image_canvas.create_image(0, 0, anchor="nw", image=self.app.robot_real_photo)
            except:
                pass

        else:
            if hasattr(self.app, 'real_image_canvas'):
                self.app.real_image_canvas.delete("all")

    def update_mouth_state_from_listbox(self, event):
        self.mouth_states = self.read_mouth_file()  # 🔥 Load lại từ file để đảm bảo đúng
        selection = self.mouth_state_listbox.curselection()
        if not selection:
            return
        state_name = self.mouth_state_listbox.get(selection[0])
        self.selected_mouth_state = state_name  # 🔥 Đặt lại state hiện tại
        self.load_control_points_from_file(state_name, is_eye=False)  # ⬅ phải load trước

        snl = self.mouth_states.get(state_name, [0] * 11)
        # ✅ Đồng bộ lại dx, dy cho 2 mép trái/phải
        dx_left = snl[8]
        dy_left = snl[7]
        dx_right = snl[10]
        dy_right = snl[9]
        self.snl_calculator.set_left_corner(dx_left, dy_left)
        self.snl_calculator.set_right_corner(dx_right, dy_right)

        # không cần if – các file setup_mouth.h đã chỉ lưu 11 phần tử

        self.snl_calculator.apply_snl_to_points(snl, self.face_drawer.control_points, self.original_points)

        self.face_drawer.draw_face()
        snl_11 = snl[:11]
        self.mouth_label.config(text=f"M_{','.join(map(str, snl_11))}")
        if self.arduino_update_callback:
            self.arduino_update_callback(f"M_{','.join(map(str, snl_11))}")
        # Nếu bật đối xứng, ép lại mép phải = đối xứng từ mép trái
        if self.app.symmetry_var.get():
            left = self.face_drawer.control_points["Left Lip Corner"]
            canvas_width = self.app.canvas.winfo_width()  # Lấy chiều rộng canvas
            center_x = canvas_width // 2
            mirrored_x = 2 * center_x - left[0]
            self.face_drawer.control_points["Right Lip Corner"] = [mirrored_x, left[1]]
            self.face_drawer.draw_face()

        # ✅ Load lại mapping ảnh từ file json
        self.app.load_image_mappings()
        # ✅ THÊM DÒNG NÀY
        self.load_control_points_from_file(state_name, is_eye=False)

        # ✅ Hiển thị ảnh nếu có trong mouth_images
        img_path = os.path.join("assets_group/png/mouth_images", f"{state_name}.png")
        if os.path.exists(img_path):
            img = Image.open(img_path)
            img = img.resize((500, 500), Image.LANCZOS)
            if hasattr(self.app, 'real_image_canvas'):
                self.app.real_image_canvas.delete("all")
            try:
                self.app.robot_real_photo = ImageTk.PhotoImage(img)
                self.app.real_image_canvas.create_image(0, 0, anchor="nw", image=self.app.robot_real_photo)
            except:
                pass

        else:
            if hasattr(self.app, 'real_image_canvas'):
                self.app.real_image_canvas.delete("all")

    def save_control_points(self, state_name, is_eye=True):
        """Lưu toàn bộ control_points hiện tại vào file JSON."""
        filename = f"data/points/{'eye' if is_eye else 'mouth'}_{state_name}_points.json"
        with open(filename, "w") as f:
            json.dump(self.face_drawer.control_points, f, indent=2)

    def load_control_points_from_file(self, state_name, is_eye=True):
        """Load control points từ file JSON ứng với state_name."""
        filename = f"data/points/{'eye' if is_eye else 'mouth'}_{state_name}_points.json"
        if os.path.exists(filename):
            with open(filename, "r") as f:
                control_data = json.load(f)
                for key in self.face_drawer.control_points:
                    if key in control_data:
                        self.face_drawer.control_points[key] = control_data[key]

    def apply_mouth_state_to_ui(self, state_name):
        snl = self.mouth_states.get(state_name, [0] * 11)
        self.snl_calculator.set_snl(snl)
        self.snl_calculator.apply_snl_to_points(snl, self.face_drawer.control_points, self.original_points)
        self.face_drawer.draw_face()
        self.update_mouth_label()

    def apply_eye_state_to_ui(self, state_name):
        snl = self.eye_states.get(state_name, [0] * 10)
        self.snl_calculator.set_snl(snl)
        self.snl_calculator.apply_snl_to_points(snl, self.face_drawer.control_points, self.original_points)
        self.face_drawer.draw_face()
        self.update_eye_label()


