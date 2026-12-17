import cv2, numpy as np, glob, os

PATTERN = (7, 9)
SQUARE_SIZE = 0.020

obj = np.zeros((PATTERN[0]*PATTERN[1], 3), np.float32)
obj[:, :2] = np.mgrid[0:PATTERN[0], 0:PATTERN[1]].T.reshape(-1, 2)
obj *= SQUARE_SIZE

objpts, ptsL, ptsR = [], [], []
image_size = None
crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)

for lf in sorted(glob.glob('pairs/left_*.png')):
    rf = lf.replace('left_', 'right_')
    if not os.path.exists(rf): continue
    l, r = cv2.imread(lf, 0), cv2.imread(rf, 0)
    if l is None or r is None or l.shape != r.shape: continue
    size = (l.shape[1], l.shape[0])
    if image_size is not None and size != image_size: continue
    
    okL, cL = cv2.findChessboardCorners(l, PATTERN)
    okR, cR = cv2.findChessboardCorners(r, PATTERN)
    if not (okL and okR): continue
        
    cL = cv2.cornerSubPix(l, cL, (11, 11), (-1, -1), crit)
    cR = cv2.cornerSubPix(r, cR, (11, 11), (-1, -1), crit)
    objpts.append(obj.copy())
    ptsL.append(cL)
    ptsR.append(cR)
    image_size = size

print('Usable pairs:', len(objpts))
if len(objpts) < 12:
    raise RuntimeError('Jumlah foto valid kurang dari 12!')

errL, K1, D1, _, _ = cv2.calibrateCamera(objpts, ptsL, image_size, None, None)
errR, K2, D2, _, _ = cv2.calibrateCamera(objpts, ptsR, image_size, None, None)

rms, K1, D1, K2, D2, R, T, E, F = cv2.stereoCalibrate(
    objpts, ptsL, ptsR, K1, D1, K2, D2, image_size,
    flags=cv2.CALIB_FIX_INTRINSIC
)

R1, R2, P1, P2, Q, _, _ = cv2.stereoRectify(
    K1, D1, K2, D2, image_size, R, T, flags=cv2.CALIB_ZERO_DISPARITY, alpha=0
)

mapLx, mapLy = cv2.initUndistortRectifyMap(K1, D1, R1, P1, image_size, cv2.CV_32FC1)
mapRx, mapRy = cv2.initUndistortRectifyMap(K2, D2, R2, P2, image_size, cv2.CV_32FC1)

np.savez('stereo_calibration.npz', image_size=image_size,
         K1=K1, D1=D1, K2=K2, D2=D2, R=R, T=T, R1=R1, R2=R2, P1=P1, P2=P2, Q=Q,
         mapLx=mapLx, mapLy=mapLy, mapRx=mapRx, mapRy=mapRy)

print('Left RMS:', errL, 'Right RMS:', errR, 'Stereo RMS:', rms)
print('Baseline (m):', np.linalg.norm(T))
