import re
from collections import Counter

class Evaluator:
    def __init__(self):
        self.suggestions = {}

    def analyze_file(self, file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                lines = file.readlines()

            existing_suggestions = dict(self.suggestions)  # 👈 lưu lại lỗi cũ
            new_suggestions = {}

            # ✅ Bước 1: Quét lỗi fluency
            for line in lines:
                if line.startswith("Robot:") and "say" in line.lower():
                    match = re.search(r"\bsay(?:ing)?[: ]*'(.+?)'", line, re.IGNORECASE)
                    if match:
                        phrase = match.group(1).strip().lower()
                        if phrase in new_suggestions:
                            new_suggestions[phrase]["count"] += 1
                        else:
                            new_suggestions[phrase] = {"count": 1, "type": "fluency"}

            # ✅ Bước 2: Giảm lỗi nếu user nói đúng lại
            for line in lines:
                if line.startswith("User:"):
                    user_input = line.replace("User:", "").strip().lower()
                    if user_input in new_suggestions:
                        new_suggestions[user_input]["count"] -= 1
                        if new_suggestions[user_input]["count"] <= 0:
                            del new_suggestions[user_input]

            # ✅ Bước 3: Thêm lỗi grammar mới
            for i in range(1, len(lines)):
                line = lines[i]
                if line.startswith("Robot:") and "*" in line and "'" in line:
                    matches = re.findall(r"\*(.+?)\*", line)
                    for grammar_corrected in matches:
                        grammar_key = grammar_corrected.strip().lower()
                        if grammar_key in new_suggestions:
                            new_suggestions[grammar_key]["count"] += 1
                        else:
                            new_suggestions[grammar_key] = {"count": 1, "type": "grammar"}

            # ✅ Ghép với các lỗi cũ không bị ảnh hưởng
            for key, value in existing_suggestions.items():
                if key not in new_suggestions:
                    new_suggestions[key] = value  # giữ lại lỗi cũ không bị ghi đè

            self.suggestions = new_suggestions  # gán lại

        except FileNotFoundError:
            print(f"File {file_path} không tồn tại.")
            self.suggestions = {}

    def evaluate(self, content, correct_phrases=None):
        """
        Phân tích nội dung trong chatbox và trích xuất cụm từ được Robot đề xuất.
        Nếu người dùng trả lời đúng (trong correct_phrases), giảm số lần xuất hiện của câu sai.
        """
        evaluations = {}
        lines = content.split("\n")

        for line in lines:
            if "Robot: " in line and "'" in line:
                # Tìm cụm từ trong dấu nháy đơn '...'
                start_idx = line.find("'") + 1
                end_idx = line.find("'", start_idx)
                phrase = line[start_idx:end_idx].strip().lower()  # Chuẩn hóa cụm từ

                # Cập nhật số lần xuất hiện
                if phrase in evaluations:
                    evaluations[phrase]["count"] += 1
                else:
                    evaluations[phrase] = {"count": 1, "type": "fluency"}

                # Kiểm tra nếu người dùng đã trả lời đúng câu này
                if correct_phrases and phrase in correct_phrases:
                    if phrase in self.suggestions:
                        self.suggestions[phrase]["count"] -= 1
                        if self.suggestions[phrase]["count"] <= 0:
                            del self.suggestions[phrase]
        for line in lines:
            if line.startswith("User:"):
                user_input = line.replace("User:", "").strip().lower()

                # Duyệt từng lỗi đã ghi nhận
                for phrase, data in list(self.suggestions.items()):
                    # Chuẩn hóa để so khớp
                    normalized_phrase = phrase.strip().lower()
                    if data.get("type") == "grammar" and user_input == normalized_phrase:
                        self.suggestions[phrase]["count"] -= 1
                        if self.suggestions[phrase]["count"] <= 0:
                            del self.suggestions[phrase]

        return evaluations

    def display_suggestions(self, parent):
        """
        Hiển thị danh sách các gợi ý trong Listbox.
        """
        import tkinter as tk

        suggestion_window = tk.Toplevel(parent)
        suggestion_window.title("Đánh giá nội dung")
        suggestion_window.geometry("300x400")

        tk.Label(suggestion_window, text="Các cụm từ được gợi ý", font=("Arial", 14)).pack(pady=5)

        suggestion_listbox = tk.Listbox(suggestion_window, font=("Arial", 12))
        suggestion_listbox.pack(fill="both", expand=True, padx=10, pady=10)

        for suggestion, count in self.suggestions.items():
            suggestion_listbox.insert(tk.END, f"'{suggestion}' [{count} lần]")
