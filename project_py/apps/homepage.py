import tkinter as tk
from PIL import Image, ImageTk
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
os.chdir(PROJECT_ROOT)

class HomePage:
    def __init__(self, root):
        self.root = root
        self.root.title("TalkieVBot - Home")

        # Load hình nền
        self.background_image = Image.open("assets_group/png/Set up.png")
        self.background_image = self.background_image.resize((1200, 900), Image.LANCZOS)  # Resize xuống cho vừa
        self.bg_width, self.bg_height = self.background_image.size
        self.background_photo = ImageTk.PhotoImage(self.background_image)

        # Set kích thước cửa sổ đúng bằng ảnh
        self.root.geometry(f"{self.bg_width}x{self.bg_height}")
        self.root.resizable(False, False)

        # Canvas để vẽ hình nền
        self.canvas = tk.Canvas(self.root, width=self.bg_width, height=self.bg_height)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.create_image(0, 0, image=self.background_photo, anchor="nw")

        # Thêm các nút
        self.create_buttons()

    def create_buttons(self):
        # Tạo các nút trên canvas
        button_font = ("Arial", 16, "bold")

        # Vùng nút Study
        self.study_area = self.canvas.create_rectangle(180, 490, 400, 550, outline="", fill="", tags="study")
        self.canvas.tag_bind("study", "<Button-1>", lambda e: self.open_study())

        # Vùng nút Set up
        self.setup_area = self.canvas.create_rectangle(150, 570, 430, 640, outline="", fill="", tags="setup")
        self.canvas.tag_bind("setup", "<Button-1>", lambda e: self.open_setup())

        # Vùng nút Entertainment
        self.entertainment_area = self.canvas.create_rectangle(100, 660, 490, 730, outline="", fill="",
                                                               tags="entertainment")
        self.canvas.tag_bind("entertainment", "<Button-1>", lambda e: self.open_entertainment())

        # Vùng nút Close
        self.close_area = self.canvas.create_rectangle(150, 750, 440, 820, outline="", fill="", tags="close")
        self.canvas.tag_bind("close", "<Button-1>", lambda e: self.close_app())

    def open_study(self):
        self.root.destroy()
        os.system(f'"{sys.executable}" "project_py/apps/Com_app.py"')

    def open_setup(self):
        self.root.destroy()
        os.system(f'"{sys.executable}" "project_py/apps/Setup_app.py"')

    def open_entertainment(self):
        self.root.destroy()
        os.system(f'"{sys.executable}" "project_py/apps/Ent_app.py"')

    def close_app(self):
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = HomePage(root)
    root.mainloop()
