import tkinter as tk

class FaceDrawer:
    def __init__(self, canvas, control_points, app=None):  # thêm app
        self.canvas = canvas
        self.control_points = control_points
        self.app = app
        self.tags = {
            "nose": "nose",
            "eyebrow": "eyebrow",
            "eyelid": "eyelid",
            "teeth": "teeth",
            "lips": "lips",
            "mouth": "mouth",
            "cover": "cover",
            "tongue": "tongue"
        }
        self.show_teeth = True
        self.canvas_items = {}
        self.is_symmetric = False  # Chế độ đối xứng mặc định tắt
        self.selected_point = None
        self.selected_oval = None
        self.canvas.bind("<Button-1>", self.on_click)
        self.teeth_center = [
            (self.control_points["Upper Left Lip"][0] + self.control_points["Upper Right Lip"][0]) // 2,
            (self.control_points["Upper Left Lip"][1] + self.control_points["Upper Right Lip"][1]) // 2
        ]
        self.canvas_items = {}

    def offset_control_points(self, dx, dy):
        for name in self.control_points:
            self.control_points[name][0] += dx
            self.control_points[name][1] += dy

    def on_click(self, event):
        """Xử lý khi nhấp chuột vào canvas."""
        click_x, click_y = event.x, event.y

        for name, coords in self.control_points.items():
            x, y = coords
            if abs(click_x - x) <= 10 and abs(click_y - y) <= 10:
                self.select_point(name, x, y)
                return

        self.deselect_point()

    def select_point(self, name, x, y):
        """Làm nổi bật điểm được chọn."""
        self.deselect_point()
        self.canvas.focus_set()

        radius = 12
        self.selected_oval = self.canvas.create_oval(
            x - radius, y - radius, x + radius, y + radius, fill="yellow", outline="black"
        )
        self.selected_point = name
        print(f"Selected point: {name}")

    def deselect_point(self):
        """Bỏ chọn điểm hiện tại."""
        if self.selected_oval:
            self.canvas.delete(self.selected_oval)
        self.selected_oval = None
        self.selected_point = None

    def move_point(self, name, dx, dy):
        """Di chuyển một điểm và xử lý đối xứng nếu cần."""
        if name not in self.control_points:
            return

        # Di chuyển điểm được chọn
        self.control_points[name][0] += dx
        self.control_points[name][1] += dy

        # Nếu bật chế độ đối xứng, di chuyển điểm đối xứng
        if self.is_symmetric:
            symmetric_point = self.get_symmetric_point(name)
            if symmetric_point:
                self.control_points[symmetric_point][0] -= dx
                self.control_points[symmetric_point][1] += dy

        self.update_dynamic_parts()
        self.ensure_layer_order()

    def get_symmetric_point(self, point_name):
        """Trả về tên điểm đối xứng nếu tồn tại."""
        symmetry_map = {
            "Left Lip Corner": "Right Lip Corner",
            "Right Lip Corner": "Left Lip Corner",
            "Upper Left Lip": "Upper Right Lip",
            "Upper Right Lip": "Upper Left Lip",
            "Lower Left Lip": "Lower Right Lip",
            "Lower Right Lip": "Lower Left Lip",
            "Left Eyebrow": "Right Eyebrow",
            "Right Eyebrow": "Left Eyebrow",
            "Left Eyebrow_end": "Right Eyebrow_end",
            "Right Eyebrow_end": "Left Eyebrow_end",
            "Upper Left Eyelid": "Upper Right Eyelid",
            "Upper Right Eyelid": "Upper Left Eyelid",
            "Lower Left Eyelid": "Lower Right Eyelid",
            "Lower Right Eyelid": "Lower Left Eyelid",
        }
        return symmetry_map.get(point_name)

    def update_symmetric_points(self, name, new_x, new_y):
        """Cập nhật điểm đối xứng khi di chuyển một điểm."""
        symmetric_map = {
            "Left Lip Corner": "Right Lip Corner",
            "Right Lip Corner": "Left Lip Corner",
            "Upper Left Lip": "Upper Right Lip",
            "Upper Right Lip": "Upper Left Lip",
            "Lower Left Lip": "Lower Right Lip",
            "Lower Right Lip": "Lower Left Lip",
            "Left Eyebrow": "Right Eyebrow",
            "Right Eyebrow": "Left Eyebrow",
            "Left Eyebrow_end": "Right Eyebrow_end",
            "Right Eyebrow_end": "Left Eyebrow_end",
            "Upper Left Eyelid": "Upper Right Eyelid",
            "Upper Right Eyelid": "Upper Left Eyelid",
            "Lower Left Eyelid": "Lower Right Eyelid",
            "Lower Right Eyelid": "Lower Left Eyelid"
        }

        if name in symmetric_map:
            symmetric_name = symmetric_map[name]
            nose_x = self.control_points["Nose"][0]
            symmetric_x = nose_x * 2 - new_x
            self.control_points[symmetric_name] = [symmetric_x, new_y]

    def draw_eyebrows(self):
        # Vẽ lông mày trái
        left_eyebrow_start = self.control_points["Left Eyebrow"]
        left_eyebrow_end = self.control_points["Left Eyebrow_end"]
        self.canvas.create_line(
            left_eyebrow_start[0], left_eyebrow_start[1],
            left_eyebrow_end[0], left_eyebrow_end[1],
            fill="brown", width=12
        )

        # Vẽ lông mày phải
        right_eyebrow_start = self.control_points["Right Eyebrow"]
        right_eyebrow_end = self.control_points["Right Eyebrow_end"]
        self.canvas.create_line(
            right_eyebrow_start[0], right_eyebrow_start[1],
            right_eyebrow_end[0], right_eyebrow_end[1],
            fill="brown", width=12
        )

    def draw_face(self):

        # Xóa canvas trước khi vẽ lại
        self.canvas.delete("all")
        self.draw_static_eyes()  # Vẽ tròng trắng mắt cố định
        # Vẽ lưỡi
        tongue_center = self.control_points["Tongue"]
        tongue_x, tongue_y = tongue_center[0], tongue_center[1]
        self.canvas.create_oval(
            tongue_x - 30, tongue_y - 9, tongue_x + 30, tongue_y + 16, fill="darkred", outline="darkred",  tags="tongue"
        )
        self.draw_teeth(tag=self.tags["teeth"])
        # Vẽ hàm dưới
        jaw_center = self.control_points["Jaw"]
        jaw_x, jaw_y = jaw_center[0], jaw_center[1]
        self.canvas.create_oval(
            jaw_x - 10, jaw_y - 15, jaw_x + 10, jaw_y + 5, outline="orange"
        )
        # Vẽ lớp che răng dưới
        x1, y1 = self.control_points["Lower Left Lip"]
        x2, y2 = self.control_points["Lower Right Lip"]
        self.canvas.create_line(
            x1 - 100, y1 + 5, x2 + 100, y2 + 5,
            fill="peachpuff", width=30, capstyle=tk.ROUND, tags=self.tags["cover"]
        )

        # Vẽ lớp che răng trên
        x1, y1 = self.control_points["Upper Left Lip"]
        x2, y2 = self.control_points["Upper Right Lip"]
        self.canvas.create_line(
            x1 - 100, y1 - 5, x2 + 100, y2 - 5,
            fill="peachpuff", width=30, capstyle=tk.ROUND, tags=self.tags["cover"]
        )
        self.canvas.tag_raise("cover", "teeth")
        # Vẽ các điểm của miệng
        mouth_points = [
            self.control_points["Left Lip Corner"],
            self.control_points["Upper Left Lip"],
            self.control_points["Upper Right Lip"],
            self.control_points["Right Lip Corner"],
            self.control_points["Lower Right Lip"],
            self.control_points["Lower Left Lip"]
        ]
        for i in range(len(mouth_points)):
            x1, y1 = mouth_points[i]
            x2, y2 = mouth_points[(i + 1) % len(mouth_points)]
            self.canvas.create_line(x1, y1, x2, y2, fill="red", width=20, capstyle=tk.ROUND, smooth=True, splinesteps=36, tags=self.tags["lips"])

        # Vẽ các chấm lớn tại các điểm miệng
        for point in mouth_points:
            x, y = point
            radius = 7.5
            self.canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill="red", outline="red", tags=self.tags["lips"])

        self.canvas.tag_lower("tongue", "teeth")
        self.canvas.tag_lower("teeth", "cover")
        self.canvas.tag_raise("lips", "cover")
        self.draw_eyes()
        self.draw_nose()
        self.draw_eyebrows()

    def draw_eyes(self):
        left_pupil = self.control_points["Left Pupil"]
        right_pupil = self.control_points["Right Pupil"]
        pupil_radius = 20

        # Xóa toàn bộ phần mắt cũ
        self.canvas.delete("eyes")

        # ✅ 1. VẼ CON NGƯƠI TRƯỚC (nằm dưới mí)
        self.canvas.create_oval(
            left_pupil[0] - pupil_radius, left_pupil[1] - pupil_radius,
            left_pupil[0] + pupil_radius, left_pupil[1] + pupil_radius,
            fill="black", outline="black", tags="eyes"
        )
        self.canvas.create_oval(
            right_pupil[0] - pupil_radius, right_pupil[1] - pupil_radius,
            right_pupil[0] + pupil_radius, right_pupil[1] + pupil_radius,
            fill="black", outline="black", tags="eyes"
        )

        # ✅ 2. VẼ MÍ MẮT SAU (đè lên con ngươi)
        upper_left_eyelid = self.control_points["Upper Left Eyelid"]
        lower_left_eyelid = self.control_points["Lower Left Eyelid"]
        upper_right_eyelid = self.control_points["Upper Right Eyelid"]
        lower_right_eyelid = self.control_points["Lower Right Eyelid"]

        self.canvas.create_line(
            upper_left_eyelid[0] - 60, upper_left_eyelid[1],
            upper_left_eyelid[0] + 60, upper_left_eyelid[1],
            fill="peachpuff", width=55, tags="eyes"
        )
        self.canvas.create_line(
            lower_left_eyelid[0] - 60, lower_left_eyelid[1],
            lower_left_eyelid[0] + 60, lower_left_eyelid[1],
            fill="peachpuff", width=55, tags="eyes"
        )
        self.canvas.create_line(
            upper_right_eyelid[0] - 60, upper_right_eyelid[1],
            upper_right_eyelid[0] + 60, upper_right_eyelid[1],
            fill="peachpuff", width=55, tags="eyes"
        )
        self.canvas.create_line(
            lower_right_eyelid[0] - 60, lower_right_eyelid[1],
            lower_right_eyelid[0] + 60, lower_right_eyelid[1],
            fill="peachpuff", width=55, tags="eyes"
        )

    def draw_teeth(self, tag=None, mouth_coords=None):
        teeth = []
        if tag is None:
            tag = self.tags["teeth"]

        if mouth_coords:
            x1, y1, x2, y2 = mouth_coords[1]  # Upper Left Lip → Upper Right Lip
            center_x = (x1 + x3) // 2
            center_y = (y1 + y4) // 2

        else:
            center_x, center_y = self.teeth_center

        upper_teeth_start_x = center_x - 40
        upper_teeth_start_y = center_y + 10
        tooth_width = 10
        tooth_height = 20

        for i in range(8):
            r = self.canvas.create_rectangle(
                upper_teeth_start_x + i * tooth_width, upper_teeth_start_y,
                upper_teeth_start_x + (i + 1) * tooth_width, upper_teeth_start_y - tooth_height,
                fill="white", outline="black",
                tags=[tag]
            )
            teeth.append(r)

        jaw_x, jaw_y = self.control_points["Jaw"]
        lower_teeth_start_x = jaw_x - 40
        lower_teeth_start_y = jaw_y - 50

        for i in range(8):
            r = self.canvas.create_rectangle(
                lower_teeth_start_x + i * tooth_width, lower_teeth_start_y,
                lower_teeth_start_x + (i + 1) * tooth_width, lower_teeth_start_y + tooth_height,
                fill="white", outline="black",
                tags=[tag]
            )
            teeth.append(r)
        return teeth
    def on_click(self, event):
        """Xử lý sự kiện khi nhấp chuột vào canvas."""
        click_x, click_y = event.x, event.y
        self.canvas.focus_set()  # Focus vào canvas khi nhấp chuột

        for name, coords in self.control_points.items():
            x, y = coords
            if abs(click_x - x) <= 10 and abs(click_y - y) <= 10:
                self.select_point(name, x, y)  # Gọi hàm để highlight điểm đã chọn
                return

        # Nếu không nhấn vào điểm nào, hủy chọn
        self.deselect_point()

    def select_point(self, name, x, y):
        """Làm nổi bật điểm được chọn."""
        self.deselect_point()
        self.canvas.focus_set()  # Đảm bảo canvas nhận focus để lắng nghe phím bấm

        radius = 12
        self.selected_oval = self.canvas.create_oval(
            x - radius, y - radius, x + radius, y + radius, fill="yellow", outline="black"
        )
        self.selected_point = name
        # print(f"Selected point: {name}")
        if hasattr(self, "app"):
            self.app.keyboard_mode = "point"

    def deselect_point(self):
        """Bỏ chọn điểm hiện tại."""
        if self.selected_oval:
            self.canvas.delete(self.selected_oval)
        self.selected_oval = None
        self.selected_point = None

    def move_selected(self, dx, dy):
        """Di chuyển điểm được chọn theo hướng dx, dy."""
        if not self.face_drawer.selected_point:
            print("No point selected to move.")
            return

        name = self.face_drawer.selected_point
        x, y = self.face_drawer.control_points[name]
        bounds = self.bounds[name]  # Lấy giới hạn của điểm từ calculate_bounds

        # Tính toán tọa độ mới, áp dụng giới hạn
        new_x = max(bounds["min_x"], min(x + dx, bounds["max_x"]))
        new_y = max(bounds["min_y"], min(y + dy, bounds["max_y"]))

        # Cập nhật vị trí của điểm được chọn
        self.face_drawer.control_points[name] = [new_x, new_y]

        # Cập nhật các điểm liên quan (Jaw, Pupil, v.v.)
        if name == "Jaw":
            delta_y = new_y - y
            self.face_drawer.control_points["Tongue"][1] += delta_y
            self.face_drawer.control_points["Lower Left Lip"][1] += delta_y
            self.face_drawer.control_points["Lower Right Lip"][1] += delta_y

        if name == "Left Pupil":
            distance_x = self.face_drawer.control_points["Right Pupil"][0] - x
            self.face_drawer.control_points["Right Pupil"] = [new_x + distance_x, new_y]
        elif name == "Right Pupil":
            distance_x = x - self.face_drawer.control_points["Left Pupil"][0]
            self.face_drawer.control_points["Left Pupil"] = [new_x - distance_x, new_y]

        if self.face_drawer.is_symmetric:
            self.face_drawer.update_symmetric_points(name, new_x, new_y)

        # Vẽ lại canvas
        self.face_drawer.draw_face()
        self.face_drawer.select_point(name, new_x, new_y)

        # Thông báo cập nhật label (nếu có state_manager)
        if hasattr(self.face_drawer, 'state_manager'):
            self.face_drawer.state_manager.update_eye_label()
            self.face_drawer.state_manager.update_mouth_label()

    def toggle_symmetry(self, enable_symmetry):
        self.is_symmetric = enable_symmetry
        if enable_symmetry and self.selected_point:
            self.apply_symmetry(self.selected_point)  # CHỈ gọi khi bật symmetry
        self.draw_face()

    def apply_symmetry(self, selected_point):
        """Áp dụng đối xứng cho điểm được chọn."""
        if not selected_point:
            print("No point selected for symmetry.")
            return

        symmetric_point = self.get_symmetric_point(selected_point)
        if not symmetric_point:
            print(f"No symmetric point defined for {selected_point}.")
            return

        # Lấy tọa độ điểm được chọn
        selected_x, selected_y = self.control_points[selected_point]

        # Tính toán tọa độ đối xứng
        nose_x = self.control_points["Nose"][0]
        symmetric_x = nose_x * 2 - selected_x

        # Cập nhật tọa độ điểm đối xứng
        self.control_points[symmetric_point] = [symmetric_x, selected_y]

        # Vẽ lại khuôn mặt sau khi áp dụng đối xứng
        self.draw_face()
        print(f"Applied symmetry for {selected_point} -> {symmetric_point}")

    def draw_mouth(self):
        """Chỉ vẽ lại miệng, không ảnh hưởng đến các phần khác (mắt, mày)."""
        self.canvas.delete("mouth")  # 🔧 Xóa toàn bộ phần miệng cũ (thêm dòng này)

        # Lưỡi
        tongue_center = self.control_points["Tongue"]
        tongue_x, tongue_y = tongue_center[0], tongue_center[1]
        self.canvas.create_oval(
            tongue_x - 30, tongue_y - 9, tongue_x + 30, tongue_y + 16,
            fill="darkred", outline="darkred", tags=self.tags["tongue"]
        )

        # Hàm dưới
        jaw_center = self.control_points["Jaw"]
        jaw_x, jaw_y = jaw_center[0], jaw_center[1]
        self.canvas.create_oval(
            jaw_x - 10, jaw_y - 15, jaw_x + 10, jaw_y + 5,
            outline="orange", tags="mouth"
        )
        # Vẽ lớp che răng dưới
        x1, y1 = self.control_points["Lower Left Lip"]
        x2, y2 = self.control_points["Lower Right Lip"]
        self.canvas.create_line(
            x1 - 100, y1 + 5, x2 + 100, y2 + 5,
            fill="orange", width=30, capstyle=tk.ROUND, tags=self.tags["cover"]
        )

        # Vẽ lớp che răng trên
        x1, y1 = self.control_points["Upper Left Lip"]
        x2, y2 = self.control_points["Upper Right Lip"]
        self.canvas.create_line(
            x1 - 100, y1 - 5, x2 + 100, y2 - 5,
            fill="orange", width=30, capstyle=tk.ROUND, tags=self.tags["cover"]
        )
        self.canvas.tag_raise("cover", "teeth")

        # Môi
        mouth_points = [
            self.control_points["Left Lip Corner"],
            self.control_points["Upper Left Lip"],
            self.control_points["Upper Right Lip"],
            self.control_points["Right Lip Corner"],
            self.control_points["Lower Right Lip"],
            self.control_points["Lower Left Lip"]
        ]

        # Các đường cong môi ngoài
        x1, y1 = mouth_points[4]
        x2, y2 = mouth_points[5]
        self.canvas.create_line(x1 - 100, y1 + 12, x2 + 100, y2 + 12, fill="peachpuff", width=24, capstyle=tk.ROUND,
                                tags="mouth")
        x1, y1 = mouth_points[1]
        x2, y2 = mouth_points[2]
        self.canvas.create_line(x1 - 100, y1 - 12, x2 + 100, y2 - 12, fill="peachpuff", width=24, capstyle=tk.ROUND,
                                tags="mouth")

        for i in range(len(mouth_points)):
            x1, y1 = mouth_points[i]
            x2, y2 = mouth_points[(i + 1) % len(mouth_points)]
            self.canvas.create_line(x1, y1, x2, y2, fill="red", width=20, capstyle=tk.ROUND, smooth=True,
                                    splinesteps=36, tags="mouth")

        # Các điểm miệng
        for point in mouth_points:
            x, y = point
            radius = 7.5
            self.canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill="red", outline="red",
                                    tags="mouth")

        # ✅ Đảm bảo che nằm trên răng
        for tooth_id in self.canvas_items.get("teeth", []):
            self.canvas.tag_raise(self.canvas_items["cover_lower"], tooth_id)
            self.canvas.tag_raise(self.canvas_items["cover_upper"], tooth_id)

        # ✅ Và môi đỏ nằm trên che
        self.canvas.tag_raise(self.tags["lips"], self.tags["cover"])

    def draw_nose(self):
        x, y = self.control_points["Nose"]
        w, h = 60, 40
        self.canvas.create_arc(
            x - w // 2, y - h // 2, x + w // 2, y + h // 2,
            start=10, extent=160,
            outline="orange", fill="orange", width=2,
            tags=self.tags["nose"]
        )

    def draw_static_eyes(self):
        """
        Vẽ tròng trắng mắt tại vị trí cố định dựa trên mốc sống mũi, để không phụ thuộc vào con ngươi.
        """
        # Lấy tọa độ sống mũi
        nose = self.control_points["Nose"]
        eye_y = nose[1] - 45  # mắt thường nằm cao hơn sống mũi

        # Tọa độ x cách mũi sang trái/phải
        left_eye_x = nose[0] - 70
        right_eye_x = nose[0] + 70
        eye_radius = 50

        # Tròng trắng mắt trái
        self.canvas.create_oval(
            left_eye_x - eye_radius, eye_y - eye_radius,
            left_eye_x + eye_radius, eye_y + eye_radius,
            fill="white", outline="orange"
        )

        # Tròng trắng mắt phải
        self.canvas.create_oval(
            right_eye_x - eye_radius, eye_y - eye_radius,
            right_eye_x + eye_radius, eye_y + eye_radius,
            fill="white", outline="orange"
        )

    def draw_static_parts(self):
        # 1. Vẽ tròng trắng mắt (không động)
        self.draw_static_eyes()

        w, h = 60, 40
        x, y = self.control_points["Nose"]
        nose_id = self.canvas.create_arc(
            x - w // 2, y - h // 2, x + w // 2, y + h // 2,
            start=10, extent=160,
            outline="orange", fill="orange", width=2,
            tags=self.tags["nose"]
        )
        self.canvas_items["nose"] = nose_id
    def init_dynamic_parts(self):
        """
        Khởi tạo (vẽ) các phần động của khuôn mặt 1 lần duy nhất:
        - Lưỡi, hàm dưới, môi, con ngươi, lông mày, mi mắt, răng.
        - Chỉ cần gọi lần đầu, sau đó dùng update_dynamic_parts() để move coords.
        """

        # — Lưỡi (tongue) —
        tongue = self.control_points["Tongue"]
        self.canvas_items["tongue"] = self.canvas.create_oval(
            tongue[0] - 30, tongue[1] - 9,
            tongue[0] + 30, tongue[1] + 16,
            fill="darkred", outline="darkred",
            tags=self.tags["tongue"]
        )

        # — Hàm dưới (jaw) —
        jaw = self.control_points["Jaw"]
        self.canvas_items["jaw"] = self.canvas.create_oval(
            jaw[0] - 10, jaw[1] - 15,
            jaw[0] + 10, jaw[1] + 5,
            outline="orange"
        )

        # — Môi (lips) —
        # — Môi (lips) —
        lips = [
            "Left Lip Corner", "Upper Left Lip", "Upper Right Lip",
            "Right Lip Corner", "Lower Right Lip", "Lower Left Lip"
        ]
        for i in range(len(lips)):
            p1 = self.control_points[lips[i]]
            p2 = self.control_points[lips[(i + 1) % len(lips)]]
            self.canvas_items[f"mouth_line_{i}"] = self.canvas.create_line(
                *p1, *p2,
                fill="red", width=20,
                capstyle=tk.ROUND, smooth=True, splinesteps=36,
                tags=self.tags["lips"]
            )
        self.canvas_items["mouth_main"] = self.canvas_items["mouth_line_0"]
        # — Lớp che răng (che nằm giữa răng và môi) —
        x1, y1 = self.control_points["Lower Left Lip"]
        x2, y2 = self.control_points["Lower Right Lip"]
        # Lớp che da thật
        self.canvas_items["cover_lower"] = self.canvas.create_line(
            x1 - 100, y1 + 5, x2 + 100, y2 + 5,
            fill="peachpuff", width=30, capstyle=tk.ROUND, tags=self.tags["cover"]
        )

        x1, y1 = self.control_points["Upper Left Lip"]
        x2, y2 = self.control_points["Upper Right Lip"]

        # Lớp che da thật
        self.canvas_items["cover_upper"] = self.canvas.create_line(
            x1 - 100, y1 - 5, x2 + 100, y2 - 5,
            fill="peachpuff", width=30, capstyle=tk.ROUND, tags=self.tags["cover"]
        )

        # — Con ngươi (pupils) —
        for side in ["Left", "Right"]:
            pupil = self.control_points[f"{side} Pupil"]
            self.canvas_items[f"pupil_{side.lower()}"] = self.canvas.create_oval(
                pupil[0] - 20, pupil[1] - 20,
                pupil[0] + 20, pupil[1] + 20,
                fill="black", outline="black"
            )

        # — Lông mày (eyebrows) — có tag để dễ tag_raise() lên trước
        le = self.control_points["Left Eyebrow"]
        le_end = self.control_points["Left Eyebrow_end"]
        self.canvas_items["eyebrow_l"] = self.canvas.create_line(
            le[0], le[1], le_end[0], le_end[1],
            fill="brown", width=12,
            tags=self.tags["eyebrow"]
        )
        re = self.control_points["Right Eyebrow"]
        re_end = self.control_points["Right Eyebrow_end"]
        self.canvas_items["eyebrow_r"] = self.canvas.create_line(
            re[0], re[1], re_end[0], re_end[1],
            fill="brown", width=12,
            tags=self.tags["eyebrow"]
        )

        # — Mi mắt (eyelids) — dày để che tròng, có tag riêng
        ule = self.control_points["Upper Left Eyelid"]
        self.canvas_items["eyelid_ul"] = self.canvas.create_line(
            ule[0] - 60, ule[1], ule[0] + 60, ule[1],
            fill="peachpuff", width=55,
            tags=self.tags["eyelid"]
        )
        lle = self.control_points["Lower Left Eyelid"]
        self.canvas_items["eyelid_ll"] = self.canvas.create_line(
            lle[0] - 60, lle[1], lle[0] + 60, lle[1],
            fill="peachpuff", width=55,
            tags=self.tags["eyelid"]
        )
        ure = self.control_points["Upper Right Eyelid"]
        self.canvas_items["eyelid_ur"] = self.canvas.create_line(
            ure[0] - 60, ure[1], ure[0] + 60, ure[1],
            fill="peachpuff", width=55,
            tags=self.tags["eyelid"]
        )
        lre = self.control_points["Lower Right Eyelid"]
        self.canvas_items["eyelid_lr"] = self.canvas.create_line(
            lre[0] - 60, lre[1], lre[0] + 60, lre[1],
            fill="peachpuff", width=55,
            tags=self.tags["eyelid"]
        )
        if self.show_teeth:
            self.canvas_items["teeth"] = self.draw_teeth(tag=self.tags["teeth"])
        # ✅ Đảm bảo lớp che nằm trên từng chiếc răng
        for tooth_id in self.canvas_items["teeth"]:
            self.canvas.tag_raise(self.canvas_items["cover_lower"], tooth_id)
            self.canvas.tag_raise(self.canvas_items["cover_upper"], tooth_id)
        self.ensure_layer_order()

    def update_dynamic_parts(self):
        # 1. Cập nhật lưỡi và hàm
        tongue = self.control_points["Tongue"]
        self.canvas.coords(self.canvas_items["tongue"],
                           tongue[0] - 30, tongue[1] - 9, tongue[0] + 30, tongue[1] + 16)

        jaw = self.control_points["Jaw"]
        self.canvas.coords(self.canvas_items["jaw"],
                           jaw[0] - 10, jaw[1] - 15, jaw[0] + 10, jaw[1] + 5)

        # 2. Cập nhật con ngươi
        for side in ["Left", "Right"]:
            pupil = self.control_points[f"{side} Pupil"]
            self.canvas.coords(self.canvas_items[f"pupil_{side.lower()}"],
                               pupil[0] - 20, pupil[1] - 20, pupil[0] + 20, pupil[1] + 20)

        # 3. Cập nhật lông mày
        le = self.control_points["Left Eyebrow"]
        le_end = self.control_points["Left Eyebrow_end"]
        self.canvas.coords(self.canvas_items["eyebrow_l"],
                           le[0], le[1], le_end[0], le_end[1])
        re = self.control_points["Right Eyebrow"]
        re_end = self.control_points["Right Eyebrow_end"]
        self.canvas.coords(self.canvas_items["eyebrow_r"],
                           re[0], re[1], re_end[0], re_end[1])

        # 4. Cập nhật mi mắt
        ule = self.control_points["Upper Left Eyelid"]
        self.canvas.coords(self.canvas_items["eyelid_ul"],
                           ule[0] - 60, ule[1], ule[0] + 60, ule[1])
        lle = self.control_points["Lower Left Eyelid"]
        self.canvas.coords(self.canvas_items["eyelid_ll"],
                           lle[0] - 60, lle[1], lle[0] + 60, lle[1])
        ure = self.control_points["Upper Right Eyelid"]
        self.canvas.coords(self.canvas_items["eyelid_ur"],
                           ure[0] - 60, ure[1], ure[0] + 60, ure[1])
        lre = self.control_points["Lower Right Eyelid"]
        self.canvas.coords(self.canvas_items["eyelid_lr"],
                           lre[0] - 60, lre[1], lre[0] + 60, lre[1])

        # 6. Cập nhật lớp che răng
        x1, y1 = self.control_points["Lower Left Lip"]
        x2, y2 = self.control_points["Lower Right Lip"]
        self.canvas.coords(self.canvas_items["cover_lower"], x1 - 100, y1 + 5, x2 + 100, y2 + 5)

        x1, y1 = self.control_points["Upper Left Lip"]
        x2, y2 = self.control_points["Upper Right Lip"]
        self.canvas.coords(self.canvas_items["cover_upper"], x1 - 100, y1 - 5, x2 + 100, y2 - 5)

        # 7. Tính tọa độ môi mới để dùng cho vẽ răng
        virtual_mouth_coords = self.compute_virtual_mouth_coords()

        # 8. Xoá & vẽ lại răng (dựa trên môi mới)
        # 8. Xoá & vẽ lại răng dùng teeth_center cố định
        self.canvas.delete(self.tags["teeth"])
        new_teeth_ids = self.draw_teeth(tag=self.tags["teeth"])

        self.canvas_items["teeth"] = new_teeth_ids
        # Tag_lower từng răng mới xuống dưới lớp "cover" và "lips"
        for tooth_id in new_teeth_ids:
            self.canvas.tag_lower(tooth_id, self.tags["cover"])
            self.canvas.tag_lower(tooth_id, self.tags["lips"])
        # Đảm bảo đối xứng mép khi đang bật chế độ đối xứng
        if self.is_symmetric:
            nose_x = self.control_points["Nose"][0]
            left_x, left_y = self.control_points["Left Lip Corner"]
            right_x = 2 * nose_x - left_x
            right_y = left_y
            self.control_points["Right Lip Corner"] = [right_x, right_y]

        # 9. Vẽ lại môi (6 đoạn cong)
        points = [
            "Left Lip Corner", "Upper Left Lip", "Upper Right Lip",
            "Right Lip Corner", "Lower Right Lip", "Lower Left Lip"
        ]
        for i in range(6):
            p1 = self.control_points[points[i]]
            p2 = self.control_points[points[(i + 1) % len(points)]]
            self.canvas.coords(self.canvas_items[f"mouth_line_{i}"], *p1, *p2)

        # 10. Đảm bảo đúng thứ tự lớp
        self.ensure_layer_order()

    def compute_virtual_mouth_coords(self):
        """
        Tính sẵn các đoạn môi trước để dùng vẽ răng (môi giả).
        Trả về danh sách [(x1, y1, x2, y2), ...] cho 6 đoạn môi.
        """
        mouth_points = [
            self.control_points["Left Lip Corner"][:],
            self.control_points["Upper Left Lip"][:],
            self.control_points["Upper Right Lip"][:],
            self.control_points["Right Lip Corner"][:],
            self.control_points["Lower Right Lip"][:],
            self.control_points["Lower Left Lip"][:]
        ]

        coords = []
        for i in range(len(mouth_points)):
            x1, y1 = mouth_points[i]
            x2, y2 = mouth_points[(i + 1) % len(mouth_points)]
            coords.append((x1, y1, x2, y2))
        return coords

    def ensure_layer_order(self):
        self.canvas.tag_lower(self.tags["tongue"])
        self.canvas.tag_raise(self.tags["teeth"], self.tags["tongue"])
        self.canvas.tag_raise(self.tags["cover"], self.tags["teeth"])
        self.canvas.tag_raise(self.tags["lips"], self.tags["cover"])
        self.canvas.tag_raise(self.tags["eyelid"])
        self.canvas.tag_raise(self.tags["nose"])
        self.canvas.tag_raise(self.tags["eyebrow"])
        """Đảm bảo thứ tự lớp: răng < che < môi < mi mắt < mũi < lông mày"""

    def update_eyes(self):
        """Chỉ cập nhật vị trí con ngươi và mí mắt."""
        # Cập nhật con ngươi
        for side in ["Left", "Right"]:
            pupil = self.control_points[f"{side} Pupil"]
            self.canvas.coords(
                self.canvas_items[f"pupil_{side.lower()}"],
                pupil[0] - 20, pupil[1] - 20,
                pupil[0] + 20, pupil[1] + 20
            )

        # Cập nhật mí mắt
        eyelid_points = {
            "eyelid_ul": "Upper Left Eyelid",
            "eyelid_ll": "Lower Left Eyelid",
            "eyelid_ur": "Upper Right Eyelid",
            "eyelid_lr": "Lower Right Eyelid"
        }

        for canvas_id, point_key in eyelid_points.items():
            pt = self.control_points[point_key]
            self.canvas.coords(
                self.canvas_items[canvas_id],
                pt[0] - 60, pt[1], pt[0] + 60, pt[1]
            )

        # Đảm bảo mí đè lên con ngươi
        self.canvas.tag_raise(self.tags["eyelid"])