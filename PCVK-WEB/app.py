"""Aplikasi web Flask sederhana untuk deteksi facial palsy."""

import os
import pickle
import tempfile
import time
import traceback

import joblib
import numpy as np
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

from pipeline import DLIB_AVAILABLE, KEEP_51, ekstrak_29_fitur, process_image

if DLIB_AVAILABLE:
    import dlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")
PREDICTOR_PATH = os.path.join(MODELS_DIR, "shape_predictor_68_face_landmarks.dat")
MLP_MODEL_PATH = os.path.join(MODELS_DIR, "mlp_facial_palsy.pkl")

app = Flask(__name__)
CORS(app)

detector = dlib.get_frontal_face_detector() if DLIB_AVAILABLE else None
predictor = (
    dlib.shape_predictor(PREDICTOR_PATH)
    if DLIB_AVAILABLE and os.path.exists(PREDICTOR_PATH)
    else None
)


def load_mlp_model(path):
    """Muat model MLP dari file .pkl (mendukung joblib maupun pickle)."""
    if not os.path.exists(path):
        return None
    try:
        return joblib.load(path)
    except Exception:
        with open(path, "rb") as f:
            return pickle.load(f)


mlp_model = load_mlp_model(MLP_MODEL_PATH)


def get_system_status():
    """Kembalikan status kesiapan komponen deteksi."""
    return {
        "dlib_installed": DLIB_AVAILABLE,
        "predictor_found": os.path.exists(PREDICTOR_PATH),
        "mlp_model_found": os.path.exists(MLP_MODEL_PATH),
        "ready": bool(DLIB_AVAILABLE and predictor is not None and mlp_model is not None),
    }


def predict_single_image(image_path):
    """Jalankan pipeline deteksi facial palsy pada satu gambar."""
    start_time = time.time()

    status = get_system_status()
    if not status["ready"]:
        missing = []
        if not status["dlib_installed"]:
            missing.append("library dlib belum terpasang")
        if not status["predictor_found"]:
            missing.append("models/shape_predictor_68_face_landmarks.dat tidak ditemukan")
        if not status["mlp_model_found"]:
            missing.append("models/mlp_facial_palsy.pkl tidak ditemukan")
        return {
            "status": "error",
            "jumlah_wajah_terdeteksi": 0,
            "error_message": "Sistem belum siap: " + ", ".join(missing) + ".",
        }

    v = process_image(image_path, detector, predictor)
    if v is None:
        return {
            "status": "error",
            "jumlah_wajah_terdeteksi": 0,
            "error_message": "Wajah tidak terdeteksi, pastikan pencahayaan cukup dan wajah menghadap kamera.",
        }

    pts = {i: np.array([v[2 * j], v[2 * j + 1]]) for j, i in enumerate(KEEP_51)}
    fitur = ekstrak_29_fitur(pts)

    hasil_pred = int(mlp_model.predict([fitur])[0])
    confidence = None
    if hasattr(mlp_model, "predict_proba"):
        proba = mlp_model.predict_proba([fitur])[0]
        confidence = round(float(np.max(proba)) * 100.0, 2)

    return {
        "status": "success",
        "waktu_eksekusi_ms": int((time.time() - start_time) * 1000),
        "hasil_klasifikasi": hasil_pred,
        "label_teks": "Unhealthy / Paralisis" if hasil_pred == 1 else "Healthy / Normal",
        "confidence": confidence,
        "jumlah_wajah_terdeteksi": 1,
        "error_message": None,
    }


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/health", methods=["GET"])
def health():
    return jsonify(get_system_status())


@app.route("/predict", methods=["POST"])
def predict():
    tmp_path = None
    try:
        if "image" not in request.files:
            return jsonify({"status": "error", "error_message": "Key 'image' tidak ditemukan"}), 400

        file = request.files["image"]
        if not file.filename:
            return jsonify({"status": "error", "error_message": "File gambar kosong"}), 400

        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
            tmp_path = tmp.name
            file.save(tmp_path)

        result = predict_single_image(tmp_path)
        return jsonify(result)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "error_message": f"Backend error: {str(e)}"}), 500
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


if __name__ == "__main__":
    os.makedirs(MODELS_DIR, exist_ok=True)
    app.run(host="127.0.0.1", port=5000, debug=True)
