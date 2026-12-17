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

## 5. Struktur Repositori
UAS-AI-Robotic/
├── README.md                  # Dokumentasi lengkap proyek, arsitektur, wiring, & pengujian
├── requirements.txt           # Daftar dependensi Python (numpy, pyserial)
├── main_uas.py                # Program utama (stereo vision, deteksi 3 target, 3D, & pan-tilt)
├── calibrate_stereo.py        # Script kalibrasi stereo camera (menghasilkan stereo_calibration.npz)
├── pan_tilt_controller.ino    # Firmware Arduino UNO untuk kontrol 2x servo SG90 & laser
└── Foto Pengujian/            # Dokumentasi foto hasil pengujian
    ├── Merah/                 # Uji target merah (30, 60, 100 cm)
    ├── Kuning/                # Uji target kuning (30, 60, 100 cm)
    ├── Hijau/                 # Uji target hijau (30, 60, 100 cm)
    └── Monucular.jpeg         # Uji perbandingan monocular

## 6. Cara Instalasi & Menjalankan Program

1. **Upload Kode Arduino:** Buka `pan_tilt_controller.ino` di Arduino IDE, pilih Board **Arduino Uno**, lalu **Upload**.
2. **Siapkan Environment di Jetson Nano:**
   ```bash
   sudo apt update
   sudo apt install -y python3-opencv python3-numpy python3-serial gstreamer1.0-tools

## 7. Hasil Pengujian Sistem

### A. Tabel Pengujian Estimasi Jarak & Sudut Pan-Tilt (Stereo Vision)

| No | Target | Jarak Aktual (cm) | Estimasi Stereo (cm) | Koordinat 3D (X, Y, Z) m | Error Absolut (cm) | Error (%) | Sudut Pan (°) | Sudut Tilt (°) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | Merah | 30 | 38 | (0.05, 0.04, 0.38) | 8 | 26.7% | 82.2° | 77.0° |
| 2 | Merah | 60 | 60 | (0.15, 0.03, 0.60) | 0 | 0.0% | 77.7° | 87.4° |
| 3 | Merah | 100 | 108 | (0.21, 0.16, 1.08) | 8 | 8.0% | 79.9° | 82.4° |
| 4 | Kuning | 30 | 40 | (0.08, 0.07, 0.40) | 10 | 33.3% | 79.7° | 81.5° |
| 5 | Kuning | 60 | 64 | (0.12, 0.01, 0.64) | 4 | 6.7% | 80.1° | 89.5° |
| 6 | Kuning | 100 | 116 | (0.10, 0.18, 1.16) | 16 | 16.0% | 85.2° | 81.7° |
| 7 | Hijau | 30 | 41 | (0.13, 0.01, 0.41) | 11 | 36.7% | 74.7° | 88.3° |
| 8 | Hijau | 60 | 57 | (0.14, 0.00, 0.57) | 3 | 5.0% | 78.1° | 89.7° |
| 9 | Hijau | 100 | 108 | (0.17, 0.04, 1.08) | 8 | 8.0% | 81.8° | 87.9° |

* **Rata-rata Error Keseluruhan:** `7.56 cm`
* **Rata-rata Error pada Jarak Optimal (60 cm):** `2.33 cm` (Akurasi sangat tinggi; pada jarak 30 cm error sedikit meningkat karena batas minimum *disparity* kamera stereo, dan pada 100 cm karena resolusi piksel).

### B. Perbandingan Stereo Vision vs Monocular
* **Stereo Vision:** Mampu mengukur jarak aktual `Z` secara dinamis di 30 cm, 60 cm, dan 100 cm sehingga kompensasi offset kamera-ke-laser tetap akurat di berbagai jarak.
* **Monocular (`Monucular.jpeg`):** Tanpa informasi kedalaman `Z` (diasumsikan tetap pada `0.60 m`, `Pan: 86.2°`, `Tilt: 87.5°`), bidikan hanya akurat di sekitar jarak asumsi (60 cm) dan akan meleset saat target digeser ke jarak dekat (30 cm) atau jauh (100 cm).

## 8. Arsitektur Sistem, Diagram Rangkaian & Konfigurasi Mekanik

### A. Diagram Arsitektur Sistem
```mermaid
flowchart TD
    A["📷 Dual IMX219 Stereo Camera"] -->|"GStreamer (flip=2, 480x270)"| B["Rectification (stereo_calibration.npz)"]
    B --> C["HSV Color & Contour Target Detection (Merah, Kuning, Hijau)"]
    B --> D["StereoSGBM Disparity & 3D Reprojection (X, Y, Z)"]
    C & D --> E{"Target Valid & Depth Valid?"}
    E -->|"YA"| F["Transformasi Koordinat (Offset Kamera-Pointer) & Hitung Sudut Pan-Tilt"]
    E -->|"TIDAK"| G["SAFE STATE (Pan=90°, Tilt=90°, Laser OFF)"]
    F --> H["Kirim Serial ke Arduino UNO (pan,tilt,1)"]
    G --> H
    H --> I["⚙️ 2x Servo SG90 + 🔴 Laser Pointer"]
