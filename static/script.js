/**
 * ProctorAI – Exam Page JavaScript
 * ===================================
 * Handles:
 *  1. Camera initialisation (calls /start_camera on the backend)
 *  2. Polling /detection_status every 1 s and updating UI
 *  3. Tab-switch detection via Page Visibility API
 *  4. Warning logging via POST /log_warning
 *  5. Exam timer
 *  6. End-exam flow
 *
 * All communication with the Flask backend is done via fetch().
 */

'use strict';

/* ── State ── */
let warningCount    = 0;
let examStartTime   = null;
let timerInterval   = null;
let pollingInterval = null;
let lastStatus      = '';         // Debounce: only log when status changes
let cooldowns       = {};         // Per-type cooldown timestamps (ms)
const COOLDOWN_MS   = 5000;       // 5-second cooldown per warning type

/* ── Debounce cooldown helper ── */
function canLog(type) {
  const now  = Date.now();
  const last = cooldowns[type] || 0;
  if (now - last > COOLDOWN_MS) {
    cooldowns[type] = now;
    return true;
  }
  return false;
}

/* ═══════════════════════════════════════════
   1. CAMERA & EXAM START
═══════════════════════════════════════════ */
async function startCamera() {
  try {
    const res  = await fetch('/start_camera', { method: 'POST' });
    const data = await res.json();
    console.log('[CAM]', data.message);
  } catch (err) {
    console.error('[CAM] Failed to start camera:', err);
  }
}

/* ═══════════════════════════════════════════
   2. EXAM TIMER
═══════════════════════════════════════════ */
function startTimer() {
  examStartTime = Date.now();
  timerInterval = setInterval(() => {
    const elapsed = Math.floor((Date.now() - examStartTime) / 1000);
    const h = String(Math.floor(elapsed / 3600)).padStart(2, '0');
    const m = String(Math.floor((elapsed % 3600) / 60)).padStart(2, '0');
    const s = String(elapsed % 60).padStart(2, '0');
    document.getElementById('examTimer').textContent = `${h}:${m}:${s}`;
  }, 1000);
}

/* ═══════════════════════════════════════════
   3. DETECTION STATUS POLLING
═══════════════════════════════════════════ */
function startPolling() {
  pollingInterval = setInterval(fetchDetectionStatus, 1000);
}

async function fetchDetectionStatus() {
  try {
    const res  = await fetch('/detection_status');
    const data = await res.json();
    updateUI(data);
    autoLogWarning(data);
  } catch (err) {
    console.warn('[POLL] Error:', err);
  }
}

/* ── Update UI cards based on detection result ── */
function updateUI(data) {
  const { face_count, looking_away, phone_detected, status } = data;
  const dot = document.getElementById('statusDot');

  /* Face card */
  const faceCard = document.getElementById('card-face');
  const faceVal  = document.getElementById('faceStatus');
  const faceInd  = document.getElementById('ind-face');

  if (face_count === 0) {
    setCard(faceCard, faceVal, faceInd, 'No Face!', 'alert');
    dot.className = 'nav-dot dot-alert';
  } else if (face_count > 1) {
    setCard(faceCard, faceVal, faceInd, `${face_count} Faces!`, 'alert');
    dot.className = 'nav-dot dot-alert';
  } else {
    setCard(faceCard, faceVal, faceInd, '1 Face ✓', 'ok');
  }

  /* Gaze card */
  const gazeCard = document.getElementById('card-gaze');
  const gazeVal  = document.getElementById('gazeStatus');
  const gazeInd  = document.getElementById('ind-gaze');
  if (looking_away) {
    setCard(gazeCard, gazeVal, gazeInd, 'Looking Away!', 'warn');
    if (dot.className !== 'nav-dot dot-alert') dot.className = 'nav-dot dot-warn';
  } else {
    setCard(gazeCard, gazeVal, gazeInd, face_count > 0 ? 'On Screen ✓' : '–', face_count > 0 ? 'ok' : '');
  }

  /* Phone card */
  const phoneCard = document.getElementById('card-phone');
  const phoneVal  = document.getElementById('phoneStatus');
  const phoneInd  = document.getElementById('ind-phone');
  if (phone_detected) {
    setCard(phoneCard, phoneVal, phoneInd, 'Detected! ⚠️', 'alert');
    dot.className = 'nav-dot dot-alert';
  } else {
    setCard(phoneCard, phoneVal, phoneInd, 'Not Detected', face_count > 0 ? 'ok' : '');
  }

  /* Set green dot if everything is fine */
  if (status === 'ok' && dot.className === 'nav-dot dot-ok') {
    dot.className = 'nav-dot dot-ok';
  } else if (status === 'ok') {
    dot.className = 'nav-dot dot-ok';
  }
}

function setCard(card, valEl, indEl, text, state) {
  valEl.textContent = text;
  card.className = `det-card ${state ? 'status-' + state : ''}`;
  indEl.className = `det-indicator ${state ? 'ind-' + state : ''}`;
}

