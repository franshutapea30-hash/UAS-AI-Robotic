import os, subprocess, time, math
import numpy as np
import cv2
import serial

os.environ["DISPLAY"] = ":1"
if os.path.exists("/run/user/1000/gdm/Xauthority"):
    os.environ["XAUTHORITY"] = "/run/user/1000/gdm/Xauthority"

# ================= 1. KONFIGURASI ARDUINO & OFFSET =================
SERIAL_PORT = "/dev/ttyUSB0"
BAUD_RATE = 115200

OFFSET_X = 0.00   # meter (kanan +, kiri -)
OFFSET_Y = 0.00   # meter (bawah -, atas +)
OFFSET_Z = -0.07  # meter (laser ~7 cm di belakang kamera)

try:
    os.system(f"sudo chmod 666 {SERIAL_PORT} 2>/dev/null")
    ard = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"Arduino terhubung di {SERIAL_PORT}")
except Exception as e:
    print("Peringatan: Arduino tidak terhubung ->", e)
    ard = None

def kirim_arduino(pan, tilt, pointer_on):
    if ard is not None:
        pan = max(10, min(170, int(pan)))
        tilt = max(20, min(160, int(tilt)))
        cmd = f"{pan},{tilt},{1 if pointer_on else 0}\n"
        ard.write(cmd.encode())

# ================= 2. MUAT KALIBRASI STEREO =================
if not os.path.exists("stereo_calibration.npz"):
    raise RuntimeError("stereo_calibration.npz tidak ditemukan di ~/stereo_lab!")

C = np.load("stereo_calibration.npz")
W, H = 480, 270
FRAME_SIZE = W * H * 4

scale_x = W / C["image_size"][0]
scale_y = H / C["image_size"][1]

mapLx = cv2.resize(C["mapLx"], (W, H)) * scale_x
mapLy = cv2.resize(C["mapLy"], (W, H)) * scale_y
mapRx = cv2.resize(C["mapRx"], (W, H)) * scale_x
mapRy = cv2.resize(C["mapRy"], (W, H)) * scale_y

Q = C["Q"].copy()
Q[0, 3] *= scale_x
Q[1, 3] *= scale_y
Q[2, 3] *= scale_y
Q[3, 2] /= scale_x

# ================= 3. KAMERA STEREO & SGBM =================
cmd_l = f"gst-launch-1.0 -q nvarguscamerasrc sensor-id=0 ! nvvidconv flip-method=2 ! video/x-raw,width={W},height={H},format=BGRx ! fdsink"
cmd_r = f"gst-launch-1.0 -q nvarguscamerasrc sensor-id=1 ! nvvidconv flip-method=2 ! video/x-raw,width={W},height={H},format=BGRx ! fdsink"

p_l = subprocess.Popen(cmd_l, shell=True, stdout=subprocess.PIPE, bufsize=FRAME_SIZE)
p_r = subprocess.Popen(cmd_r, shell=True, stdout=subprocess.PIPE, bufsize=FRAME_SIZE)

block = 5
sgbm = cv2.StereoSGBM_create(
    minDisparity=0, numDisparities=80, blockSize=block,
    P1=8*block*block, P2=32*block*block,
    uniquenessRatio=10, speckleWindowSize=50, speckleRange=2, disp12MaxDiff=1
)

print("Sistem UAS Aktif! Arahkan target MERAH / KUNING / HIJAU. Tekan 'q' untuk keluar.")
last_send = 0
smooth_X, smooth_Y, smooth_Z = None, None, None