```

### B. Diagram Rangkaian Hardware (Wiring)
```mermaid
flowchart LR
    subgraph Jetson["NVIDIA Jetson Nano"]
        CSI0["Port CSI-0 & CSI-1"]
        USB["Port USB"]
    end

    subgraph Camera["Dual IMX219"]
        CAM["Lensa Kiri & Kanan (Baseline 6.1 cm)"]
    end

    subgraph Arduino["Arduino UNO"]
        P9["Pin 9 (PWM Pan)"]
        P10["Pin 10 (PWM Tilt)"]
        P7["Pin 7 (Laser)"]
        P5V["5V & GND"]
    end

    subgraph Actuator["Pan-Tilt & Pointer"]
        S1["Servo 1 (Pan)"]
        S2["Servo 2 (Tilt)"]
        LASER["Laser 5V + Resistor 220Ω"]
    end

    CSI0 <--> CAM
    USB <-->|"Serial 115200 baud"| Arduino
    P9 --> S1
    P10 --> S2
    P7 --> LASER
    P5V -->|"via Breadboard"| S1 & S2 & LASER
```

### C. Konfigurasi Mekanik Kamera & Pan-Tilt
* **Kamera Stereo:** Dipasang menghadap lurus ke depan di atas casing Jetson Nano (`Baseline = 0.0612 m`).
* **Mekanisme Pan-Tilt (2-Axis):**
  * **Servo 1 (Pan):** Terpasang vertikal di atas casing (rotasi horizontal kiri–kanan, titik tengah `90°`).
  * **Servo 2 (Tilt):** Terpasang horizontal di atas *horn* Servo 1 (rotasi vertikal atas–bawah, titik tengah `90°`).
  * **Laser Pointer:** Terpasang di atas *horn* Servo 2, sejajar arah hadap kamera dengan offset fisik `OFFSET_X = 0.00 m`, `OFFSET_Y = 0.00 m`, `OFFSET_Z = -0.07 m` (7 cm di belakang lensa kamera).

### 9. Dokumentasi Foto Pengujian Target (Merah, Kuning, Hijau)

| Target `MERAH` | Target `KUNING` | Target `HIJAU` |
| :---: | :---: | :---: |
| ![Target Merah](Foto%20Pengujian/Merah/60%20cm.jpeg) | ![Target Kuning](Foto%20Pengujian/Kuning/60%20cm.jpeg) | ![Target Hijau](Foto%20Pengujian/Hijau/60%20cm.jpeg) |


 ## 10. Pembagian Tugas Anggota Kelompok

| Nama / NIM | Tugas / Peran dalam Kelompok | Persentase Peran (%) |
| :--- | :--- | :---: |
| **Anggota 1** *Adam Herlambang / 2023071007* | Perakitan mekanik pan-tilt 2-axis, wiring hardware (Arduino UNO, 2x servo SG90, laser), dan firmware Arduino (`pan_tilt_controller.ino`) | 25% |
| **Anggota 2** *Ghozi Al Farisi / 2023071009* | Setup Jetson Nano, konfigurasi kamera stereo (GStreamer), dan kalibrasi stereo (`calibrate_stereo.py`) | 25% |
| **Anggota 3** *Frans Alero Hutapea / 2023071026* |  Pengembangan program utama visi komputer, deteksi 3 target, estimasi kedalaman 3D, dan perhitungan sudut pan-tilt (`main_uas.py`) | 25% |
| **Anggota 4** *Dava Pangestu Putera / 2023071029* | Pengujian sistem (variasi jarak, posisi, monocular vs stereo), perekaman video demo, serta penyusunan dokumentasi `README.md` & GitHub | 25% |


## URL VIDEO DEMONSTRASI
https://drive.google.com/file/d/1xklHtFEjc7Cib7rwhXEMhzMGKjj102t7/view?usp=sharing
