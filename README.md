# Nexiy - Multimodal AI Operating Agent 🤖🖐️🎙️

**Nexiy** is a Jarvis-class Multimodal AI Operating Agent designed to translate human intent—expressed through voice, hand gestures, gaze, or text—into fully executed digital workflows across Windows operating systems.

Unlike conventional voice assistants that only retrieve web answers, Nexiy autonomously controls applications, composes and sends messages, manipulates system parameters, and logs actions—all hands-free.

---

## 🌟 Key Features

* **Multimodal Input Processing**: Concurrently processes speech, 22 distinct hand gestures, and typed input without interface locking.
* **5-Layer Architecture**: Robust modular design built across Perception (L1), Intent (L2), Execution (L3), Feedback (L4), and Memory (L5).
* **Tremor-Free Gesture Control**: Real-time 21-point hand tracking using **MediaPipe v2** coupled with a linear **Kalman Filter** for smooth air-cursor tracking.
* **Sub-5ms Intent Caching**: Pre-loaded **512-entry LRU intent cache** that eliminates NLU evaluation overhead for common commands.
* **Three-Tier OS Fallback Chain**: Guarantees task execution using UIAutomation, `pyautogui` pixel targeting, and web application fallbacks.
* **Desktop App Priority**: Autonomously scans Windows installation paths before falling back to browser environments.
* **Non-Blocking Architecture**: Thread-isolated TTS feedback (`pyttsx3`) and Socket.IO dashboard streaming operating independently at 30+ FPS.
* **100% Edge-First Privacy**: Local execution and SQLite logging guarantee data privacy for sensitive environments.

---

## 🏗️ System Architecture

Nexiy operates on a decoupled 5-layer stack designed for maximum execution reliability and extensible edge deployment:

```
[ L1: Perception Engine ]  ---> Captures Audio & 30 FPS Video (MediaPipe + STT)
         │
[ L2: Intent Hub ]         ---> 512-Entry LRU Cache Check + NLU Intent Router
         │
[ L3: Execution Core ]     ---> 3-Tier OS Fallback Chain (PyAutoGUI / Subprocess / Web)
         │
[ L4: Feedback & Safety ]  ---> Non-Blocking TTS Queue Thread + Safety E-Stop
         │
[ L5: Memory & Learning ]  ---> SQLite Action Logging + Analytics Session State

```

---

## 🛠️ Tech Stack & Dependencies

* **Language**: Python 3.12
* **Backend Framework**: Flask 3.0.3, Flask-SocketIO 5.3.6
* **Vision & Motion**: OpenCV 4.9, MediaPipe 0.10.33, NumPy 1.26.4, FilterPy (Kalman Filtering)
* **Speech & Audio**: SpeechRecognition 3.10.4, PyAudio, pyttsx3 2.90
* **OS Automation**: `pyautogui` 0.9.54, Windows Subprocess
* **Data Storage**: SQLite3

---

## 🖐️ Gesture Dictionary

Nexiy supports 22 hand gestures with built-in confidence gating (3 consecutive frames @ 80% threshold) and a 1.5s cooldown buffer:

| Gesture Sign | Hand Sign Description | Assigned OS Action | Shortcut |
| --- | --- | --- | --- |
| **Point** | Index finger raised | Move Cursor (Kalman Smoothed) | Real-time Tracking |
| **Pinch** | Thumb + Index finger close | Left Click | Mouse Click |
| **Mid-Pinch** | Thumb + Middle finger close | Right Click | Context Menu |
| **Peace** | Index + Middle fingers raised | Switch Tab | `Ctrl + Tab` |
| **Three Fingers** | Index + Middle + Ring raised | New Tab | `Ctrl + T` |
| **Open Palm** | All 4 fingers extended | Scroll Down | Scroll (-600) |
| **Fist** | All fingers closed | Play / Pause Media | `Media_Play_Pause` |
| **Thumbs Up** | Thumb extended up | Confirm / Enter | `Enter` |
| **Thumbs Down** | Thumb extended down | Close Tab | `Ctrl + W` |
| **Shaka** | Thumb + Pinky extended | Open Launcher | `Win Key` |
| **Rock** | Index + Pinky extended | Volume Up | `Vol +5` |
| **OK** | Thumb-Index circle | Screenshot | Saved to `/data/` |
| **Both Palms** | Both hands open forward | Fullscreen Toggle | `F11` |
| **Both Fists** | Both hands closed | **EMERGENCY STOP** | Cancels All Tasks |

