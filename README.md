# 🎓 AI-Based Proctoring & Behaviour Monitoring System
### B.Tech Final Year Major Project — Computer Science & Engineering

---

## 📋 Project Abstract

The rapid growth of online education has created an urgent need for reliable, automated exam monitoring solutions. Traditional invigilation is resource-intensive and impossible to scale for remote examinations. This project presents **ProctorAI**, an AI-powered web-based proctoring system that monitors student behaviour in real-time during online examinations.

The system uses **MediaPipe** for robust face detection and head-pose estimation, a **lightweight contour-based algorithm** for mobile phone detection (with an optional **YOLOv8** upgrade path), and the browser's **Page Visibility API** for tab-switch detection. All suspicious events are logged with timestamps in a **SQLite database**, and an automated misconduct report is generated at the end of each exam session. An **admin dashboard** allows invigilators to monitor all sessions and review logs.

**Key achievements:**
- Real-time face count monitoring (no face / multiple faces)
- Head-pose estimation to detect students looking away
- Mobile phone detection without requiring a GPU
- Browser-level tab-switch tracking
- Professional UI suitable for live demo and deployment
- Runs entirely on a standard laptop with a built-in webcam

---

## 🎯 Problem Statement

Online examinations face a fundamental integrity challenge: without physical supervision, students can easily engage in malpractice by consulting unauthorised resources, using mobile phones, or getting help from others present in the room. Manual online invigilation (via video call) is impractical at scale and subject to human fatigue. There exists a need for an **automated, always-on, AI-driven system** that:

1. Detects and flags suspicious behaviour in real time
2. Maintains a tamper-proof log of all incidents
3. Generates actionable reports for human review
4. Runs on commodity hardware without specialist GPU infrastructure

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     CLIENT BROWSER                       │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │  login.html │  │  exam.html   │  │  admin.html   │  │
│  │             │  │  ┌─────────┐ │  │  report.html  │  │
│  │  Student    │  │  │Webcam   │ │  │               │  │
│  │  Auth Form  │  │  │Preview  │ │  │  Dashboard    │  │
│  │             │  │  │(MJPEG)  │ │  │  Logs Table   │  │
│  └──────┬──────┘  │  └─────────┘ │  └───────┬───────┘  │
│         │         │  Status Cards│           │          │
│         │         │  Warning Log │           │          │
│         │         │  script.js   │           │          │
│         │         └──────┬───────┘           │          │
└─────────┼────────────────┼───────────────────┼──────────┘
          │  POST /login   │  GET/POST APIs     │  GET /admin
          ▼                ▼                    ▼
┌─────────────────────────────────────────────────────────┐
│                   FLASK BACKEND (app.py)                  │
│                                                          │
│  Routes:  /login  /exam  /video_feed  /detection_status  │
│           /log_warning  /end_exam  /report  /admin       │
│                                                          │
│  ┌────────────────────────────────────────────────────┐  │
│  │              BACKGROUND CAMERA THREAD              │  │
│  │                                                    │  │
│  │  OpenCV       →  BGR Frame                         │  │
│  │  VideoCapture     │                                │  │
│  │                   ▼                                │  │
│  │             analyse_frame()                        │  │
│  │             ┌──────────────────────────────────┐   │  │
│  │             │ MediaPipe FaceDetection           │   │  │
│  │             │ → face_count                     │   │  │
│  │             │                                  │   │  │
│  │             │ MediaPipe FaceMesh               │   │  │
│  │             │ → head pose → looking_away       │   │  │
│  │             │                                  │   │  │
│  │             │ Contour Heuristic / YOLOv8n      │   │  │
│  │             │ → phone_detected                 │   │  │
│  │             └──────────────────────────────────┘   │  │
│  │                   │                                │  │
│  │             Annotated JPEG → MJPEG Stream           │  │
│  │             Detection Dict → /detection_status     │  │
│  └────────────────────────────────────────────────────┘  │
│                                                          │
│  ┌─────────────────────┐  ┌──────────────────────────┐  │
│  │    SQLite DB         │  │  Flask Session (cookie)  │  │
│  │  exam_sessions       │  │  session_id, name, roll  │  │
│  │  proctoring_logs     │  │                          │  │
│  └─────────────────────┘  └──────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### Data Flow Summary
1. Student fills login form → Flask creates `exam_sessions` record → session cookie set
2. Exam page loads → JS calls `/start_camera` → background thread opens webcam
3. `<img src="/video_feed">` receives MJPEG stream from Flask generator
4. JS polls `/detection_status` every 1 second → updates status cards
5. On any violation, JS calls `POST /log_warning` → stored in `proctoring_logs`
6. Tab switch detected by `visibilitychange` event → logged the same way
7. Student clicks End Exam → `POST /end_exam` → redirected to `/report/<id>`
8. Admin visits `/admin` to see all sessions and click through to reports

---

## 📁 Folder Structure

