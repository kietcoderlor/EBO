import serial
import serial.tools.list_ports
import threading
from tkinter import Toplevel, ttk, messagebox

class ArduinoConnection:
    """Handles communication with Arduino."""

    def __init__(self, app=None):
        """
        Truyền vào app (đối tượng GiaotiepApp) để có thể gọi
        hàm toggle_recording() hay bất kỳ hàm nào của GiaotiepApp.
        """
        self.serial_connection = None
        self.is_connected = False
        self.connect_button = None

        # Các biến dùng để lắng nghe dữ liệu
        self.app = app               # Tham chiếu đến GiaotiepApp
        self.read_thread = None      # Luồng đọc dữ liệu
        self.listening = False       # Cờ kiểm soát vòng lặp đọc

    def connect_to_arduino(self, port, connect_button):
        """Kết nối tới Arduino qua cổng COM."""
        try:
            self.serial_connection = serial.Serial(port, 9600, timeout=1)
            self.is_connected = True
            connect_button.config(text="Disconnect")

            # Bắt đầu lắng nghe dữ liệu từ Arduino
            self.start_listening()

        except serial.SerialException as e:
            messagebox.showerror("Error", f"Error connecting to Arduino: {e}")

    def disconnect_from_arduino(self, connect_button):
        """Ngắt kết nối Arduino."""
        if self.serial_connection:
            self.stop_listening()      # Dừng luồng đọc
            self.serial_connection.close()
            self.serial_connection = None
            self.is_connected = False
            connect_button.config(text="Connect")

    def send_data(self, data):
        """Gửi dữ liệu tới Arduino qua Serial."""
        if self.is_connected and self.serial_connection:
            self.serial_connection.write(f"{data}\n".encode('utf-8'))
            print(f"Data sent to Arduino: {data}")
        else:
            print("Arduino not connected. Data not sent!")

    def toggle_connection(self, connect_button, root):
        """Chuyển giữa Connect/Disconnect."""
        self.connect_button = connect_button
        if self.is_connected:
            self.disconnect_from_arduino(connect_button)
        else:
            self.show_port_selector(root)

    def show_port_selector(self, root):
        """Hiển thị cửa sổ chọn cổng COM."""
        popup = Toplevel(root)
        popup.title("Select Port")
        popup.transient(root)
        popup.grab_set()

        port_combobox = ttk.Combobox(popup)
        port_combobox.grid(row=0, column=0, padx=5, pady=5)
        self.update_port_list(port_combobox)

        ok_button = ttk.Button(
            popup,
            text="OK",
            command=lambda: self.select_port(popup, port_combobox)
        )
        ok_button.grid(row=1, column=0, pady=5)

        root.wait_window(popup)

    def update_port_list(self, combobox):
        """Cập nhật danh sách cổng COM vào combobox."""
        ports = [port.device for port in serial.tools.list_ports.comports()]
        combobox['values'] = ports
        if ports:
            combobox.current(0)

    def select_port(self, popup, port_combobox):
        """Xử lý khi người dùng chọn cổng COM."""
        port = port_combobox.get()
        if not port:
            messagebox.showerror("Error", "No serial port selected.")
            return
        self.connect_to_arduino(port, self.connect_button)
        popup.destroy()

    # =========== LẮNG NGHE DỮ LIỆU TỪ ARDUINO ===========
    def start_listening(self):
        """Tạo một thread riêng đọc dữ liệu từ Arduino."""
        if not self.is_connected or not self.serial_connection:
            return

        self.listening = True

        def read_loop():
            """Hàm chạy trong thread để liên tục đọc dữ liệu."""
            while self.listening and self.is_connected:
                if self.serial_connection.in_waiting > 0:
                    line = self.serial_connection.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        self.handle_incoming_data(line)

        self.read_thread = threading.Thread(target=read_loop, daemon=True)
        self.read_thread.start()

    def stop_listening(self):
        """Dừng thread đọc dữ liệu."""
        self.listening = False
        if self.read_thread and self.read_thread.is_alive():
            self.read_thread.join(timeout=1)

    def handle_incoming_data(self, data):
        """Xử lý dữ liệu nhận được từ Arduino."""
        print(f"[Arduino -> PC] Received: {data}")

        # Nếu muốn mỗi khi Arduino gửi "1" -> bật/tắt Record
        if data == "A" and self.app:
            # Gọi toggle_recording của GiaotiepApp.
            # Dùng .after(0, ...) để tránh xung đột luồng với Tkinter.
            self.app.root.after(0, self.app.toggle_recording)
            print("Đã bấm nút")