try:
    while True:
        raw_l = p_l.stdout.read(FRAME_SIZE)
        raw_r = p_r.stdout.read(FRAME_SIZE)
        if len(raw_l) < FRAME_SIZE or len(raw_r) < FRAME_SIZE:
            continue

        im_l = cv2.cvtColor(np.frombuffer(raw_l, dtype=np.uint8).reshape((H, W, 4)), cv2.COLOR_BGRA2BGR)
        im_r = cv2.cvtColor(np.frombuffer(raw_r, dtype=np.uint8).reshape((H, W, 4)), cv2.COLOR_BGRA2BGR)

        l = cv2.remap(im_l, mapLx, mapLy, cv2.INTER_LINEAR)
        r = cv2.remap(im_r, mapRx, mapRy, cv2.INTER_LINEAR)

        gl = cv2.cvtColor(l, cv2.COLOR_BGR2GRAY)
        gr = cv2.cvtColor(r, cv2.COLOR_BGR2GRAY)
        disp = sgbm.compute(gl, gr).astype(np.float32) / 16.0
        xyz = cv2.reprojectImageTo3D(disp, Q)

        hsv = cv2.cvtColor(l, cv2.COLOR_BGR2HSV)
        m_red = cv2.inRange(hsv, np.array([0, 70, 50]), np.array([10, 255, 255])) | \
                cv2.inRange(hsv, np.array([165, 70, 50]), np.array([180, 255, 255]))
        m_yel = cv2.inRange(hsv, np.array([15, 70, 50]), np.array([35, 255, 255]))
        m_grn = cv2.inRange(hsv, np.array([38, 60, 50]), np.array([90, 255, 255]))

        targets = [
            ("TARGET_1 (MERAH)", m_red, (0, 0, 255)),
            ("TARGET_2 (KUNING)", m_yel, (0, 255, 255)),
            ("TARGET_3 (HIJAU)", m_grn, (0, 255, 0)),
        ]

        best_target = None
        best_area = 0
        best_box = None

        for nama, mask, warna in targets:
            clean = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            res = cv2.findContours(clean, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cnts = res[1] if len(res) == 3 else res[0]
            for c in cnts:
                area = cv2.contourArea(c)
                if area > 600 and area > best_area:
                    best_area = area
                    best_target = (nama, warna)
                    best_box = cv2.boundingRect(c)

        status_text = "SAFE STATE (NO TARGET)"
        coord_text = "3D: (-, -, -) m"
        angle_text = "Pan: 90 deg | Tilt: 90 deg"
        pan_deg, tilt_deg, pointer = 90, 90, False

        if best_target is not None:
            x, y, bw, bh = best_box
            cx, cy = x + bw // 2, y + bh // 2
            nama, warna = best_target
            cv2.rectangle(l, (x, y), (x + bw, y + bh), warna, 2)
            cv2.circle(l, (cx, cy), 2, warna, -1)

            y1, y2 = max(0, y), min(H, y + bh)
            x1, x2 = max(0, x), min(W, x + bw)
            roi_xyz = xyz[y1:y2, x1:x2]
            roi_d = disp[y1:y2, x1:x2]
            z_vals = roi_xyz[:, :, 2]
            valid = np.isfinite(z_vals) & (z_vals > 0.15) & (z_vals < 5.0) & (roi_d > 0)

            if np.count_nonzero(valid) >= 5:
                X = float(np.median(roi_xyz[:, :, 0][valid]))
                Y = float(np.median(roi_xyz[:, :, 1][valid]))
                Z = float(np.median(z_vals[valid]))

                if smooth_Z is None:
                    smooth_X, smooth_Y, smooth_Z = X, Y, Z
                else:
                    smooth_X = 0.85 * smooth_X + 0.15 * X
                    smooth_Y = 0.85 * smooth_Y + 0.15 * Y
                    smooth_Z = 0.85 * smooth_Z + 0.15 * Z
                X, Y, Z = smooth_X, smooth_Y, smooth_Z

                Xp = X - OFFSET_X
                Yp = Y - OFFSET_Y
                Zp = Z - OFFSET_Z

                pan_deg = 90.0 - math.degrees(math.atan2(Xp, Zp))
                tilt_deg = 90.0 - math.degrees(math.atan2(Yp, math.hypot(Xp, Zp)))
                pointer = True

                status_text = f"TRACKING: {nama}"
                coord_text = f"3D: ({X:.2f}, {Y:.2f}, {Z:.2f}) m | Jarak: {Z*100:.0f} cm"
                angle_text = f"Pan: {pan_deg:.1f} deg | Tilt: {tilt_deg:.1f} deg"
            else:
                smooth_X, smooth_Y, smooth_Z = None, None, None
                status_text = f"SAFE STATE ({nama} - DEPTH INVALID)"
        else:
            smooth_X, smooth_Y, smooth_Z = None, None, None

        if time.time() - last_send > 0.1:
            kirim_arduino(pan_deg, tilt_deg, pointer)
            last_send = time.time()

        cv2.rectangle(l, (0, 0), (W, 75), (20, 20, 20), -1)
        cv2.putText(l, status_text, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
        cv2.putText(l, coord_text, (10, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(l, angle_text, (10, 66), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)

        cv2.imshow("UAS Stereo Pan-Tilt Pointer", cv2.resize(l, (960, 540)))
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    kirim_arduino(90, 90, False)
    p_l.terminate()
    p_r.terminate()
    cv2.destroyAllWindows()
    if ard is not None:
        ard.close()