```
ai-proctoring-system/
│
├── app.py                 ← Main Flask application (all routes + CV logic)
├── requirements.txt       ← Python dependencies
├── database.db            ← Auto-created SQLite database
├── README.md              ← This file
│
├── static/
│   ├── style.css          ← Full UI stylesheet (dark tech theme)
│   └── script.js          ← Exam page JS (polling, tab detection, warnings)
│
├── templates/
│   ├── login.html         ← Student login / consent page
│   ├── exam.html          ← Live exam page with webcam + question paper
│   ├── admin.html         ← Admin dashboard (all sessions)
│   └── report.html        ← Per-session misconduct report
│
└── models/
    └── yolo_detector.py   ← Optional YOLOv8 phone detector (plug-in)
```

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.9 – 3.11 (recommended: 3.10)
- A working webcam
- pip
- Git (optional)

### Step 1 — Clone / Download
```bash
git clone https://github.com/yourrepo/ai-proctoring-system.git
cd ai-proctoring-system
```
Or simply unzip the project folder.

### Step 2 — Create Virtual Environment (Recommended)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3 — Install Dependencies
```bash
pip install -r requirements.txt
```
Expected install time: 2–5 minutes (MediaPipe ~100 MB).

### Step 4 — Run the Application
```bash
python app.py
```
You should see:
```
═══════════════════════════════════════════════════════
 AI-Based Proctoring & Behaviour Monitoring System
═══════════════════════════════════════════════════════
 Open  →  http://127.0.0.1:5000
 Admin →  http://127.0.0.1:5000/admin
═══════════════════════════════════════════════════════
```

### Step 5 — Open in Browser
- **Student Login:** http://127.0.0.1:5000
- **Admin Dashboard:** http://127.0.0.1:5000/admin

---

## 🧪 Sample Test Instructions

### Test Case 1 — Normal Exam Flow
1. Open http://localhost:5000
2. Enter: Name = `Test Student`, Roll = `21CS001`, Exam = `CS301-TEST`
3. Check the consent checkbox and click **Proceed to Exam**
4. Allow webcam access if prompted
5. Sit in front of webcam — you should see green "OK" status
6. Click **End Exam & Submit** → confirm → view report

### Test Case 2 — No Face Detection
1. Start an exam session
2. Move out of webcam view or cover the camera
3. Observe: face card turns red, warning appears in log, banner shows
4. Return to view — status returns to green

### Test Case 3 — Multiple Faces
1. Ask another person to sit beside you in the webcam view
2. System should detect 2+ faces and log a warning

### Test Case 4 — Looking Away
1. Turn your head sharply to the left or right
2. System should flag "looking away" after ~1–2 seconds

### Test Case 5 — Phone Detection
1. Hold a mobile phone in front of the camera
2. System should detect a rectangular object and flag it

### Test Case 6 — Tab Switch
1. During the exam, press Ctrl+T to open a new tab
2. Switch back — you'll see the "Tab Switch Detected!" modal
3. Click "Return to Exam" and check the warning log

### Test Case 7 — Admin Dashboard
1. After running one or more exam sessions, visit http://localhost:5000/admin
2. You'll see all sessions with warning counts colour-coded
3. Click **View** to see detailed logs, **Report** for the full report

---

## 🔧 Common Error Fixes

### Error: `ModuleNotFoundError: No module named 'mediapipe'`
```bash
pip install mediapipe
# On Apple Silicon (M1/M2):
pip install mediapipe-silicon
```

### Error: `cv2.error: (-215) … camera index out of range`
- Check that your webcam is connected and not used by another app
- Try changing the camera index in `app.py`:
  ```python
  cap = cv2.VideoCapture(1)  # Try index 1, 2, etc.
  ```

### Error: `Address already in use`
```bash
# Find and kill the process using port 5000
# Windows:
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# macOS/Linux:
lsof -ti:5000 | xargs kill -9
```

### Error: `ImportError: DLL load failed` (Windows, OpenCV)
```bash
pip uninstall opencv-python
pip install opencv-python-headless
```

### Webcam shows black/frozen on exam page
- Ensure no other application (Teams, Zoom, etc.) is using the webcam
- Restart the Flask server
- Try refreshing the exam page

### MediaPipe warnings about protobuf
```bash
pip install protobuf==3.20.3
```

### Optional: Enable YOLOv8 Phone Detection
```bash
pip install ultralytics
```
Then in `app.py`, replace the phone detection line (search for `detect_phone_heuristic`) with:
```python
from models.yolo_detector import detect_phone_yolo
result["phone_detected"] = detect_phone_yolo(frame)
```

---

## 🔭 Future Scope

1. **Audio Monitoring** — Detect background voices using Web Audio API + ML classification
2. **Gaze Tracking** — Finer-grained eye tracking using dlib or MediaPipe Iris to detect screen-reading patterns
3. **Keystroke Analytics** — Unusual typing patterns (e.g., sudden bursts suggesting copy-paste) could be flagged
4. **Browser Lockdown Extension** — A Chrome extension that restricts navigation, disables right-click, and monitors all browser events
5. **Cloud Deployment** — Docker containerisation + AWS/GCP deployment for multi-student concurrent exams
6. **WebRTC P2P Streaming** — Replace MJPEG with WebRTC for lower latency and end-to-end encryption
7. **Face Recognition** — Verify that the logged-in student is the person actually appearing on camera
8. **AI Report Scoring** — Train a classifier on historical exam data to produce a more calibrated misconduct score
9. **Multi-Camera Support** — Allow students to connect a second mobile camera as a room-view
10. **Integration with LMS** — Direct integration with Moodle, Google Classroom, or custom LMS via API

