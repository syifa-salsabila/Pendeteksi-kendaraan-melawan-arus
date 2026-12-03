import cv2
import numpy as np
from ultralytics import YOLO
from konfigurasi import MODEL_PATH, CONFIDENCE, KELAS_KENDARAAN, TRACKER, ROI_JALAN_RASIO


class DeteksiKendaraan:
    # Menyiapkan dan memuat model YOLO sesuai path konfigurasi saat objek DeteksiKendaraan dibuat.
    def __init__(self):
        # Muat model deteksi objek dari file bobot yang sudah diatur di konfigurasi
        self.model = YOLO(MODEL_PATH)

    # Mengubah titik area jalan (ROI) yang masih berupa rasio jadi bentuk poligon piksel sesuai ukuran frame.
    def buat_poligon_roi(self, frame):
        # Ambil tinggi dan lebar gambar (frame) saat ini
        tinggi, lebar = frame.shape[:2]
        # Kalikan tiap titik rasio (0.0 - 1.0) dengan ukuran frame agar jadi koordinat piksel
        titik = [
            (int(x * lebar), int(y * tinggi))
            for x, y in ROI_JALAN_RASIO
        ]
        # Kembalikan dalam bentuk array integer untuk dipakai pengecekan posisi poligon OpenCV
        return np.array(titik, dtype=np.int32)

    # Mendeteksi dan melacak kendaraan di dalam frame, lalu menyaring hanya kendaraan yang berada di area jalan (ROI).
    def deteksi(self, frame):
        # Siapkan area poligon jalan dari frame saat ini
        poligon_roi = self.buat_poligon_roi(frame)

        # Jalankan deteksi sekaligus pelacakan ID (persist=True agar ID objek tetap terjaga antar-frame)
        hasil_list = self.model.track(
            frame,
            persist=True,
            conf=CONFIDENCE,
            tracker=TRACKER,
            verbose=False
        )

        kendaraan_terdeteksi = []

        for hasil in hasil_list:
            # Lewati kalau tidak ada kotak deteksi sama sekali pada hasil ini
            if hasil.boxes is None or len(hasil.boxes) == 0:
                continue

            # Ambil koordinat kotak (x1, y1, x2, y2) dan ID kelas objek
            boxes = hasil.boxes.xyxy.cpu().numpy()
            kelas_ids = hasil.boxes.cls.int().cpu().tolist()

            # Ambil ID pelacakan tiap objek jika tersedia; kalau belum ada, isi dengan -1
            if hasil.boxes.id is not None:
                ids = hasil.boxes.id.int().cpu().tolist()
            else:
                ids = [-1] * len(boxes)

            for box, obj_id, kelas_id in zip(boxes, ids, kelas_ids):
                # Saring hanya kelas yang termasuk daftar kendaraan di konfigurasi
                if KELAS_KENDARAAN and kelas_id not in KELAS_KENDARAAN:
                    continue

                # Bulatkan koordinat kotak dan hitung titik tengah objek (cx, cy)
                x1, y1, x2, y2 = map(int, box)
                cx = int((x1 + x2) / 2)
                cy = int((y1 + y2) / 2)

                # Abaikan objek yang berada di luar area jalan (seperti rumah di sawah)
                di_dalam_jalan = cv2.pointPolygonTest(poligon_roi, (cx, cy), False)
                if di_dalam_jalan < 0:
                    continue

                # Ambil nama kelas (misalnya car, motorcycle, bus, truck)
                nama_kelas = self.model.names.get(kelas_id, str(kelas_id))

                # Simpan data kendaraan yang lolos filter ke daftar hasil
                kendaraan_terdeteksi.append({
                    "id": obj_id,
                    "kelas": nama_kelas,
                    "box": (x1, y1, x2, y2),
                    "posisi": (cx, cy)
                })

        return kendaraan_terdeteksi