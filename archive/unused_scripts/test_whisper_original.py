import sounddevice as sd
import numpy as np
import whisper
import soundfile as sf
import threading

sample_rate = 16000
recording = []
is_recording = False

def callback(indata, frames, time, status):
    if is_recording:
        recording.append(indata.copy())

def record_audio():
    global is_recording
    with sd.InputStream(samplerate=sample_rate, channels=1, dtype='float32', callback=callback):
        print("Ghi âm... Bấm Enter để dừng.")
        input()
        is_recording = False

print("Bấm Enter để bắt đầu ghi âm...")
input()

# Bắt đầu ghi âm
is_recording = True
record_thread = threading.Thread(target=record_audio)
record_thread.start()

# Đợi thread ghi âm kết thúc
record_thread.join()

# Gộp âm thanh và lưu file
audio = np.concatenate(recording, axis=0)
audio = np.squeeze(audio)
sf.write('temp_record.wav', audio, sample_rate)

print("Ghi âm xong, nhận diện bằng Whisper...")

# Load Whisper model
model = whisper.load_model("tiny.en")
audio = whisper.load_audio('temp_record.wav')
audio = whisper.pad_or_trim(audio)
mel = whisper.log_mel_spectrogram(audio).to(model.device)

options = whisper.DecodingOptions(language="en", without_timestamps=True)
result = whisper.decode(model, mel, options)

print(f"Kết quả nhận diện: {result.text}")
