"""Pipeline ekstraksi 51 landmark wajah dan 29 fitur simetri (Parra-Dominguez et al., 2021)."""

import cv2
import numpy as np

try:
    import dlib
    DLIB_AVAILABLE = True
except ImportError:
    dlib = None
    DLIB_AVAILABLE = False

KEEP_51 = [0, 8, 16] + list(range(17, 28)) + list(range(31, 68))


def dist(p1, p2):
    """Jarak Euclidean (Persamaan 4 jurnal)."""
    return float(np.linalg.norm(p1 - p2))


def angle_abs(pa, pb):
    """Sudut absolut garis pa-pb terhadap sumbu vertikal (Persamaan 1 jurnal)."""
    dx, dy = pa[0] - pb[0], pa[1] - pb[1]
    return float(abs(np.arctan2(dx, dy) * 180.0 / np.pi))


def slope(pa, pb):
    """Gradien garis (Persamaan 3 jurnal), epsilon 1e-6 jika dx = 0."""
    dx = pa[0] - pb[0]
    return float((pa[1] - pb[1]) / (dx if dx != 0 else 1e-6))


def max_ratio(v1, v2):
    """Rasio simetri maksimum (>= 1.0), 0.0 jika salah satu <= 0."""
    return float(max(v1 / v2, v2 / v1) if (v1 > 0 and v2 > 0) else 0.0)


def bagi(a, d):
    """Normalisasi a / d, 0.0 jika pembagi <= 0."""
    return float(a / d if d > 0 else 0.0)


def perimeter(pts_list):
    """Keliling poligon tertutup (Persamaan 5 jurnal)."""
    total = 0.0
    for i in range(len(pts_list)):
        total += dist(pts_list[i], pts_list[(i + 1) % len(pts_list)])
    return float(total)


def extract_eyebrows(p):
    """Fitur alis f0 - f6 (Table 1 jurnal)."""
    L = np.mean([dist(p[i], p[0]) for i in range(17, 22)])
    M = np.mean([dist(p[i], p[16]) for i in range(22, 27)])
    return [
        angle_abs(p[17], p[26]),
        angle_abs(p[19], p[24]),
        angle_abs(p[21], p[22]),
        max_ratio(L, M),
        slope(p[17], p[26]),
        slope(p[19], p[24]),
        slope(p[21], p[22]),
    ]


def extract_eyes(p):
    """Fitur mata f7 - f13 (Table 1 jurnal)."""
    Bl, Br = dist(p[36], p[39]), dist(p[42], p[45])
    D, E = dist(p[36], p[0]), dist(p[45], p[16])
    H, I = dist(p[36], p[31]), dist(p[45], p[35])
    Nl, Nr = dist(p[37], p[41]), dist(p[38], p[40])
    Ol, Or = dist(p[43], p[47]), dist(p[44], p[46])
    N, O = (Nl + Nr) / 2.0, (Ol + Or) / 2.0
    return [
        angle_abs(p[36], p[45]),
        max_ratio(Bl, Br),
        max_ratio(D, E),
        max_ratio(H, I),
        max_ratio(N, O),
        max_ratio(Nl, Or),
        max_ratio(Nr, Ol),
    ]


def extract_mouth(p):
    """Fitur mulut f14 - f21 (Table 1 jurnal)."""
    A = dist(p[0], p[16])
    F, G = dist(p[36], p[51]), dist(p[45], p[51])
    Pl, Pu = dist(p[49], p[59]), dist(p[50], p[58])
    Qu, Ql = dist(p[52], p[56]), dist(p[53], p[55])
    Vl, Vr, W = dist(p[48], p[51]), dist(p[54], p[51]), dist(p[48], p[54])
    Wl = perimeter([p[48], p[49], p[50], p[51], p[57], p[58], p[59]])
    Wr = perimeter([p[51], p[52], p[53], p[54], p[55], p[56], p[57]])
    return [
        angle_abs(p[48], p[54]),
        max_ratio(F, G),
        max_ratio(Pl, Ql),
        max_ratio(Pu, Qu),
        max(bagi(Vl, A), bagi(Vr, A)),
        max(bagi(Pl, W), bagi(Ql, W)),
        max(bagi(Pu, W), bagi(Qu, W)),
        max(bagi(Wl, W), bagi(Wr, W)),
    ]


def extract_nose_combined(p):
    """Fitur hidung & relasi global f22 - f28 (Table 1 jurnal)."""
    A = dist(p[0], p[16])
    C = dist(p[51], p[8])
    J, K = dist(p[31], p[51]), dist(p[35], p[51])
    R, S = dist(p[20], p[8]), dist(p[23], p[8])
    T, U = dist(p[19], p[8]), dist(p[24], p[8])
    X = dist(p[33], p[51])
    return [
        angle_abs(p[31], p[35]),
        angle_abs(p[27], p[57]),
        max_ratio(J, K),
        max(bagi(T, A), bagi(U, A)),
        max(bagi(R, A), bagi(S, A)),
        bagi(C, A),
        bagi(X, A),
    ]


def ekstrak_29_fitur(pts):
    """Gabungan f0 - f28 dari dict {nomor dlib: [x, y]}."""
    return extract_eyebrows(pts) + extract_eyes(pts) + extract_mouth(pts) + extract_nose_combined(pts)


def process_image(image_path, detector, predictor):
    """Deteksi wajah, 68 landmark, pelurusan kepala, dan kembalikan 102 koordinat (51 titik) atau None."""
    if not DLIB_AVAILABLE or detector is None or predictor is None:
        raise RuntimeError("dlib atau shape_predictor_68_face_landmarks.dat belum tersedia.")

    img = cv2.imread(image_path)
    if img is None:
        return None

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    H, W = gray.shape
    sf = W / 200.0
    resized = cv2.resize(gray, (200, max(1, int(H / sf))))

    rects = detector(resized, 1)
    if len(rects) == 0:
        return None

    r = rects[0]
    orig_rect = dlib.rectangle(
        int(r.left() * sf),
        int(r.top() * sf),
        int(r.right() * sf),
        int(r.bottom() * sf),
    )

    shape = predictor(gray, orig_rect)
    pts_68 = np.array([[shape.part(i).x, shape.part(i).y] for i in range(68)], dtype=np.float32)

    p_left, p_right = pts_68[0], pts_68[16]
    dx, dy = p_left[0] - p_right[0], p_left[1] - p_right[1]
    angle = np.arctan2(dy, dx) * 180.0 / np.pi
    correction_angle = angle - 180.0 if angle > 0 else angle + 180.0
    M = cv2.getRotationMatrix2D((float(p_left[0]), float(p_left[1])), correction_angle, 1.0)
    rotated_68 = np.hstack([pts_68, np.ones((68, 1), dtype=np.float32)]).dot(M.T)

    return rotated_68[KEEP_51].flatten()
