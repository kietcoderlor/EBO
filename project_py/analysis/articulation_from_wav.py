# articulation_from_wav.py (ĐÃ SỬA CHO MODEL 660)
import torch
import numpy as np
import librosa
from articulation_model.model import Model  # Đảm bảo model.py nằm trong thư mục articulation_model

def detect_articulation_from_wav(wav_path):
    # 1. Load âm thanh → MFCC
    y, sr = librosa.load(wav_path, sr=16000)
    print(f"⏱ Độ dài âm thanh: {len(y) / sr:.2f} giây, Tổng mẫu: {len(y)}")
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
    mfcc = mfcc.T  # [time, 13]
    print(f"📊 MFCC shape: {mfcc.shape} → Tổng chiều: {mfcc.shape[0] * mfcc.shape[1]}")

    # 2. Cắt hoặc pad MFCC để còn 51 frame
    max_frames = 51
    if mfcc.shape[0] < max_frames:
        mfcc = np.pad(mfcc, ((0, max_frames - mfcc.shape[0]), (0, 0)), mode='constant')
    elif mfcc.shape[0] > max_frames:
        mfcc = mfcc[:max_frames, :]

    # 3. Flatten và reshape về [1, 660]
    mfcc_flat = mfcc.flatten()[:660]
    if mfcc_flat.shape[0] < 660:
        mfcc_flat = np.pad(mfcc_flat, (0, 660 - mfcc_flat.shape[0]), mode='constant')

    mfcc_tensor = torch.tensor(mfcc_flat, dtype=torch.float32).view(1, -1)  # [1, 660]

    # 4. Ultrasound giả
    ultrasound_placeholder = torch.zeros((1, 10, 24, 51), dtype=torch.float32)

    # 5. Load model
    state_dict = torch.load("articulation_model/model/nnet.pt", map_location="cpu")
    model = Model(num_channels=10, audio_dim=660, num_classes=9)
    model.load_state_dict(state_dict)
    model.eval()

    # 6. Forward
    with torch.no_grad():
        scores = model(ultrasound_placeholder, mfcc_tensor)

    # 7. Predict class
    probs = torch.softmax(scores, dim=1).detach().numpy()[0]
    classes = ['alveolar', 'dental', 'labial', 'labiovelar', 'lateral',
               'palatal', 'postalveolar', 'rhotic', 'velar']
    predicted_class = classes[np.argmax(probs)]
    confidence = np.max(probs)

    return predicted_class, round(confidence * 100, 2)
