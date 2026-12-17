# Web Deteksi Facial Palsy

Aplikasi web sederhana berbasis Flask untuk menjalankan deteksi *facial palsy* menggunakan pipeline 51 facial landmark (dlib) + 29 fitur simetri wajah + model MLP (`mlp_facial_palsy.pkl`).

## Struktur Folder

- `app.py` — Server Flask (`GET /`, `GET /health`, `POST /predict`)
- `pipeline.py` — Ekstraksi 51 landmark, *head tilt correction*, dan 29 fitur simetri wajah
- `templates/index.html` — Antarmuka web unggah foto & hasil prediksi
- `models/` — Tempat menyimpan file model:
  - `shape_predictor_68_face_landmarks.dat`
  - `mlp_facial_palsy.pkl`

## Cara Menjalankan

1. Pasang dependensi Python (pastikan `dlib` terpasang):
   ```bash
   pip install -r requirements.txt
   ```
2. Letakkan `shape_predictor_68_face_landmarks.dat` dan `mlp_facial_palsy.pkl` ke dalam folder `models/`.
3. Jalankan server:
   ```bash
   python app.py
   ```
4. Buka browser ke `http://127.0.0.1:5000`.