/* ── Auto-log warnings with cooldown ── */
function autoLogWarning(data) {
  const { face_count, looking_away, phone_detected } = data;

  if (face_count === 0 && canLog('no_face')) {
    logWarning('no_face', 'No face detected in webcam frame');
  } else if (face_count > 1 && canLog('multiple_faces')) {
    logWarning('multiple_faces', `${face_count} faces detected simultaneously`);
  }

  if (looking_away && canLog('looking_away')) {
    logWarning('looking_away', 'Student appeared to look away from screen');
  }

  if (phone_detected && canLog('phone_detected')) {
    logWarning('phone_detected', 'Possible mobile phone detected in frame');
  }
}

/* ═══════════════════════════════════════════
   4. WARNING LOGGING
═══════════════════════════════════════════ */
async function logWarning(type, description) {
  warningCount++;
  updateWarningDisplay(type, description);

  try {
    await fetch('/log_warning', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ warning_type: type, description })
    });
  } catch (err) {
    console.warn('[WARN] Failed to log:', err);
  }
}

function updateWarningDisplay(type, description) {
  /* Update total counter */
  document.getElementById('totalWarnCount').textContent = warningCount;

  /* Show banner */
  const banner     = document.getElementById('warningBanner');
  const bannerText = document.getElementById('warningBannerText');
  const countBadge = document.getElementById('warningCount');
  banner.classList.add('visible');
  bannerText.textContent = `⚠️ ${description}`;
  countBadge.textContent = `${warningCount} warning${warningCount !== 1 ? 's' : ''}`;

  /* Add to warning log list */
  const list  = document.getElementById('warningLog');
  const empty = list.querySelector('.wlog-empty');
  if (empty) empty.remove();

  const now  = new Date().toLocaleTimeString();
  const item = document.createElement('li');
  const cls  = ['no_face','multiple_faces','phone_detected'].includes(type) ? 'wlog-alert' : 'wlog-warn';
  item.className = `wlog-item ${cls}`;
  item.innerHTML = `
    <span class="wlog-time">${now}</span>
    <span class="wlog-msg">${description}</span>
  `;
  list.appendChild(item);
  list.scrollTop = list.scrollHeight;
}

/* ═══════════════════════════════════════════
   5. TAB SWITCH DETECTION
   Uses the Page Visibility API (visibilitychange event).
   This is standard and works in all modern browsers.
═══════════════════════════════════════════ */
document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    /* Page is now hidden – student switched tab or minimised */
    logWarning('tab_switch', 'Student switched browser tab or minimised window');

    /* Update tab status card */
    const tabCard = document.getElementById('card-tab');
    const tabVal  = document.getElementById('tabStatus');
    const tabInd  = document.getElementById('ind-tab');
    setCard(tabCard, tabVal, tabInd, 'Tab Left!', 'warn');
    document.getElementById('statusDot').className = 'nav-dot dot-warn';

    /* Show modal when they return */
    // (modal shown on 'focus' event below)
  } else {
    /* Page is visible again */
    const tabCard = document.getElementById('card-tab');
    const tabVal  = document.getElementById('tabStatus');
    const tabInd  = document.getElementById('ind-tab');
    setCard(tabCard, tabVal, tabInd, 'Returned', 'ok');
    showTabModal();
  }
});

/* Also catch window blur as a secondary signal */
window.addEventListener('blur', () => {
  if (canLog('tab_switch_blur')) {
    logWarning('tab_switch', 'Window lost focus (possible tab switch or alt+tab)');
  }
});

function showTabModal() {
  const modal = document.getElementById('tabModal');
  if (modal) modal.style.display = 'flex';
}

function dismissTabWarning() {
  const modal = document.getElementById('tabModal');
  if (modal) modal.style.display = 'none';
}

/* ═══════════════════════════════════════════
   6. END EXAM FLOW
═══════════════════════════════════════════ */
function endExam() {
  document.getElementById('endModal').style.display = 'flex';
}

async function confirmEndExam() {
  /* Stop polling and timer */
  clearInterval(pollingInterval);
  clearInterval(timerInterval);

  document.getElementById('endModal').style.display = 'none';

  try {
    const res  = await fetch('/end_exam', { method: 'POST' });
    const data = await res.json();
    if (data.redirect) {
      window.location.href = data.redirect;
    }
  } catch (err) {
    console.error('[END] Error ending exam:', err);
    alert('Error ending exam. Please try again.');
  }
}

/* ═══════════════════════════════════════════
   7. INITIALISATION
═══════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', async () => {
  console.log('[PROCTOR] Exam page loaded. Initialising…');

  /* Start camera on backend */
  await startCamera();

  /* Give camera half a second to boot then start polling */
  setTimeout(() => {
    startPolling();
    startTimer();
    console.log('[PROCTOR] Monitoring active.');
  }, 500);

  /* Initial tab card state */
  const tabCard = document.getElementById('card-tab');
  const tabVal  = document.getElementById('tabStatus');
  const tabInd  = document.getElementById('ind-tab');
  setCard(tabCard, tabVal, tabInd, 'Active ✓', 'ok');
  document.getElementById('statusDot').className = 'nav-dot dot-ok';
});
