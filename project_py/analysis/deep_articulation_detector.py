# deep_articulation_detector.py
import os
from articulation_model import steps
import torch
import librosa

def detect_articulation_from_fileid(base_dir, file_id, timestamp, expected_class, competing_class):
    config = {
        'file_id': file_id,
        'timestamp': timestamp,
        'expected_class': expected_class,
        'competing_class': competing_class,
        'threshold': 0.0,
        'data': os.path.join(base_dir, 'sample_data'),
        'norm': os.path.join(base_dir, 'normalisers'),
        'model': os.path.join(base_dir, 'model'),
    }

    mfccs = steps.read_text_array(config['data'], file_id + '.mfccs')
    ultrasound, params = steps.read_ultrasound_data(config['data'], file_id)
    ultra_mvn = steps.read_text_array(config['norm'], 'ultrasound.mvn.txt')
    audio_mvn = steps.read_text_array(config['norm'], 'audio.mvn.txt')
    speaker_mvn = steps.read_text_array(config['norm'], 'speaker.mvn.txt')

    ultrasound, speaker_mean = steps.preprocess_ultrasound(ultrasound)
    mfcc_sample, ultra_sample = steps.build_sample(mfccs, ultrasound, params, config['timestamp'])

    ultra_sample = steps.normalise_ultrasound(ultra_sample, speaker_mean, ultra_mvn, speaker_mvn)
    mfcc_sample = steps.normalise_mfcc(mfcc_sample, audio_mvn)

    model_scores = steps.forward_pass(config['model'], mfcc_sample, ultra_sample)
    result = steps.score_sample(model_scores, config['expected_class'], config['competing_class'], config['threshold'])

    return result

def detect_articulation_error_from_mfcc():
    from articulation_model import steps

    config = {
        'file_id': '07F-028A',
        'timestamp': 2.83,
        'expected_class': 'velar',
        'competing_class': 'alveolar',
        'threshold': 0.0,
        'data': 'articulation_model/sample_data',
        'norm': 'articulation_model/normalisers',
        'model': 'articulation_model/model',
    }

    mfccs = steps.read_text_array(config['data'], config['file_id'] + '.mfccs')
    ultrasound, params = steps.read_ultrasound_data(config['data'], config['file_id'])
    ultra_mvn = steps.read_text_array(config['norm'], 'ultrasound.mvn.txt')
    audio_mvn = steps.read_text_array(config['norm'], 'audio.mvn.txt')
    speaker_mvn = steps.read_text_array(config['norm'], 'speaker.mvn.txt')

    ultrasound, speaker_mean = steps.preprocess_ultrasound(ultrasound)
    mfcc_sample, ultra_sample = steps.build_sample(mfccs, ultrasound, params, config['timestamp'])

    ultra_sample = steps.normalise_ultrasound(ultra_sample, speaker_mean, ultra_mvn, speaker_mvn)
    mfcc_sample = steps.normalise_mfcc(mfcc_sample, audio_mvn)

    model_scores = steps.forward_pass(config['model'], mfcc_sample, ultra_sample)
    result = steps.score_sample(model_scores, config['expected_class'], config['competing_class'], config['threshold'])

    return result

def detect_articulation_from_wav(wav_path):
    # Load model + cấu hình
    config = {
        'model': 'articulation_model/model',
        'norm': 'articulation_model/normalisers',
        'expected_class': 'velar',
        'competing_class': 'alveolar',
        'threshold': 0.0
    }

    # Trích MFCC từ file .wav
    y, sr = librosa.load(wav_path, sr=16000)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=60)
    mfcc = mfcc.T
    # ⚠️ Kiểm tra xem có đủ frame MFCC không (tối thiểu 282 để reshape thành 16896)
    if mfcc.shape[0] * mfcc.shape[1] < 16896:
        raise ValueError(
            f"❌ MFCC quá ngắn: chỉ có {mfcc.shape[0]} frames × {mfcc.shape[1]} → không thể reshape về 16896. "
            f"Vui lòng ghi âm đoạn dài hơn (~6 giây).")

    # Chuẩn hóa MFCC (nếu cần)
    audio_mvn = steps.read_text_array(config['norm'], 'audio.mvn.txt')
    mfcc = steps.normalise_mfcc(mfcc, audio_mvn)

    # Tạo ảnh ultrasound giả
    ultrasound_placeholder = torch.zeros((1, 10, 24, 51))

    # Chạy mô hình
    model_scores = steps.forward_pass(config['model'], ultrasound_placeholder, mfcc)
    result = steps.score_sample(model_scores, config['expected_class'], config['competing_class'], config['threshold'])

    return result
