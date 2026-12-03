import sys
import cv2
import numpy as np
from konfigurasi import VIDEO_PATH, ROI_JALAN_RASIO, GARIS_TENGAH_JALAN

# Membuka video lalu mengambil satu gambar (frame) di detik tertentu buat dipakai ngecek posisi area jalan.
def ambil_frame(video_path: str, detik: int = 3):
    # Buka file video
    video = cv2.VideoCapture(video_path)
    if not video.isOpened():
        print(f"Video gagal dibuka: {video_path}")
        return None

    # Lompat ke posisi waktu tertentu (diubah dari detik ke milidetik) lalu baca frame-nya
    video.set(cv2.CAP_PROP_POS_MSEC, detik * 1000)
    berhasil, frame = video.read()
    # Tutup video setelah selesai mengambil frame
    video.release()

    # Pastikan frame berhasil dibaca dan tidak kosong
    if not berhasil or frame is None:
        print("Frame gagal dibaca!")
        return None

    return frame


# Menggambar bentuk area atau garis (berdasarkan rasio layar) beserta label namanya di atas frame video.
def gambar_area(frame, area, warna, nama, tertutup=True):
    # Ambil ukuran tinggi dan lebar frame dalam piksel
    tinggi, lebar = frame.shape[:2]
    # Ubah titik rasio (0.0 - 1.0) jadi koordinat piksel asli sesuai ukuran video
    titik = np.array(
        [(int(x * lebar), int(y * tinggi)) for x, y in area],
        dtype=np.int32,
    )
    # Gambar garis penghubung titik (tertutup = nyambung jadi poligon, terbuka = cuma garis berantai)
    cv2.polylines(frame, [titik], tertutup, warna, 3)

    # Tulis nama area/garis sedikit di atas titik pertama supaya mudah dibaca
    x, y = titik[0]
    cv2.putText(
        frame,
        nama,
        (x, max(20, y - 10)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        warna,
        2,
    )


# Menjalankan proses kalibrasi: ambil frame video, gambar ROI & garis tengah, lalu tampilkan jendelanya sampai ditekan Q.
def main():
    # Ambil path video dari argumen terminal jika diberikan, kalau tidak pakai VIDEO_PATH
    target_video = sys.argv[1] if len(sys.argv) > 1 else VIDEO_PATH
    frame = ambil_frame(target_video, detik=3)
    if frame is None:
        return

    # Gambar ROI jalan (tertutup) dan garis tengah jalan (terbuka)
    gambar_area(frame, ROI_JALAN_RASIO, (0, 255, 0), "ROI JALAN", tertutup=True)
    gambar_area(frame, GARIS_TENGAH_JALAN, (0, 255, 255), "GARIS TENGAH", tertutup=False)

    # Tampilkan hasil gambar kalibrasi di jendela baru
    cv2.imshow("Kalibrasi Area Jalan", frame)
    print(f"Menampilkan kalibrasi untuk: {target_video}")
    print("Tekan Q untuk menutup tampilan.")

    # Tunggu sampai pengguna menekan tombol 'q' untuk menutup jendela
    while True:
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    # Bersihkan jendela OpenCV setelah selesai
    cv2.destroyAllWindows()


if __name__ == "__main__":
    # Jalankan fungsi utama saat file ini dieksekusi langsung
    main()