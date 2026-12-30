from pathlib import Path

import cv2
import numpy as np

from src.config import (
    BOOK_LOWE_RATIO,
    BOOK_MATCH_THRESHOLD,
    BOOK_MIN_QUAD_AREA,
    BOOK_REFERENCE_PATH,
    BOOK_SIFT_NFEATURES,
    FAVORITE_BOOK_PATH,
)


class BookVerifier:
    """SIFT + RANSAC homography matcher comparing webcam frames to the reference book cover."""

    def __init__(self, reference_path: Path | None = None) -> None:
        self._explicit_path: Path | None = reference_path
        self._sift: cv2.SIFT = cv2.SIFT_create(nfeatures=BOOK_SIFT_NFEATURES)
        self._clahe: cv2.CLAHE = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        self._matcher: cv2.BFMatcher = cv2.BFMatcher(cv2.NORM_L2, crossCheck=False)
        self._loaded_path: Path | None = None
        self._ref_mtime: float | None = None
        self._ref_shape: tuple[int, int] | None = None
        self._ref_keypoints: tuple[cv2.KeyPoint, ...] | None = None
        self._ref_descriptors: np.ndarray | None = None

    def _active_reference_path(self) -> Path:
        if self._explicit_path is not None:
            return self._explicit_path
        return BOOK_REFERENCE_PATH if BOOK_REFERENCE_PATH.exists() else FAVORITE_BOOK_PATH

    def _preprocess(self, bgr_image: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
        max_dim = max(gray.shape[:2])
        if max_dim > 640:
            scale = 640.0 / max_dim
            gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        return self._clahe.apply(gray)

    def _ensure_reference_loaded(self) -> None:
        path = self._active_reference_path()
        if not path.exists():
            self._loaded_path = None
            self._ref_mtime = None
            self._ref_shape = None
            self._ref_keypoints = None
            self._ref_descriptors = None
            return

        mtime = path.stat().st_mtime
        if self._loaded_path == path and self._ref_mtime == mtime and self._ref_descriptors is not None:
            return

        ref_img = cv2.imread(str(path), cv2.IMREAD_COLOR)
        if ref_img is None:
            self._ref_descriptors = None
            return

        processed = self._preprocess(ref_img)
        keypoints, descriptors = self._sift.detectAndCompute(processed, None)
        self._loaded_path = path
        self._ref_mtime = mtime
        self._ref_shape = (processed.shape[0], processed.shape[1])
        self._ref_keypoints = keypoints
        self._ref_descriptors = descriptors

    def verify_frame(self, image_bytes: bytes) -> dict[str, int | bool]:
        self._ensure_reference_loaded()
        if (
            self._ref_descriptors is None
            or len(self._ref_descriptors) < 2
            or self._ref_keypoints is None
            or self._ref_shape is None
        ):
            return {
                "verified": False,
                "good_matches": 0,
                "threshold": BOOK_MATCH_THRESHOLD,
                "confidence_pct": 0,
            }

        buf = np.frombuffer(image_bytes, dtype=np.uint8)
        frame = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        if frame is None:
            return {
                "verified": False,
                "good_matches": 0,
                "threshold": BOOK_MATCH_THRESHOLD,
                "confidence_pct": 0,
            }

        processed = self._preprocess(frame)
        frame_keypoints, frame_descriptors = self._sift.detectAndCompute(processed, None)
        if frame_descriptors is None or len(frame_descriptors) < 2:
            return {
                "verified": False,
                "good_matches": 0,
                "threshold": BOOK_MATCH_THRESHOLD,
                "confidence_pct": 0,
            }

        knn_matches = self._matcher.knnMatch(self._ref_descriptors, frame_descriptors, k=2)
        good = []
        for pair in knn_matches:
            if len(pair) == 2:
                m, n = pair
                if m.distance < BOOK_LOWE_RATIO * n.distance:
                    good.append(m)

        inliers = 0
        quad_ok = False
        if len(good) >= 8:
            src_pts = np.float32([self._ref_keypoints[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
            dst_pts = np.float32([frame_keypoints[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
            H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
            if mask is not None and H is not None:
                inliers = int(mask.sum())
                # Verify projected cover corners form a non-degenerate convex quad.
                rh, rw = self._ref_shape
                corners = np.float32([[0, 0], [rw, 0], [rw, rh], [0, rh]]).reshape(-1, 1, 2)
                proj = cv2.perspectiveTransform(corners, H)
                area = abs(cv2.contourArea(proj))
                quad_ok = bool(cv2.isContourConvex(proj.astype(np.int32)) and area >= BOOK_MIN_QUAD_AREA)

        verified = quad_ok and inliers >= BOOK_MATCH_THRESHOLD
        confidence_pct = min(100, int((inliers / BOOK_MATCH_THRESHOLD) * 100)) if quad_ok else 0
        return {
            "verified": verified,
            "good_matches": inliers,
            "threshold": BOOK_MATCH_THRESHOLD,
            "confidence_pct": confidence_pct,
        }