---

## ❓ Viva Questions & Answers

**Q1: What is the main purpose of this project?**
A: To automate exam invigilation using computer vision and AI, detecting suspicious behaviours like absence of face, multiple people, head movement away from screen, mobile phone use, and browser tab switching — and logging all events for human review.

**Q2: Which face detection library did you use and why?**
A: MediaPipe's FaceDetection model. It is lightweight (~2 MB model), runs at 30+ fps on CPU, provides bounding boxes and keypoints, and has a Python API. Alternatives like dlib or OpenCV Haar Cascades were considered but MediaPipe provides better accuracy on off-axis faces.

**Q3: How does head-pose / looking-away detection work?**
A: We use MediaPipe FaceMesh to extract 468 facial landmarks. We take three specific points: the nose tip (landmark 1) and both ear landmarks (234 and 454). We compute the horizontal offset of the nose from the midpoint of the ears, normalised by the face width. If this offset exceeds a 25% threshold, we classify the student as looking away.

**Q4: How does phone detection work without YOLO?**
A: We apply Gaussian blur and Canny edge detection to the frame, then find contours. We filter contours by area (must be >3% of frame area) and check the aspect ratio of the minimum-area bounding rectangle. A phone has an aspect ratio of ~1.5 to 2.8 (portrait). This is a heuristic and has false positives, but is sufficient for demonstration and runs at full speed on CPU.

**Q5: How does tab-switch detection work?**
A: Using the browser's Page Visibility API. We attach an event listener to the `visibilitychange` event on the document. When `document.hidden` becomes `true`, the student has switched away from the exam tab. This event fires reliably in all modern browsers and cannot be bypassed by simply moving the mouse.

**Q6: What database do you use and why SQLite?**
A: SQLite. For a prototype/single-server application, SQLite has zero configuration, no separate server process, stores data in a single file, and is included in Python's standard library. For production scale (100s of concurrent students), we would migrate to PostgreSQL.

**Q7: How is the video streamed from backend to browser?**
A: Using MJPEG (Motion JPEG) streaming. The Flask route `/video_feed` returns a `multipart/x-mixed-replace` response. The background thread continuously encodes frames as JPEG and pushes them into a shared bytes buffer. The browser's `<img>` tag natively renders this as a video stream.

**Q8: What is the MJPEG alternative and why not WebRTC?**
A: WebRTC provides peer-to-peer encrypted video with lower latency and better compression (H.264). However, it requires a STUN/TURN server, ICE negotiation, and significantly more complex JavaScript. MJPEG is simpler to implement for a prototype and sufficient for a local network demo.

**Q9: How do you prevent false positives in warning logging?**
A: We implement a per-warning-type cooldown mechanism. Each warning type has a 5-second cooldown stored in a JavaScript object. If the same violation is continuously detected, it is only logged once every 5 seconds, preventing hundreds of redundant log entries.

**Q10: What are the privacy and ethical concerns?**
A: Key concerns include (a) informed consent — students must consent to monitoring; (b) data minimisation — we store logs, not video recordings; (c) bias — facial recognition systems can underperform on darker skin tones; we use detection not recognition; (d) false positives causing unjust penalties — our system explicitly disclaims that all AI flags require human review before action. GDPR compliance would require data deletion capabilities and privacy notices.

**Q11: How would you deploy this for 1000 concurrent students?**
A: Replace the single-process Flask app with a production WSGI server (Gunicorn + Nginx). Move video processing to a separate worker service. Use Redis for shared detection state between workers. Replace SQLite with PostgreSQL. Use WebRTC for video instead of MJPEG. Add load balancing and horizontal scaling on cloud infrastructure.

**Q12: What is the time complexity of the face detection?**
A: MediaPipe's BlazeFace model is designed for real-time use. It runs a single-shot detector on a scaled-down image (~128×128) for initial detection, then refines on the original. The complexity is O(1) per frame (no loops over regions), making it suitable for 30 fps on CPU.

---

## 👥 Team & Credits

- **Project Title:** AI-Based Proctoring & Behaviour Monitoring System
- **Technology Stack:** Python, Flask, OpenCV, MediaPipe, SQLite, HTML/CSS/JS
- **Libraries:** flask, opencv-python, mediapipe, numpy

---

## 📄 License

This project is submitted as a B.Tech Final Year Major Project. All code is original work by the submitting student(s). Libraries used are open-source under their respective licenses (Apache 2.0, BSD, MIT).

---

*ProctorAI v1.0 — B.Tech Final Year Project Submission*
