# 🎯 Sistem Pelacakan Target 3D & Penunjuk Laser Pan-Tilt Otomatis Berbasis Stereo Vision (Jetson Nano)

Repositori ini merupakan proyek UAS mata kuliah **AI for Robotics**. Sistem ini menggunakan **NVIDIA Jetson Nano**, **Dual IMX219 Stereo Camera**, **Arduino UNO**, **2 Motor Servo (Pan-Tilt)**, dan **Laser Pointer** untuk mendeteksi 3 target berbeda, mengestimasi koordinat 3D `(X, Y, Z)` secara *real-time*, menghitung sudut Pan & Tilt dengan kompensasi offset kamera-pointer, dan mengarahkan laser secara otomatis ke target.

---

## 1. Spesifikasi Hardware & Software

### Hardware:
* **Komputer Utama:** NVIDIA Jetson Nano Developer Kit (4GB RAM).
* **Kamera Stereo:** Dual IMX219 CSI Camera Module (Baseline ~6.1 cm).
* **Mikrokontroler Aktuator:** Arduino UNO (terhubung via USB Serial `/dev/ttyUSB0`, 115200 baud).
* **Mekanisme Pan-Tilt:** 2x Micro Servo SG90 (Pin `9` untuk Pan, Pin `10` untuk Tilt).
* **Pointer:** Modul Laser Pointer 5V (Pin `7` Arduino + Resistor 220Ω).

### Software:
* **OS:** Ubuntu 18.04 LTS (JetPack / L4T).
* **Bahasa:** Python 3.6 & C++ (Arduino IDE).
* **Library:** OpenCV (v3.2.0), NumPy (v1.19.4), PySerial, GStreamer (`nvarguscamerasrc`).

---

## 2. Alur Kerja Sistem
1. **Stereo Camera & Rektifikasi:** Mengambil citra kiri & kanan via GStreamer (`flip-method=2`), lalu meluruskannya menggunakan parameter kalibrasi `stereo_calibration.npz`.
2. **Deteksi 3 Target:** Menggunakan **Color & Shape Detection** pada ruang warna HSV untuk mengenali **Target Merah**, **Target Kuning**, dan **Target Hijau**.
3. **Estimasi Kedalaman & Koordinat 3D:** Menggunakan algoritma `StereoSGBM` dan matriks proyeksi `Q` untuk memperoleh `(X, Y, Z)` relatif terhadap kamera.
4. **Transformasi Koordinat & Kontrol Pan-Tilt:** Menghitung sudut horizontal (**Pan**) dan vertikal (**Tilt**) dengan kompensasi offset fisik antara kamera dan pointer (`OFFSET_X, OFFSET_Y, OFFSET_Z`), lalu mengirimkannya ke Arduino UNO.
5. **Safe State:** Jika tidak ada target atau kedalaman tidak valid, servo kembali ke posisi tengah (`90°, 90°`) dan laser otomatis dimatikan.

---

## 3. Wiring (Skema Sambungan Kabel)

| Komponen | Pin / Kabel | Tujuan di Arduino UNO |
| :--- | :---: | :--- |
| **Servo 1 (Pan)** | Sinyal (Oranye/Kuning) | **Pin `9`** |
| **Servo 2 (Tilt)** | Sinyal (Oranye/Kuning) | **Pin `10`** |
| **Laser Pointer** | Positif (`+` Merah + Resistor 220Ω) | **Pin `7`** |
| **Laser Pointer** | Negatif (`-` Biru) | **`GND`** |
| **Power Servo** | Merah (`5V`) & Cokelat (`GND`) | **`5V`** & **`GND`** *(via breadboard)* |
| **Komunikasi** | Kabel USB Type-B | **Port USB Jetson Nano** |

---

## 4. Hasil Kalibrasi Stereo Camera

Kalibrasi dilakukan menggunakan pola *checkerboard* `7 x 9` (*internal corners*, ukuran kotak `20 mm`):
* **Jumlah Pasangan Valid:** 14 pasang citra
* **Left RMS Error:** `0.5409` piksel
* **Right RMS Error:** `0.5325` piksel
* **Stereo RMS Error:** `0.5939` piksel
* **Estimated Baseline:** `0.0612` meter (~6.1 cm)

---

## 5. Cara Instalasi & Menjalankan Program

1. **Upload Kode Arduino:** Buka `pan_tilt_controller.ino` di Arduino IDE, pilih Board **Arduino Uno**, lalu **Upload**.
2. **Siapkan Environment di Jetson Nano:**
   ```bash
   sudo apt update
   sudo apt install -y python3-opencv python3-numpy python3-serial gstreamer1.0-tools
