import os
import tkinter as tk
from tkinter import messagebox, simpledialog
import functools
import json

class UserManager:
    def __init__(self):
        self.current_user = None
        self.user_listbox = None

    def initialize_user(self, username, chatbox, chatbox_label, app):
        self.current_user = username
        lines = self.load_user_chat(username)  # Chỉ đọc dữ liệu
        app.render_chat_lines(lines)  # Vẽ UI tại App_giaotiep
        chatbox_label.config(text=f"[{username}]")  # Hiển thị tên user
        app.update_evaluation_listbox()

    def load_user_chat(self, username):
        """Trả về danh sách các dòng chat từ file user."""
        try:
            with open(f"assets_group/txt/{username}.txt", "r", encoding="utf-8") as file:
                lines = file.read().strip().split("\n")
            return lines
        except FileNotFoundError:
            return ["Time: Welcome!", "Robot: Chào mừng bạn đến với TalkieVBot!"]

    def save_user_chat(self, username, chatbox):
        """Lưu nội dung chat của người dùng vào file."""
        chat_lines = []
        for frame in chatbox.winfo_children():
            for label in frame.winfo_children():
                if isinstance(label, tk.Label):
                    bg = label.cget("bg")
                    prefix = "👤:" if bg == "#C23545" else "🤖:"
                    chat_lines.append(f"{prefix} {label.cget('text')}")
        with open(f"assets_group/txt/{username}.txt", "w", encoding="utf-8") as file:
            file.write("\n".join(chat_lines) + "\n")

    def open_user_window(self, chatbox, chatbox_label, app):
        """Mở cửa sổ quản lý người dùng."""
        user_window = tk.Toplevel()
        user_window.title("User Manager")
        user_window.geometry("300x400")
        user_window.resizable(False, False)
        # Danh sách người dùng
        self.user_listbox = tk.Listbox(user_window, height=15)
        self.user_listbox.pack(fill="both", expand=True, padx=10, pady=10)

        # Liệt kê danh sách người dùng
        self.refresh_user_list()

        # Khung chứa nút NEW và DELETE
        button_frame = tk.Frame(user_window)
        button_frame.pack(fill="x", pady=5)

        new_button = tk.Button(
            button_frame,
            text="NEW",
            command=functools.partial(self.add_user, chatbox, chatbox_label, app)
        )

        new_button.pack(side="left", padx=5, pady=5)

        # Nút xóa người dùng
        delete_button = tk.Button(
            button_frame,
            text="DELETE",
            command=functools.partial(self.delete_user, chatbox, chatbox_label, app)
        )

        delete_button.pack(side="left", padx=5, pady=5)

        # Ràng buộc sự kiện Double-Click để chọn người dùng
        self.user_listbox.bind("<Double-1>", lambda event: self.select_user(chatbox, chatbox_label, app))

    def refresh_user_list(self):
        """Cập nhật danh sách người dùng."""
        if self.user_listbox:
            self.user_listbox.delete(0, tk.END)
            for file in os.listdir("assets_group/txt"):
                if file.endswith(".txt"):
                    self.user_listbox.insert(tk.END, file[:-4])  # Loại bỏ đuôi .txt khi hiển thị

    def add_user(self, chatbox, chatbox_label, app):
        """Thêm người dùng mới."""
        new_user = simpledialog.askstring("Người dùng mới", "Nhập tên người dùng:")
        if new_user and new_user.strip():
            new_user = new_user.strip()
            if not os.path.exists(f"assets_group/txt/{new_user}.txt"):
                # ✅ Lưu user hiện tại
                app.save_current_user_chat()

                # Tạo file mới
                with open(f"assets_group/txt/{new_user}.txt", "w", encoding="utf-8") as file:
                    file.write(f"Time: Welcome!\nRobot: Chào mừng {new_user} đến với TalkieVBot!\n")

                self.refresh_user_list()

                # ✅ Chuyển sang user mới
                self.current_user = new_user
                lines = self.load_user_chat(new_user)
                app.render_chat_lines(lines)
                chatbox_label.config(text=f"[{new_user}]")
                app.update_evaluation_listbox()
            else:
                messagebox.showerror("Lỗi", "Tên người dùng đã tồn tại.")

    def delete_user(self, chatbox, chatbox_label, app):
        """Xóa người dùng được chọn."""
        selected_index = self.user_listbox.curselection()
        if not selected_index:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn một người dùng để xóa!")
            return

        selected_user = self.user_listbox.get(selected_index)
        if selected_user == self.current_user:
            messagebox.showerror("Lỗi", "Không thể xóa người dùng hiện tại.")
            return

        confirm = messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn xóa {selected_user}?")
        if confirm:
            os.remove(f"assets_group/txt/{selected_user}.txt")
            self.refresh_user_list()

    def select_user(self, chatbox, chatbox_label, app):
        """Chọn người dùng từ danh sách."""
        selected_index = self.user_listbox.curselection()
        if not selected_index:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn một người dùng!")
            return

        # Lưu nội dung của người dùng hiện tại
        app.save_current_user_chat()

        # Lấy tên người dùng được chọn
        selected_user = self.user_listbox.get(selected_index)
        self.current_user = selected_user  # Cập nhật người dùng hiện tại

        # Đọc nội dung file (không vẽ)
        lines = self.load_user_chat(selected_user)

        # Vẽ bong bóng từ dòng đã đọc
        app.render_chat_lines(lines)

        # Cập nhật nhãn chatbox
        chatbox_label.config(text=f"[{selected_user}]")

        # Load lại suggestions từ file JSON nếu có
        suggestion_path = f"suggestions/{selected_user}_suggestions.json"
        if os.path.exists(suggestion_path):
            try:
                with open(suggestion_path, "r", encoding="utf-8") as f:
                    app.evaluator.suggestions = json.load(f)
            except Exception as e:
                print(f"[Lỗi] Không thể load JSON khi chọn user: {e}")
        else:
            app.evaluator.analyze_file(f"assets_group/txt/{selected_user}.txt")

        # Sau đó cập nhật listbox
        app.update_evaluation_listbox()




