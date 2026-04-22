import librosa
import numpy as np

def extract_features(path, sr=16000):
    """
    Trích xuất đặc trưng MFCC và năng lượng trung bình từ audio.
    Trả về: numpy array có 14 phần tử.
    """
    try:
        y, sr = librosa.load(path, sr=sr)

        # Trích xuất 13 MFCC
        mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
        mfccs_mean = np.mean(mfccs.T, axis=0)

        # Thêm năng lượng (rms)
        rms = librosa.feature.rms(y=y)[0]
        energy = np.mean(rms)

        features = np.concatenate([mfccs_mean, [energy]])
        return features

    except Exception as e:
        print(f"[Feature Extractor] Lỗi khi xử lý file {path}: {e}")
        return None
