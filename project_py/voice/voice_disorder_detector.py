import joblib
import numpy as np
import os

model_path = os.path.join("ml", "models", "voice_disorder_model.pkl")
classifier = joblib.load(model_path)


def predict_voice_disorder(features: dict):
    # Xác định đúng thứ tự các đặc trưng
    feature_order = ['Jitter', 'Shimmer', 'GNE', 'Irregularity', 'Noise',
                     'OverallSeverity', 'mean_F0', 'SD_F0', 'Max_F0', 'Min_F0']
    x = np.array([[features.get(f, 0) for f in feature_order]])

    # Kiểm tra xem object có phải model hợp lệ không
    if hasattr(classifier, "predict"):
        prediction = classifier.predict(x)[0]
        return prediction
    else:
        print("❌ Model loaded is not a classifier. Please check the .pkl file!")
        return "unknown"
