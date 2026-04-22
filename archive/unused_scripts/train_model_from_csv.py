import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.metrics import classification_report
import joblib
import os


# Bước 1: Đọc dữ liệu CSV
csv_path = "data/datasets/healthy_vs_laryngeal_disorder_classification.csv"
df = pd.read_csv(csv_path)

# Bước 2: Tách dữ liệu đặc trưng và nhãn
X = df.drop(["idx", "Diagnosis"], axis=1)
y = df["Diagnosis"]

# Bước 3: Chia dữ liệu train/test
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Bước 4: Huấn luyện mô hình SVM
model = SVC(kernel="linear")
model.fit(X_train, y_train)

# Bước 5: Kiểm tra hiệu quả
y_pred = model.predict(X_test)
print("\n🔍 Đánh giá mô hình:")
print(classification_report(y_test, y_pred))

# Bước 6: Lưu mô hình vào thư mục models
os.makedirs("ml/models", exist_ok=True)
joblib.dump(model, "ml/models/voice_disorder_model.pkl")
print("\n✅ Mô hình đã được lưu tại ml/models/voice_disorder_model.pkl")

print("Kiểu model sau huấn luyện:", type(model))
