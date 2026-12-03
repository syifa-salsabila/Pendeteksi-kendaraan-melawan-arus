import math
import numpy as np
from konfigurasi import GARIS_TENGAH_JALAN


class AnalisisArus:
    # Menyiapkan batas minimal gerak (ambang_jarak) dan catatan posisi awal tiap kendaraan biar bisa dibandingin geraknya.
    def __init__(self, ambang_jarak=20):
        self.ambang_jarak = ambang_jarak
        self.riwayat_posisi = {}

    # Menentukan posisi kiri-kanan (X) garis tengah jalan sesuai tinggi-rendah (cy) kendaraan, karena garisnya miring mengikuti jalan.
    def hitung_batas_x_marka(self, cy, lebar_frame, tinggi_frame):
        # Ubah titik tinggi-rendah (Y) dan kiri-kanan (X) garis tengah jalan ke ukuran piksel layar
        titik_y = [p[1] * tinggi_frame for p in GARIS_TENGAH_JALAN]
        titik_x = [p[0] * lebar_frame for p in GARIS_TENGAH_JALAN]
        # Perkiraan posisi kiri-kanan (X) garis tengah jalan pas di ketinggian cy kendaraan sekarang
        return np.interp(cy, titik_y, titik_x)

    # Mengecek arah jalan tiap kendaraan: kalau arahnya kebalikan dari jalur yang seharusnya, ditandai "lawan_arah".
    def periksa(self, daftar_kendaraan, lebar_frame, tinggi_frame):
        hasil_analisis = []

        for k in daftar_kendaraan:
            obj_id = k["id"]
            cx, cy = k["posisi"]
            status = "normal"

            # Posisi X garis tengah jalan di ketinggian kendaraan saat ini
            batas_x = self.hitung_batas_x_marka(cy, lebar_frame, tinggi_frame)

            if obj_id != -1:
                # Simpan posisi awal kalau kendaraan baru pertama kali terlacak
                if obj_id not in self.riwayat_posisi:
                    self.riwayat_posisi[obj_id] = (cx, cy)
                else:
                    # Hitung perpindahan dari posisi awal ke posisi sekarang
                    # Ingat: di layar, Y makin kecil = ke atas, Y makin besar = ke bawah
                    x_awal, y_awal = self.riwayat_posisi[obj_id]
                    dx = cx - x_awal
                    dy = cy - y_awal
                    jarak = math.hypot(dx, dy)

                    # Baru dicek arahnya kalau kendaraan sudah bergerak cukup jauh
                    if jarak >= self.ambang_jarak:
                        # Di sebelah KIRI garis tengah (cx < batas_x): normalnya jalan ke ATAS/menjauh (dy negatif).
                        # Kalau malah bergerak ke BAWAH (dy > ambang_jarak) -> LAWAN ARAH.
                        if cx < batas_x and dy > self.ambang_jarak:
                            status = "lawan_arah"

                        # Di sebelah KANAN garis tengah (cx >= batas_x): normalnya jalan ke BAWAH/mendekat (dy positif).
                        # Kalau malah bergerak ke ATAS (dy < -ambang_jarak) -> LAWAN ARAH.
                        elif cx >= batas_x and dy < -self.ambang_jarak:
                            status = "lawan_arah"

            data_kendaraan = k.copy()
            data_kendaraan["status"] = status
            hasil_analisis.append(data_kendaraan)

        return hasil_analisis