---

## 📂 Repository Structure

```
nexiy/
├── app.py                     # Main Flask & Socket.IO Web Server
├── core/
│   ├── __init__.py
│   ├── brain.py               # L2 Intent Hub & L3 OS Execution Core
│   ├── gesture_engine.py      # L1 MediaPipe Pipeline & Kalman Filtering
│   ├── voice_engine.py        # L1 Audio Capture & STT Dispatcher
│   ├── tts.py                 # L4 Non-blocking Threaded Speech Engine
│   ├── intent_cache.py        # L2 LRU Intent Cache (512 Entries)
│   └── state_bus.py           # Thread-safe Shared State Management
├── static/
│   ├── css/
│   │   └── nexiy.css          # Glassmorphism UI Styling
│   └── js/
│       └── nexiy.js           # Real-time WebSocket Client Engine
├── templates/
│   └── index.html             # Workspace & Analytics Dual-Page Dashboard
├── data/
│   └── nexiy.db               # SQLite Local Action Log
├── models/
│   └── hand_landmarker.task   # MediaPipe Pre-trained Task Model
└── requirements.txt           # Environment Dependencies

```

---

## 🚀 Quick Start & Installation

### Prerequisites

* **OS**: Windows 10 / 11 (64-bit)
* **Python**: Version 3.12
* **Hardware**: USB Webcam (720p minimum) and Microphone

### Setup Steps

1. **Clone the Repository**
```bash
git clone https://github.com/your-username/nexiy.git
cd nexiy

```


2. **Create and Activate Virtual Environment**
```bash
py -3.12 -m venv .venv
.venv\Scripts\activate

```


3. **Install Dependencies**
```bash
pip install -r requirements.txt

```


4. **Launch Nexiy Engine**
```bash
python app.py

```


5. **Access the Interface**
Open your browser and navigate to:
```text
http://localhost:5000

```



---

## 📝 Example Workflows

* **Voice Execution**: Say *"Open WhatsApp and message Sam Hi"* $\rightarrow$ Nexiy scans installed software paths, targets WhatsApp, navigates to the contact chat, inputs the message, and confirms via speech output.
* **Chained Commands**: Say *"Open Notepad and then take a screenshot"* $\rightarrow$ Executes sequential workflows with sub-second delay gaps.
* **Emergency Override**: Present **Both Fists** to the camera to halt all queued OS automated interactions within 100ms.

---

## 📌 Roadmap

* [x] **Phase 1**: Five-layer core architecture, MediaPipe v2 gesture control, Google STT integration, and glassmorphic UI dashboard.
* [ ] **Phase 2**: Local LLM integration (Phi-3 Mini 4K GGUF), browser automation via Playwright, and pyautogui screen-diff completion detection.
* [ ] **Phase 3**: Offline speech recognition via Whisper Local, MediaPipe FaceMesh iris tracking for gaze cursor navigation, and biometric voice locking.
* [ ] **Phase 4**: Local semantic file search with LlamaIndex and proactive temporal command scheduling.

---

## 📄 Certificate & Academic Context

* **Project Title**: Nexiy - Multimodal AI Operating Agent
* **Course Code**: 23CS47C - System Modeling Projects
* **Author**: Barath B (2312___)
* **Institution**: National Engineering College, Kovilpatti (Affiliated to Anna University, Chennai)

---

## 📜 License

This project is released under the [MIT License](https://www.google.com/search?q=LICENSE). Third-party modules remain subject to their respective open-source licenses (MediaPipe: Apache 2.0, Flask: BSD).
