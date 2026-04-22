import joblib
import os
import numpy as np
import pandas as pd

# Load model
model_path = os.path.join("ml", "models", "voice_disorder_model.pkl")
model = joblib.load(model_path)

# Cột đặc trưng giống trong CSV
COLUMNS = ['Jitter', 'Shimmer', 'GNE', 'Irregularity', 'Noise',
           'OverallSeverity', 'mean_F0', 'SD_F0', 'Max_F0', 'Min_F0']

def classify_voice_disorder_from_features(features_dict):
    """
    Nhận vào dict đặc trưng → dự đoán loại rối loạn: healthy / Disphony / Paresis
    """
    df = pd.DataFrame([features_dict], columns=COLUMNS)
    pred = model.predict(df)[0]
    return pred
