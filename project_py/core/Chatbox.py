
import openai
import tkinter as tk
from tkinter import scrolledtext
import json
import random
import re


class ChatBox:
    def __init__(self, api_key, processor):
        self.api_key = api_key
        openai.api_key = self.api_key
        self.processor = processor


    def quydoi(self, input_text, error_count=1, mode="none"):
        corrected_text = input_text
        # Nếu có dấu * bao quanh cụm lỗi => xử lý như grammar
        grammar_match = re.findall(r"\*(.*?)\*", input_text)
        if grammar_match:
            incorrect = grammar_match[0].strip()
            try:
                corrected_response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are an English teacher. Only correct verb tense errors in the child's sentence. "
                                "Ignore punctuation and capitalization. Reply with only the corrected sentence."
                            )

                        },
                        {"role": "user", "content": incorrect}
                    ],
                    max_tokens=60
                )
                corrected_sentence = corrected_response["choices"][0]["message"]["content"].strip()
                corrected_text = corrected_sentence  # ✅ Thêm dòng này

                encouragement_response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a kind tutor. Give a short encouragement to a child under 15 words. Do NOT use periods or punctuation."
                        },
                        {"role": "user", "content": "The child just received a correction and needs encouragement"}
                    ],
                    max_tokens=30
                )
                encouragement = encouragement_response["choices"][0]["message"]["content"].strip()

                return f"*{corrected_sentence}*\n{encouragement}"  # ✅ Kết thúc sớm ở đây

            except Exception as e:
                return f"Try saying: *{incorrect}* again"

        if corrected_text != input_text:
            tone = (
                "gentle and friendly encouragement"
                if error_count == 1 else
                "mild correction with motivation"
                if error_count <= 3 else
                "firm but supportive correction"
                if error_count <= 6 else
                "confident, motivational guidance for repeated mistakes"
            )

            prompt = (
                f"A child just stuttered. They said: '{input_text}', but the correct phrase is: '{corrected_text}'.\n"
                f"Generate a response in English with {tone}, under 30 words. Help them improve without being harsh."
            )

            try:
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system",
                         "content": "You are a supportive speech therapy robot for children. Always respond in English, even if the input is in another language. Be clear and friendly."}
,                       {"role": "user", "content": prompt}
                    ],
                    max_tokens=60,
                    temperature=0.9
                )
                return response['choices'][0]['message']['content'].strip()
            except Exception as e:
                return f"Say: '{corrected_text}' clearly. You can do it!"

        else:  # Nếu không có thay đổi, gọi OpenAI API
            try:
                # Tải danh sách từ đặc biệt từ file JSON
                with open("data/config/allowed_phrases.json", "r", encoding="utf-8") as f:
                    allowed_phrases = json.load(f)

                # Gửi yêu cầu đến OpenAI API
                # Phát hiện ngôn ngữ đầu vào (đơn giản bằng mã ASCII)
                is_english = all(ord(c) < 128 for c in input_text if c.isalpha())

                if mode == "none":
                    system_prompt = (
                        "You are a caring and cheerful friend. Respond to the child's questions or messages in English. "
                        "Be natural, supportive, and never act like a teacher or therapist. "
                        "Keep your answers short, friendly, and under 25 words."
                    )
                else:
                    system_prompt = (
                        "You are a friendly speech therapist robot for children. "
                        "Always respond in short, simple English under 20 words. "
                        "Gently guide the child to speak clearly. "
                        "Avoid answering off-topic questions."
                    )
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": input_text
                        }
                    ],
                    max_tokens=50
                )

                # Trả về nội dung phản hồi từ OpenAI
                return response['choices'][0]['message']['content'].strip()

            except Exception as e:
                return f"Đã xảy ra lỗi: {e}"
    def fix_grammar(self, input_text):
        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system",
                     "content": "You are a helpful English tutor that corrects grammar mistakes in sentences. Respond only with the corrected sentence."},
                    {"role": "user", "content": input_text}
                ],
                max_tokens=100
            )
            corrected = response["choices"][0]["message"]["content"].strip()
            return corrected
        except Exception as e:
            return f"❌ Lỗi khi sửa ngữ pháp: {e}"
    def start_gui(self):
        """
        Tạo giao diện người dùng với tkinter.
        """

        def send_message():
            user_message = user_input.get("1.0", tk.END).strip()
            if not user_message:
                return
            chat_box.config(state=tk.NORMAL)
            chat_box.insert(tk.END, "Bạn: " + user_message + "\n")
            chat_box.config(state=tk.DISABLED)
            user_input.delete("1.0", tk.END)

            bot_response = self.quydoi(user_message)

            chat_box.config(state=tk.NORMAL)
            chat_box.insert(tk.END, "Robot: " + bot_response + "\n")
            chat_box.config(state=tk.DISABLED)
            chat_box.yview(tk.END)

        # Tạo giao diện tkinter
        root = tk.Tk()
        root.title("Chat Box")

        # Khung chat box
        chat_box = scrolledtext.ScrolledText(root, wrap=tk.WORD, state=tk.DISABLED, height=20, width=50)
        chat_box.pack(pady=10)

        # Khung nhập liệu
        user_input = tk.Text(root, height=3, width=50)
        user_input.pack(pady=5)

        # Nút gửi
        send_button = tk.Button(root, text="Gửi", command=send_message)
        send_button.pack()

        # Bắt đầu vòng lặp giao diện
        root.mainloop()

    def detect_stuttering_only(self, input_text):
        input_text = input_text.lower()
        corrected_text = input_text if mode == "none" else self.processor.fix_stuttering(input_text)
        if corrected_text != input_text:
            return corrected_text
        return None  # không phát hiện lắp

class StutteringProcessor:
    def __init__(self, allowed_phrases):
        """
        Khởi tạo class với danh sách cụm từ đặc biệt không sửa.
        """
        self.allowed_phrases = allowed_phrases
        self.special_word_check = True  # Kích hoạt kiểm tra từ đặc biệt

    def fix_stuttering(self, text):
        """
        Hàm xử lý lặp từ (lắp bắp) dựa trên danh sách các từ đặc biệt.
        """
        lower_text = text.lower()
        words = lower_text.split()
        corrected_words = []
        i = 0

        while i < len(words):
            word = words[i]
            found_phrase = False

            # Kiểm tra cụm từ đặc biệt
            if self.special_word_check:
                for phrase in self.allowed_phrases:
                    phrase_words = phrase.split()
                    if words[i:i + len(phrase_words)] == phrase_words:
                        corrected_words.extend(phrase_words)
                        i += len(phrase_words)
                        found_phrase = True
                        break

            if not found_phrase:
                # Loại bỏ từ lặp
                if not (i > 0 and word == words[i - 1]):
                    corrected_words.append(word)
                i += 1

        corrected_text = ' '.join(corrected_words)
        return corrected_text


# Đọc danh sách từ từ file JSON
with open("data/config/allowed_phrases.json", "r", encoding="utf-8") as file:
    allowed_phrases = json.load(file)

# Khởi tạo StutteringProcessor với danh sách từ đặc biệt
processor = StutteringProcessor(allowed_phrases)


