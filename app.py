from flask import Flask, render_template, request, jsonify, Response, redirect, url_for, session
import cv2
import numpy as np
import sqlite3
import datetime
import threading
import time

app = Flask(__name__)
app.secret_key = "proctoring_secret_key_2024"

# Face Detection Setup
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

DB_PATH = "database.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS exam_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT,
            roll_number TEXT,
            exam_id TEXT,
            start_time TEXT,
            end_time TEXT,
            status TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS proctoring_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            warning_type TEXT,
            description TEXT,
            timestamp TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

latest_frame_bytes = None
frame_lock = threading.Lock()

latest_detection = {
    "face_count": 0,
    "looking_away": False,
    "phone_detected": False,
    "status": "ok"
}

detection_lock = threading.Lock()

camera = None
camera_lock = threading.Lock()

def detect_phone_heuristic(frame):
    h, w = frame.shape[:2]
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 50, 150)

    contours, _ = cv2.findContours(
        edges,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    frame_area = h * w

    for cnt in contours:
        area = cv2.contourArea(cnt)

        if area < frame_area * 0.03:
            continue

        rect = cv2.minAreaRect(cnt)
        (_, _), (rw, rh), _ = rect

        if rw == 0 or rh == 0:
            continue

        aspect = max(rw, rh) / min(rw, rh)

        if 1.5 <= aspect <= 2.8:
            return True

    return False

def is_looking_away(face_box, frame_w):
    x, y, w, h = face_box

    face_center_x = x + w / 2
    frame_center_x = frame_w / 2

    offset = abs(face_center_x - frame_center_x) / frame_w

    return offset > 0.22

def analyse_frame(frame):

    h, w = frame.shape[:2]

    result = {
        "face_count": 0,
        "looking_away": False,
        "phone_detected": False,
        "status": "ok"
    }

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(80, 80)
    )

    face_count = len(faces)
    result["face_count"] = face_count

    for (x, y, fw, fh) in faces:

        cv2.rectangle(
            frame,
            (x, y),
            (x + fw, y + fh),
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            "Face",
            (x, y - 8),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 255, 0),
            2
        )

    if face_count == 1:
        result["looking_away"] = is_looking_away(faces[0], w)

    result["phone_detected"] = detect_phone_heuristic(frame)

    if face_count == 0:
        result["status"] = "no_face"

        cv2.putText(
            frame,
            "NO FACE DETECTED",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            2
        )

    elif face_count > 1:

        result["status"] = "multiple_faces"

        cv2.putText(
            frame,
            f"MULTIPLE FACES: {face_count}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            2
        )

    elif result["looking_away"]:

        result["status"] = "looking_away"

        cv2.putText(
            frame,
            "LOOKING AWAY",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 165, 255),
            2
        )

    elif result["phone_detected"]:

        result["status"] = "phone_detected"

        cv2.putText(
            frame,
            "PHONE DETECTED",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            2
        )

    else:

        result["status"] = "ok"

        cv2.putText(
            frame,
            "OK",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

    return frame, result

def camera_thread():

    global latest_frame_bytes
    global latest_detection
    global camera

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Cannot open webcam")
        return

    while True:

        with camera_lock:
            if camera == "stop":
                break

        ret, frame = cap.read()

        if not ret:
            continue

        frame, detection = analyse_frame(frame)

        _, jpeg = cv2.imencode(".jpg", frame)

        with frame_lock:
            latest_frame_bytes = jpeg.tobytes()

        with detection_lock:
            latest_detection = detection

        time.sleep(0.03)

    cap.release()

def start_camera():
    global camera

    with camera_lock:
        camera = "running"

    t = threading.Thread(
        target=camera_thread,
        daemon=True
    )

    t.start()

def stop_camera():
    global camera

    with camera_lock:
        camera = "stop"

def generate_frames():

    while True:

        with frame_lock:
            frame = latest_frame_bytes

        if frame is None:
            time.sleep(0.05)
            continue

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' +
            frame +
            b'\r\n'
        )

@app.route("/")
def index():
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        name = request.form.get("student_name")
        roll = request.form.get("roll_number")
        exam_id = request.form.get("exam_id")

        conn = get_db()

        c = conn.cursor()

        c.execute("""
            INSERT INTO exam_sessions
            (student_name, roll_number, exam_id, start_time, status)
            VALUES (?, ?, ?, ?, ?)
        """, (
            name,
            roll,
            exam_id,
            datetime.datetime.now().isoformat(),
            "active"
        ))

        session_id = c.lastrowid

        conn.commit()
        conn.close()

        session["session_id"] = session_id
        session["student_name"] = name
        session["roll_number"] = roll
        session["exam_id"] = exam_id

        return redirect(url_for("exam"))

    return render_template("login.html")

@app.route("/exam")
def exam():

    if "session_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "exam.html",
        student_name=session.get("student_name"),
        roll_number=session.get("roll_number"),
        exam_id=session.get("exam_id")
    )

@app.route("/video_feed")
def video_feed():

    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

@app.route("/start_camera", methods=["POST"])
def api_start_camera():

    start_camera()

    return jsonify({
        "status": "ok"
    })

@app.route("/stop_camera", methods=["POST"])
def api_stop_camera():

    stop_camera()

    return jsonify({
        "status": "ok"
    })

@app.route("/detection_status")
def detection_status():

    with detection_lock:
        data = dict(latest_detection)

    return jsonify(data)

@app.route("/log_warning", methods=["POST"])
def log_warning():

    if "session_id" not in session:
        return jsonify({"error": "Not authenticated"}), 401

    data = request.get_json()

    conn = get_db()

    conn.execute("""
        INSERT INTO proctoring_logs
        (session_id, warning_type, description, timestamp)
        VALUES (?, ?, ?, ?)
    """, (
        session["session_id"],
        data.get("warning_type"),
        data.get("description"),
        datetime.datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()

    return jsonify({"status": "logged"})

@app.route("/end_exam", methods=["POST"])
def end_exam():

    stop_camera()

    return jsonify({
        "status": "ok"
    })

@app.route("/admin")
def admin():

    conn = get_db()

    sessions = conn.execute("""
        SELECT * FROM exam_sessions
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin.html",
        sessions=[dict(s) for s in sessions]
    )

if __name__ == "__main__":

    print("=" * 55)
    print(" AI-Based Proctoring & Behaviour Monitoring System")
    print("=" * 55)
    print(" Open  ?  http://127.0.0.1:5000")
    print(" Admin ?  http://127.0.0.1:5000/admin")
    print("=" * 55)

    app.run(
        debug=True,
        threaded=True,
        host="0.0.0.0",
        port=5000
    )
