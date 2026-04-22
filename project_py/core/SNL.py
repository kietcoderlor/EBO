import tkinter as tk
from tkinter import messagebox

class SNLCalculator:
    def __init__(self, control_points, original_points):

        self.control_points = control_points
        self.original_points = original_points
        self.snl_label = None
        self.snl_label_2 = None
        self.left_corner_value = (0, 0)
        self.right_corner_value = (0, 0)

    def calculate_snl(self):
        """Tính chuỗi SNL thứ nhất (miệng)."""
        jaw_current_y = self.control_points["Jaw"][1]
        jaw_original_y = self.original_points["Jaw"][1]
        jaw_offset = jaw_current_y - jaw_original_y

        lower_left_lip_current_y = self.control_points["Lower Left Lip"][1]
        lower_left_lip_original_y = self.original_points["Lower Left Lip"][1]

        lower_right_lip_current_y = self.control_points["Lower Right Lip"][1]
        lower_right_lip_original_y = self.original_points["Lower Right Lip"][1]

        upper_left_lip_current_y = self.control_points["Upper Left Lip"][1]
        upper_left_lip_original_y = self.original_points["Upper Left Lip"][1]

        upper_right_lip_current_y = self.control_points["Upper Right Lip"][1]
        upper_right_lip_original_y = self.original_points["Upper Right Lip"][1]

        tongue_current_y = self.control_points["Tongue"][1]
        tongue_original_y = self.original_points["Tongue"][1]

        left_lip_corner_current = self.control_points["Left Lip Corner"]
        left_lip_corner_original = self.original_points["Left Lip Corner"]

        right_lip_corner_current = self.control_points["Right Lip Corner"]
        right_lip_corner_original = self.original_points["Right Lip Corner"]
        # Tính toán các giá trị
        value_1 = jaw_offset // 3
        value_2 = -value_1
        value_3 = (lower_left_lip_current_y - (jaw_offset + lower_left_lip_original_y)) // 3
        value_4 = (lower_right_lip_current_y - (jaw_offset + lower_right_lip_original_y)) // 3
        value_5 = (upper_left_lip_current_y - upper_left_lip_original_y) // 3
        value_6 = (upper_right_lip_current_y - upper_right_lip_original_y) // 3
        value_7 = (tongue_current_y - (jaw_offset + tongue_original_y)) // 3
        value_8 = max(-3, min(3, self.left_corner_value[1]))
        value_9 = max(-3, min(3, self.left_corner_value[0]))
        value_10 = max(-3, min(3, self.right_corner_value[1]))
        value_11 = max(-3, min(3, self.right_corner_value[0]))

        # Tạo chuỗi SNL
        snl = (value_1, value_2, value_3, value_4, value_5, value_6, value_7, value_8, value_9, value_10, value_11)
        value_3 = max(-3, min(3, value_3))
        value_4 = max(-3, min(3, value_4))

        # Hiển thị SNL trên giao diện nếu có nhãn
        if self.snl_label:
            self.snl_label.config(text=f"Mouth: {snl}")

        return snl

    def calculate_snl_2(self):
        """Tính chuỗi SNL thứ hai (mắt)."""
        left_pupil_current = self.control_points["Left Pupil"]
        left_pupil_original = self.original_points["Left Pupil"]

        upper_left_eyelid_current = self.control_points["Upper Left Eyelid"]
        upper_left_eyelid_original = self.original_points["Upper Left Eyelid"]
        lower_left_eyelid_current = self.control_points["Lower Left Eyelid"]
        lower_left_eyelid_original = self.original_points["Lower Left Eyelid"]

        upper_right_eyelid_current = self.control_points["Upper Right Eyelid"]
        upper_right_eyelid_original = self.original_points["Upper Right Eyelid"]
        lower_right_eyelid_current = self.control_points["Lower Right Eyelid"]
        lower_right_eyelid_original = self.original_points["Lower Right Eyelid"]

        left_eyebrow_current_y = self.control_points["Left Eyebrow"][1]
        left_eyebrow_original_y = self.original_points["Left Eyebrow"][1]
        left_eyebrow_end_current_y = self.control_points["Left Eyebrow_end"][1]
        left_eyebrow_end_original_y = self.original_points["Left Eyebrow_end"][1]

        right_eyebrow_current_y = self.control_points["Right Eyebrow"][1]
        right_eyebrow_original_y = self.original_points["Right Eyebrow"][1]
        right_eyebrow_end_current_y = self.control_points["Right Eyebrow_end"][1]
        right_eyebrow_end_original_y = self.original_points["Right Eyebrow_end"][1]

        # Tính toán các giá trị
        value_1 = (left_pupil_current[1] - left_pupil_original[1]) // 3
        value_2 = (left_pupil_current[0] - left_pupil_original[0]) // 3
        value_3 = (upper_left_eyelid_current[1] - upper_left_eyelid_original[1]) // 3
        value_4 = (upper_right_eyelid_current[1] - upper_right_eyelid_original[1]) // 3
        value_5 = (lower_left_eyelid_current[1] - lower_left_eyelid_original[1]) // 3
        value_6 = (lower_right_eyelid_current[1] - lower_right_eyelid_original[1]) // 3
        value_7 = (left_eyebrow_current_y - left_eyebrow_original_y) // 3
        value_8 = (left_eyebrow_end_current_y - left_eyebrow_end_original_y) // 3
        value_9 = (right_eyebrow_current_y - right_eyebrow_original_y) // 3
        value_10 = (right_eyebrow_end_current_y - right_eyebrow_end_original_y) // 3

        # Tạo chuỗi SNL
        snl_2 = (value_1, value_2, value_3, value_4, value_5, value_6, value_7, value_8, value_9, value_10)

        # Hiển thị SNL trên giao diện nếu có nhãn
        if self.snl_label_2:
            self.snl_label_2.config(text=f"Eyes: {snl_2}")

        return snl_2

    def apply_snl_to_points(self, snl, control_points, original_points):
        #original_points["Jaw"][1] = 350
        """Áp dụng chuỗi SNL vào các điểm tương ứng trên khuôn mặt."""
        if len(snl) == 11:  # SNL 1
            control_points["Jaw"][1] = original_points["Jaw"][1] + snl[0] * 3
            control_points["Lower Left Lip"][1] = control_points["Jaw"][1] - 40 + snl[2] * 3
            control_points["Lower Right Lip"][1] = control_points["Jaw"][1] - 40 + snl[3] * 3
            # ✅ BỔ SUNG: Sử dụng snl[4] và snl[5]
            control_points["Upper Left Lip"][1] = original_points["Upper Left Lip"][1] + snl[4] * 3
            control_points["Upper Right Lip"][1] = original_points["Upper Right Lip"][1] + snl[5] * 3
            control_points["Tongue"][1] = control_points["Jaw"][1] - 45 + snl[6] * 3
            alpha = 2.0

            # Mép trái
            dx_left = snl[8]
            dy_left = snl[7]
            adjust_y_left = -int(dx_left * alpha)
            x_left = original_points["Left Lip Corner"][0] + dx_left
            y_left = original_points["Left Lip Corner"][1] + dy_left + adjust_y_left
            control_points["Left Lip Corner"] = [x_left, y_left]

            # Mép phải
            dx_right = snl[10]
            dy_right = snl[9]
            adjust_y_right = int(dx_right * alpha)
            x_right = original_points["Right Lip Corner"][0] + dx_right  # ✅ Sửa tại đây
            y_right = original_points["Right Lip Corner"][1] + dy_right + adjust_y_right
            control_points["Right Lip Corner"] = [x_right, y_right]

            self.left_corner_value = (dx_left, dy_left)
            self.right_corner_value = (dx_right, dy_right)



        elif len(snl) == 10:  # SNL 2
            # Áp dụng giá trị cho con ngươi
            left_pupil_x = original_points["Left Pupil"][0] + snl[1] * 3
            right_pupil_x = left_pupil_x + 140  # Đảm bảo khoảng cách cố định giữa 2 con ngươi
            left_pupil_y = original_points["Left Pupil"][1] + snl[0] * 3
            right_pupil_y = left_pupil_y

            # Giới hạn tọa độ của con ngươi
            left_pupil_x = max(100, min(left_pupil_x, 300))  # Cập nhật giá trị giới hạn cụ thể
            right_pupil_x = max(240, min(right_pupil_x, 440))  # Cập nhật giá trị giới hạn cụ thể
            left_pupil_y = max(100, min(left_pupil_y, 200))  # Cập nhật giá trị giới hạn cụ thể
            right_pupil_y = max(100, min(right_pupil_y, 200))  # Cập nhật giá trị giới hạn cụ thể

            control_points["Left Pupil"] = [left_pupil_x, left_pupil_y]
            control_points["Right Pupil"] = [right_pupil_x, right_pupil_y]


            # Các giá trị khác cho mắt
            control_points["Upper Left Eyelid"] = [original_points["Upper Left Eyelid"][0] + snl[3] * 3,
                original_points["Upper Left Eyelid"][1] + snl[2] * 3]
            control_points["Lower Left Eyelid"] = [original_points["Lower Left Eyelid"][0] + snl[5] * 3,
                original_points["Lower Left Eyelid"][1] + snl[4] * 3]
            control_points["Upper Right Eyelid"] = [original_points["Upper Right Eyelid"][0] + snl[3] * 3,
                original_points["Upper Right Eyelid"][1] + snl[2] * 3]
            control_points["Lower Right Eyelid"] = [original_points["Lower Right Eyelid"][0] + snl[5] * 3,
                original_points["Lower Right Eyelid"][1] + snl[4] * 3]

            control_points["Left Eyebrow"][1] = original_points["Left Eyebrow"][1] + snl[6] * 3
            control_points["Left Eyebrow_end"][1] = original_points["Left Eyebrow_end"][1] + snl[
                7] * 3
            control_points["Right Eyebrow"][1] = original_points["Right Eyebrow"][1] + snl[8] * 3
            control_points["Right Eyebrow_end"][1] = original_points["Right Eyebrow_end"][1] + snl[
                9] * 3

            # Các giá trị khác cho mí mắt - Chỉ thay đổi Y
            control_points["Upper Left Eyelid"][1] = original_points["Upper Left Eyelid"][1] + snl[2] * 3
            control_points["Lower Left Eyelid"][1] = original_points["Lower Left Eyelid"][1] + snl[4] * 3
            control_points["Upper Right Eyelid"][1] = original_points["Upper Right Eyelid"][1] + snl[3] * 3
            control_points["Lower Right Eyelid"][1] = original_points["Lower Right Eyelid"][1] + snl[5] * 3

            # Đảm bảo X không thay đổi
            control_points["Upper Left Eyelid"][0] = original_points["Upper Left Eyelid"][0]
            control_points["Lower Left Eyelid"][0] = original_points["Lower Left Eyelid"][0]
            control_points["Upper Right Eyelid"][0] = original_points["Upper Right Eyelid"][0]
            control_points["Lower Right Eyelid"][0] = original_points["Lower Right Eyelid"][0]


    def set_label(self, label):        self.snl_label = label

    def set_label_2(self, label):        self.snl_label_2 = label

    def set_left_corner(self, dx, dy):
        self.left_corner_value = (dx, dy)

    def set_right_corner(self, dx, dy):
        self.right_corner_value = (dx, dy)

    def get_snl(self):
        return self.calculate_snl()

    def set_snl(self, snl):
        self.apply_snl_to_points(snl, self.control_points, self.original_points)

    def apply_eye_snl_to_points(self, snl, control_points, original_points):
        """Áp dụng SNL mắt (E_) vào control_points."""
        if len(snl) != 10:
            return
        self.apply_snl_to_points(snl, control_points, original_points)

    def apply_mouth_snl_to_points(self, snl, control_points, original_points):
        """Áp dụng SNL miệng (M_) vào control_points."""
        if len(snl) != 11:
            return
        self.apply_snl_to_points(snl, control_points, original_points)

    def apply_symmetry(self, control_points):
        # Áp dụng đối xứng tay thủ công dựa trên left/right corner
        right_dx, right_dy = self.right_corner_value
        left_dx, left_dy = self.left_corner_value

        # Lấy trung bình để đồng bộ hóa hai bên
        avg_dx = (right_dx - left_dx) / 2
        avg_dy = (right_dy + left_dy) / 2

        # Cập nhật lại giá trị
        self.set_right_corner(avg_dx, avg_dy)
        self.set_left_corner(-avg_dx, avg_dy)

        print("Applied symmetry for Right Lip Corner -> Left Lip Corner")



