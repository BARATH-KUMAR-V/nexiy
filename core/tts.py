"""
Nexiy TTS — Non-blocking, queue-based speech engine.
Uses a dedicated thread so it NEVER blocks voice listening or gesture engine.
"""
import threading
import queue
import time

_q = queue.Queue()
_running = True


def _worker():
    """Dedicated TTS thread — processes speech queue continuously."""
    engine = None
    while _running:
        try:
            text = _q.get(timeout=0.5)
            if text is None:
                break
            if engine is None:
                try:
                    import pyttsx3
                    engine = pyttsx3.init()
                    engine.setProperty("rate", 175)
                    engine.setProperty("volume", 0.95)
                    # Pick best available voice
                    voices = engine.getProperty("voices")
                    for v in voices:
                        name = v.name.lower()
                        if any(n in name for n in ["zira", "hazel", "susan", "female"]):
                            engine.setProperty("voice", v.id)
                            break
                except Exception as e:
                    print(f"[tts] init failed: {e}")
                    engine = None

            if engine:
                try:
                    engine.say(text)
                    engine.runAndWait()
                except Exception as e:
                    print(f"[tts] speak error: {e}")
                    engine = None  # reset on error
            _q.task_done()
        except queue.Empty:
            pass
        except Exception as e:
            print(f"[tts] worker: {e}")


# Start worker thread immediately
_thread = threading.Thread(target=_worker, daemon=True)
_thread.start()


def speak(text: str, priority: bool = False):
    """
    Queue text for speech. Returns immediately (non-blocking).
    If priority=True, clears queue first (urgent messages).
    """
    if not text or not text.strip():
        return
    if priority:
        # Clear pending speech for urgent messages
        while not _q.empty():
            try:
                _q.get_nowait()
            except queue.Empty:
                break
    _q.put(text)


def speak_now(text: str):
    """Speak immediately, interrupt current speech."""
    speak(text, priority=True)
