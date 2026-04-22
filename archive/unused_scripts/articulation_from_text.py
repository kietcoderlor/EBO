import pyttsx3
import soundfile as sf
import librosa
import numpy as np
import torch
import steps
import os

def simulate_pronunciation_and_check_articulation(text, expected_class="velar", competing_class="alveolar"):
    # 1. Dùng TTS để tạo file âm thanh từ text
    engine = pyttsx3.init()
    engine.save_to_file(text, "temp_tts.wav")
    engine.runAndWait()

    # 2. Trích MFCC từ file .wav
    y, sr = librosa.load("temp_tts.wav", sr=16000)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
    mfcc = mfcc.T
    mfcc_vector = mfcc.flatten()[:660]
    if mfcc_vector.shape[0] < 660:
        mfcc_vector = np.pad(mfcc_vector, (0, 660 - mfcc_vector.shape[0]))
    mfcc_tensor = torch.tensor(np.expand_dims(mfcc_vector, axis=0), dtype=torch.float32)

    # 3. Tạo ultrasound giả
    ultrasound_placeholder = torch.zeros((1, 10, 36, 47))

    # 4. Dự đoán
    model_dir = "articulation_model/model"
    result = steps.forward_pass(model_dir, mfcc_tensor, ultrasound_placeholder)
    decision = steps.score_sample(result, expected_class, competing_class, threshold=0.0)

    return decision
