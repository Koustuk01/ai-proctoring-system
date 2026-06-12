"""
models/yolo_detector.py
========================
Optional YOLOv8 Phone Detector
================================
This module provides an OPTIONAL, drop-in replacement for the lightweight
heuristic phone detector in app.py.

HOW TO ENABLE:
1. Install ultralytics:  pip install ultralytics
2. The first run downloads yolov8n.pt (~6 MB) automatically.
3. In app.py, replace:
       result["phone_detected"] = detect_phone_heuristic(frame)
   with:
       from models.yolo_detector import detect_phone_yolo
       result["phone_detected"] = detect_phone_yolo(frame)

COCO class ID for "cell phone" is 67.

NOTE: YOLOv8n (nano) runs at ~30 fps on CPU on a mid-range laptop.
      YOLOv8s (small) is slightly more accurate but ~2× slower.
"""

# ── Lazy import so the app doesn't crash if ultralytics isn't installed ──
_model = None

def _load_model():
    global _model
    if _model is None:
        try:
            from ultralytics import YOLO
            _model = YOLO("yolov8n.pt")   # Downloads on first use (~6 MB)
            print("[YOLO] YOLOv8n model loaded.")
        except ImportError:
            print("[YOLO] ultralytics not installed. Using heuristic detector.")
            _model = False   # Sentinel: don't retry
    return _model


def detect_phone_yolo(frame) -> bool:
    """
    Detect a mobile phone in a BGR frame using YOLOv8.

    Args:
        frame: OpenCV BGR numpy array

    Returns:
        True if a cell phone (COCO class 67) is detected with conf > 0.45
    """
    model = _load_model()
    if not model:
        # Fallback if YOLO unavailable
        return False

    results = model(frame, verbose=False, conf=0.45, classes=[67])
    for r in results:
        if len(r.boxes) > 0:
            return True
    return False
