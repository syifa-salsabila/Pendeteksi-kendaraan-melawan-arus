import csv
import os
from datetime import datetime
import cv2

from analisis_arus import AnalisisArus
from deteksi_kendaraan import DeteksiKendaraan
from konfigurasi import (
    AMBANG_JARAK,
    FILE_LOG,
    FOLDER_BUKTI,
    VIDEO_PATH,
)
from tracking import PelacakLintasan


# Menyiapkan folder bukti pelanggaran dan membuat file log CSV beserta header kolomnya jika belum ada.
def siapkan_penyimpanan():
    # Buat folder bukti pelanggaran kalau belum ada
    os.makedirs(FOLDER_BUKTI, exist_ok=True)
    # Buat folder tempat file log disimpan kalau path log memakai subfolder
    folder_log = os.path.dirname(FILE_LOG)
    if folder_log:
        os.makedirs(folder_log, exist_ok=True)

    # Buat file CSV baru dan tulis judul kolomnya kalau file log belum pernah dibuat
    if not os.path.exists(FILE_LOG):
        with open(FILE_LOG, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                ["Waktu", "ID_Kendaraan", "Jenis_Kendaraan", "Status", "File_Bukti"]
            )


# Menyimpan foto bukti kendaraan yang melawan arah lalu mencatat detail pelanggarannya ke file log CSV.
def simpan_pelanggaran(frame, item):
    # Ambil waktu saat ini untuk nama file bukti dan catatan log
    sekarang = datetime.now()
    waktu_str = sekarang.strftime("%Y-%m-%d %H:%M:%S")
    nama_file = (
        f"pelanggar_ID{item['id']}_{sekarang.strftime('%Y%m%d_%H%M%S_%f')}.jpg"
    )
    # Gunakan slash (/) agar path rapi dan konsisten di log
    path_foto = os.path.join(FOLDER_BUKTI, nama_file).replace("\\", "/")

    # Simpan gambar frame saat pelanggaran terdeteksi ke folder bukti
    cv2.imwrite(path_foto, frame)

    # Tambahkan satu baris catatan pelanggaran baru ke file CSV
    with open(FILE_LOG, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [waktu_str, item["id"], item["kelas"], item["status"], path_foto]
        )


# Menjalankan alur utama deteksi dan analisis lawan arah pada video (bisa tampil jendela GUI atau jalan di balik layar).
def main(video_path=None, tampilkan_gui=True):
    # Pastikan folder bukti dan file log CSV sudah siap
    siapkan_penyimpanan()

    # Tentukan sumber video dari argumen, environment variable, atau default di konfigurasi
    sumber_video = video_path or os.getenv("ACTIVE_VIDEO_PATH") or VIDEO_PATH
    cap = cv2.VideoCapture(sumber_video)
    if not cap.isOpened():
        print(f"Error: Gagal membuka video '{sumber_video}'")
        return None

    # Siapkan modul deteksi YOLO, pengecekan arah jalan, dan pelacak jejak lintasan
    detektor = DeteksiKendaraan()
    analyzer = AnalisisArus(ambang_jarak=AMBANG_JARAK)
    pelacak = PelacakLintasan(panjang_jejak=30, batas_hilang=30)

    # Simpan ID pelanggar yang sudah dicatat agar 1 kendaraan tidak disimpan berulang kali
    id_sudah_dicatat = set()
    jumlah_frame = 0

    try:
        while True:
            ret, frame = cap.read()
            # Hentikan perulangan kalau video sudah selesai atau gagal dibaca
            if not ret:
                break

            jumlah_frame += 1
            tinggi_frame, lebar_frame = frame.shape[:2]

            # 1. Deteksi kendaraan (hanya di dalam area jalan ROI)
            daftar_kendaraan = detektor.deteksi(frame)

            # 2. Analisis arah pergerakan (lajur kiri & kanan sesuai tikungan)
            hasil_arus = analyzer.periksa(
                daftar_kendaraan, lebar_frame, tinggi_frame
            )

            # 3. Perbarui & gambar garis lintasan kendaraan
            pelacak.perbarui(hasil_arus)
            pelacak.gambar_jejak(frame, hasil_arus)

            for item in hasil_arus:
                x1, y1, x2, y2 = item["box"]
                cx, cy = item["posisi"]
                obj_id = item["id"]
                kelas = item["kelas"]
                status = item["status"]

                # Merah untuk lawan arah, hijau untuk arus normal
                warna = (0, 0, 255) if status == "lawan_arah" else (0, 255, 0)
                label = f"ID:{obj_id} {kelas} [{status}]"

                # Gambar kotak deteksi, titik tengah, dan label teks di atas kendaraan
                cv2.rectangle(frame, (x1, y1), (x2, y2), warna, 2)
                cv2.circle(frame, (cx, cy), 4, warna, -1)
                cv2.putText(
                    frame,
                    label,
                    (x1, max(20, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    warna,
                    2,
                )

                # Simpan bukti otomatis jika melawan arah (1x per ID)
                if status == "lawan_arah" and obj_id not in id_sudah_dicatat:
                    simpan_pelanggaran(frame, item)
                    id_sudah_dicatat.add(obj_id)

            # Info ringkas jumlah pelanggar di pojok kiri atas layar
            cv2.putText(
                frame,
                f"Pelanggar Tercatat: {len(id_sudah_dicatat)}",
                (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (0, 0, 255),
                2,
            )

            # Tampilkan jendela video bila mode GUI aktif; tekan 'q' untuk keluar lebih awal
            if tampilkan_gui:
                cv2.imshow("Sistem Deteksi Pelanggaran Arus", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        # Tutup video dan bersihkan jendela OpenCV saat proses berakhir
        cap.release()
        if tampilkan_gui:
            cv2.destroyAllWindows()

    # Kembalikan ringkasan hasil pemrosesan video
    return {
        "video": sumber_video,
        "total_frame