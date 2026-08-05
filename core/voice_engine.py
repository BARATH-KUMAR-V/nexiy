"""
Nexiy Voice Engine — Optimized for speed and responsiveness.
Lower energy threshold, shorter phrase timeout, instant processing.
"""
import time, threading
from core import state_bus


def run_voice_engine(socketio, brain, active_ref):
    def emit(ev, d):
        try: socketio.emit(ev, d)
        except: pass

    try:
        import speech_recognition as sr
    except ImportError:
        emit("voice_status", {"state": "error", "msg": "Run: pip install SpeechRecognition"})
        return

    try:
        import pyaudio
    except ImportError:
        emit("voice_status", {"state": "error", "msg": "PyAudio missing — manual input works fine. Run: pip install PyAudio"})
        print("[voice] PyAudio not found. Use the text input in the dock.")
        return

    r = sr.Recognizer()
    r.energy_threshold          = 1500   # lower = more sensitive (was 2000)
    r.dynamic_energy_threshold  = True
    r.pause_threshold           = 0.6    # slightly faster end-of-speech detection
    r.phrase_threshold          = 0.2
    r.non_speaking_duration     = 0.4

    try:
        mic = sr.Microphone()
    except OSError:
        emit("voice_status", {"state": "error", "msg": "No microphone — use the text input box"})
        return

    with mic as source:
        emit("voice_status", {"state": "calibrating", "msg": "Calibrating mic..."})
        try:
            r.adjust_for_ambient_noise(source, duration=0.8)  # faster calibration
        except Exception:
            pass

        active_ref[0] = True
        emit("voice_status", {"state": "listening", "msg": "Listening..."})
        state_bus.set("active_modality", "voice")
        print("[voice] Active — lower threshold for better sensitivity")

        while active_ref[0]:
            try:
                emit("voice_status", {"state": "listening", "msg": "Listening..."})
                audio = r.listen(source, timeout=5, phrase_time_limit=12)
                emit("voice_status", {"state": "processing", "msg": "Processing..."})

                text = r.recognize_google(audio, language="en-IN").lower().strip()
                # en-IN works better for Indian English accents
                emit("voice_heard", {"text": text})
                print(f"[voice] '{text}'")
                state_bus.set("last_intent", text)

                # Execute on separate thread — voice loop stays responsive immediately
                threading.Thread(
                    target=brain.execute,
                    args=(text, "voice"),
                    daemon=True
                ).start()

            except sr.WaitTimeoutError:
                pass
            except sr.UnknownValueError:
                emit("voice_status", {"state": "listening", "msg": "Didn't catch that — speak clearly"})
            except sr.RequestError as e:
                emit("voice_status", {"state": "error", "msg": "No internet for speech recognition"})
                print(f"[voice] Google STT error: {e}")
                time.sleep(3)
            except Exception as e:
                print(f"[voice] error: {e}")
                time.sleep(0.5)

    active_ref[0] = False
    emit("voice_status", {"state": "stopped", "msg": "Voice stopped"})
    print("[voice] Stopped")
