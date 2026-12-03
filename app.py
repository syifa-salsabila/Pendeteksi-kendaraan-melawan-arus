import os
from datetime import datetime
import cv2
from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    Response,
    send_from_directory,
    url_for,
)
from werkzeug.utils import secure_filename

from analisis_arus import AnalisisArus
from deteksi_kendaraan import DeteksiKendaraan
from konfigurasi import AMBANG_JARAK
from tracking import PelacakLintasan

app = Flask(__name__)

FOLDER_UPLOAD = "uploads"
FOLDER_OUTPUT = "hasil_deteksi"
os.makedirs(FOLDER_UPLOAD, exist_ok=True)
os.makedirs(FOLDER_OUTPUT, exist_ok=True)

detektor = DeteksiKendaraan()

# Menyimpan statistik khusus untuk video yang sedang diproses saat ini
status_sesi = {
    "total_kendaraan": 0,
    "normal": 0,
    "lawan_arah": 0,
    "pelanggar_list": [],
    "selesai": False,
    "file_output": None,
}


# Mengosongkan/mengulang statistik sesi ke nol sebelum memproses video baru atau kembali ke halaman upload.
def reset_status():
    status_sesi["total_kendaraan"] = 0
    status_sesi["normal"] = 0
    status_sesi["lawan_arah"] = 0
    status_sesi["pelanggar_list"] = []
    status_sesi["selesai"] = False
    status_sesi["file_output"] = None


# Memproses video frame demi frame: mendeteksi kendaraan, cek lawan arah, menyimpan video hasil, lalu mengirim gambar ke browser.
def proses_stream_video(video_path, nama_file_asli):
    reset_status()
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        status_sesi["selesai"] = True
        return

    analyzer = AnalisisArus(ambang_jarak=AMBANG_JARAK)
    pelacak = PelacakLintasan(panjang_jejak=30, batas_hilang=30)

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    if fps <= 0:
        fps = 25.0
    lebar = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    tinggi = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    nama_dasar, _ = os.path.splitext(nama_file_asli)
    nama_out = f"hasil_{nama_dasar}.mp4"
    path_out = os.path.join(FOLDER_OUTPUT, nama_out)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(path_out, fourcc, fps, (lebar, tinggi))

    semua_id = set()
    id_pelanggar = set()

    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Deteksi kendaraan dan periksa arah geraknya (normal atau lawan arah)
            daftar_kendaraan = detektor.deteksi(frame)
            hasil_arus = analyzer.periksa(daftar_kendaraan, lebar, tinggi)

            # Perbarui dan gambar jejak pergerakan kendaraan di frame
            pelacak.perbarui(hasil_arus)
            pelacak.gambar_jejak(frame, hasil_arus)

            for item in hasil_arus:
                x1, y1, x2, y2 = item["box"]
                cx, cy = item["posisi"]
                obj_id = item["id"]
                kelas = item["kelas"]
                status = item["status"]

                if obj_id != -1:
                    semua_id.add(obj_id)

                # Merah untuk lawan arah, hijau untuk arus normal
                warna = (0, 0, 255) if status == "lawan_arah" else (0, 255, 0)
                label = f"ID:{obj_id} {kelas} [{status}]"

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

                # Catat pelanggar baru ke daftar log sesi (maksimal 1x per ID kendaraan)
                if status == "lawan_arah" and obj_id != -1 and obj_id not in id_pelanggar:
                    id_pelanggar.add(obj_id)
                    status_sesi["pelanggar_list"].append({
                        "id": obj_id,
                        "kelas": kelas,
                        "waktu": datetime.now().strftime("%H:%M:%S"),
                    })

            # Perbarui angka statistik untuk dibaca oleh halaman web
            status_sesi["total_kendaraan"] = len(semua_id)
            status_sesi["lawan_arah"] = len(id_pelanggar)
            status_sesi["normal"] = max(0, len(semua_id) - len(id_pelanggar))

            writer.write(frame)

            # Ubah frame ke format JPEG agar bisa dikirim sebagai live stream ke browser
            ret_jpg, buffer = cv2.imencode(".jpg", frame)
            if not ret_jpg:
                continue

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n"
            )
    finally:
        cap.release()
        writer.release()
        status_sesi["selesai"] = True
        status_sesi["file_output"] = nama_out


# Menangani halaman utama: menampilkan form upload atau halaman hasil/stream video yang dipilih.
@app.route("/", methods=["GET", "POST"])
def index():
    video_aktif = request.args.get("video", None)

    if request.method == "POST":
        if "file_video" not in request.files:
            return redirect(url_for("index"))

        file = request.files["file_video"]
        if not file or file.filename == "":
            return redirect(url_for("index"))

        reset_status()
        nama_bersih = secure_filename(file.filename) or "video_upload.mp4"
        nama_aman = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{nama_bersih}"
        simpan_path = os.path.join(FOLDER_UPLOAD, nama_aman)
        file.save(simpan_path)

        return redirect(url_for("index", video=nama_aman))

    if not video_aktif:
        reset_status()

    return render_template("index.html", video_aktif=video_aktif)


# Menyediakan aliran gambar (MJPEG stream) dari video yang sedang diproses ke tag <img> di HTML.
@app.route("/stream/<path:filename>")
def stream_video(filename):
    nama_aman = os.path.basename(filename)
    video_path = os.path.join(FOLDER_UPLOAD, nama_aman)
    if not os.path.exists(video_path):
        return "File video tidak ditemukan.", 404

    return Response(
        proses_stream_video(video_path, nama_aman),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


# Mengirim data statistik dan daftar pelanggar terbaru dalam format JSON untuk di-polling JavaScript.
@app.route("/api/status")
def api_status():
    return jsonify(status_sesi)


# Mengunduh file video hasil deteksi dari folder hasil_deteksi.
@app.route("/download/<path:filename>")
def download_video(filename):
    nama_aman = os.path.basename(filename)
    return send_from_directory(FOLDER_OUTPUT, nama_aman, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, port=5000)