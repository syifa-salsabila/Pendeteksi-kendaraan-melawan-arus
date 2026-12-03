import os

# Pengaturan Model & Video utama
# Bisa diganti otomatis lewat environment variable saat menjalankan video dari web/skrip lain
MODEL_PATH = os.getenv("MODEL_PATH", "models/yolov8s.pt")  # Lokasi file model YOLOv8 yang dipakai
VIDEO_PATH = os.getenv("ACTIVE_VIDEO_PATH", "dataset/video/deteksi 1.mp4")  # Video bawaan jika tidak ada file upload
CONFIDENCE = 0.40  # Batas minimal keyakinan deteksi (0.0 - 1.0); makin tinggi makin ketat, makin kecil makin sensitif
TRACKER = "bytetrack.yaml"  # Algoritma pelacak ID kendaraan antar-frame

# Filter Kelas (COCO: 2=car, 3=motorcycle, 5=bus, 7=truck)
# Hanya objek dengan nomor kelas ini yang dianggap kendaraan dan diproses
KELAS_KENDARAAN = [2, 3, 5, 7]

# Pengaturan Analisis Arus
# Minimal jarak perpindahan (dalam piksel) sebelum kendaraan dicek apakah melawan arah atau normal
AMBANG_JARAK = 20

# Area Jalan (ROI) diperlebar mengikuti tikungan jalan (rumah di sawah tetap diblokir)
# Format tiap titik: (rasio_X, rasio_Y) dengan nilai 0.0 sampai 1.0 dari ukuran layar
# Ingat: X makin besar = makin ke kanan, Y makin besar = makin ke bawah
ROI_JALAN_RASIO = [
    (0.37, 0.32),  # Kiri atas jalan
    (0.48, 0.32),  # Kanan atas jalan
    (0.60, 0.65),  # Kanan tengah tikungan
    (0.55, 1.00),  # Kanan bawah jalan
    (0.15, 1.00),  # Kiri bawah jalan
    (0.35, 0.65),  # Kiri tengah tikungan
]

# Garis marka tengah jalan (diurutkan dari atas ke bawah) dalam bentuk rasio ukuran layar
GARIS_TENGAH_JALAN = [
    (0.42, 0.33),  # Titik marka tengah di ujung atas
    (0.47, 0.65),  # Titik marka tengah di tikungan
    (0.34, 1.00),  # Titik marka tengah di ujung bawah
]

# Folder & file untuk menyimpan bukti atau log jika fitur tersebut dipakai
FOLDER_BUKTI = "bukti_pelanggaran"
FILE_LOG = "log_pelanggaran.csv"