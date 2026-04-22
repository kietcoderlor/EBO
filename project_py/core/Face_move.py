class FaceMover:
    def __init__(self, face_drawer):
        self.face_drawer = face_drawer
        self.canvas = face_drawer.canvas  # Lấy canvas từ FaceDrawer
        self.bounds = self.calculate_bounds()


    def calculate_bounds(self):
        """Tính toán giới hạn di chuyển cho từng điểm."""
        bounds = {}
        for name, coords in self.face_drawer.control_points.items():
            if name == "Nose":
                continue
            x, y = coords
            if name in ["Jaw", "Tongue", "Lower Left Lip", "Lower Right Lip", "Upper Left Lip", "Upper Right Lip",
                        "Left Eyebrow", "Right Eyebrow", "Left Eyebrow_end", "Right Eyebrow_end",
                        "Upper Left Eyelid","Upper Right Eyelid","Lower Left Eyelid", "Lower Right Eyelid"]:
                bounds[name] = {
                    "min_x": x,
                    "max_x": x,
                    "min_y": y - 9,
                    "max_y": y + 9,
                    "step": 3
                }
            else:
                bounds[name] = {
                    "min_x": x - 9,
                    "max_x": x + 9,
                    "min_y": y - 9,
                    "max_y": y + 9,
                    "step": 3
                }
        return bounds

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

        # Nếu di chuyển Jaw, cập nhật các điểm liên quan
        if name == "Jaw":
            delta_y = new_y - y

            # Cập nhật tọa độ gốc của Tongue và môi dưới
            self.face_drawer.control_points["Tongue"][1] += delta_y
            self.bounds["Tongue"]["min_y"] = new_y - 45 -9
            self.bounds["Tongue"]["max_y"] = new_y - 45 + 9  # ±9 từ min_y

            self.face_drawer.control_points["Lower Left Lip"][1] += delta_y
            self.bounds["Lower Left Lip"]["min_y"] = new_y - 40 -9
            self.bounds["Lower Left Lip"]["max_y"] = new_y - 40 + 9

            self.face_drawer.control_points["Lower Right Lip"][1] += delta_y
            self.bounds["Lower Right Lip"]["min_y"] = new_y - 40 -9
            self.bounds["Lower Right Lip"]["max_y"] = new_y - 40 + 9

        if name == "Left Pupil":
            # Tính tọa độ mới của con ngươi phải
            new_right_pupil_x = new_x + 140
            new_right_pupil_y = new_y

            # Áp dụng giới hạn (Right Pupil)
            new_right_pupil_x = max(
                self.bounds["Right Pupil"]["min_x"],
                min(new_right_pupil_x, self.bounds["Right Pupil"]["max_x"])
            )
            new_right_pupil_y = max(
                self.bounds["Right Pupil"]["min_y"],
                min(new_right_pupil_y, self.bounds["Right Pupil"]["max_y"])
            )

            # Cập nhật tọa độ cho cả hai con ngươi
            self.face_drawer.control_points["Right Pupil"] = [new_right_pupil_x, new_right_pupil_y]
            self.face_drawer.control_points["Left Pupil"] = [new_right_pupil_x - 140, new_right_pupil_y]

        elif name == "Right Pupil":
            # Tính tọa độ mới của con ngươi trái
            new_left_pupil_x = new_x - 140
            new_left_pupil_y = new_y

            # Áp dụng giới hạn (Left Pupil)
            new_left_pupil_x = max(
                self.bounds["Left Pupil"]["min_x"],
                min(new_left_pupil_x, self.bounds["Left Pupil"]["max_x"])
            )
            new_left_pupil_y = max(
                self.bounds["Left Pupil"]["min_y"],
                min(new_left_pupil_y, self.bounds["Left Pupil"]["max_y"])
            )

            # Cập nhật tọa độ cho cả hai con ngươi
            self.face_drawer.control_points["Left Pupil"] = [new_left_pupil_x, new_left_pupil_y]
            self.face_drawer.control_points["Right Pupil"] = [new_left_pupil_x + 140, new_left_pupil_y]


        # Nếu chế độ đối xứng được bật, cập nhật điểm đối xứng
        if self.face_drawer.is_symmetric:
            self.face_drawer.update_symmetric_points(name, new_x, new_y)

        # Vẽ lại khuôn mặt với các điểm được cập nhật
        self.face_drawer.draw_face()
        self.face_drawer.select_point(name, new_x, new_y)
        # Cập nhật original_points nếu có
        if hasattr(self.face_drawer, 'original_points'):
            self.face_drawer.original_points[name] = [new_x, new_y]

