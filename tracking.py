from collections import defaultdict, deque
import cv2


class PelacakLintasan:
    # Menyiapkan tempat nyimpen titik-titik jejak tiap kendaraan dan batas waktu kalau kendaraan hilang dari layar.
    def __init__(self, panjang_jejak=30, batas_hilang=30):
        # Menyimpan koordinat titik tengah terbaru untuk setiap ID (otomatis buang titik terlama jika lewat batas panjang_jejak)
        self.jejak = defaultdict(lambda: deque(maxlen=panjang_jejak))
        # Menghitung berapa frame kendaraan tidak terlihat untuk membersihkan memori
        self.frame_hilang = defaultdict(int)
        self.batas_hilang = batas_hilang

    # Memperbarui titik jejak kendaraan yang masih muncul dan menghapus data kendaraan yang sudah lama menghilang.
    def perbarui(self, hasil_arus):
        # Catat ID kendaraan yang terdeteksi pada frame ini
        id_aktif = set()

        for item in hasil_arus:
            obj_id = item["id"]
            # Lewati kalau ID belum valid (-1)
            if obj_id == -1:
                continue

            # Tambah posisi terbaru ke jejak dan reset hitungan hilang karena kendaraannya masih terlihat
            id_aktif.add(obj_id)
            self.jejak[obj_id].append(item["posisi"])
            self.frame_hilang[obj_id] = 0

        # Bersihkan ID yang sudah lama keluar dari frame agar memori tetap ringan
        semua_id = list(self.jejak.keys())
        for obj_id in semua_id:
            if obj_id not in id_aktif:
                self.frame_hilang[obj_id] += 1
                if self.frame_hilang[obj_id] > self.batas_hilang:
                    del self.jejak[obj_id]
                    del self.frame_hilang[obj_id]

        return self.jejak

    # Menggambar garis lintasan pergerakan kendaraan di atas frame (merah kalau lawan arah, biru/cyan kalau normal).
    def gambar_jejak(self, frame, hasil_arus):
        for item in hasil_arus:
            obj_id = item["id"]
            # Lewati kalau ID tidak valid atau belum punya titik jejak tersimpan
            if obj_id == -1 or obj_id not in self.jejak:
                continue

            titik_list = list(self.jejak[obj_id])
            # Samakan warna garis dengan status arus kendaraan
            warna = (0, 0, 255) if item["status"] == "lawan_arah" else (255, 200, 0)

            # Hubungkan titik demi titik berurutan agar membentuk garis ekor lintasan
            for i in range(1, len(titik_list)):
                cv2.line(frame, titik_list[i - 1], titik_list[i], warna, 2)