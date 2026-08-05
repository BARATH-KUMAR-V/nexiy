"""
Nexiy Brain v2 — Conversational + Task Execution
- Speaks answers directly (not just opens Google)
- Handles ANY question with instant knowledge + web fallback
- Opens desktop apps correctly (WhatsApp desktop, not web)
- Executes tasks like Siri/Google Assistant
- Non-blocking architecture
"""
import os, re, sys, time, threading, webbrowser, subprocess, urllib.parse, shutil
from datetime import datetime
from core import state_bus, intent_cache

# ── KNOWLEDGE BASE (instant answers, no internet needed) ──────────────────────
INSTANT_KB = {
    # Science
    "speed of light": "The speed of light is approximately 299,792 kilometres per second, or about 186,000 miles per second.",
    "gravity": "The acceleration due to gravity on Earth is 9.8 metres per second squared.",
    "water formula": "Water is H2O — two hydrogen atoms bonded to one oxygen atom.",
    "pi": "Pi is approximately 3.14159. It is the ratio of a circle's circumference to its diameter.",
    "e=mc2": "Einstein's equation E equals M C squared means energy equals mass times the speed of light squared. It shows mass and energy are equivalent.",
    # Geography
    "capital of india": "The capital of India is New Delhi.",
    "capital of usa": "The capital of the United States is Washington D.C.",
    "capital of uk": "The capital of the United Kingdom is London.",
    "capital of france": "The capital of France is Paris.",
    "capital of japan": "The capital of Japan is Tokyo.",
    "capital of china": "The capital of China is Beijing.",
    "capital of australia": "The capital of Australia is Canberra.",
    "capital of russia": "The capital of Russia is Moscow.",
    "capital of canada": "The capital of Canada is Ottawa.",
    "capital of germany": "The capital of Germany is Berlin.",
    "largest country": "Russia is the largest country in the world by land area.",
    "largest ocean": "The Pacific Ocean is the largest ocean, covering more than 165 million square kilometres.",
    "highest mountain": "Mount Everest is the highest mountain in the world at 8,849 metres above sea level.",
    "longest river": "The Nile is traditionally considered the longest river, though the Amazon is very close.",
    # Tech
    "who made you": "I am Nexiy, a multimodal AI operating agent built by Barath. I can control your computer, answer questions, and execute tasks using voice, gesture, and text.",
    "what are you": "I am Nexiy — a Jarvis-class AI assistant. I can open apps, answer questions, send messages, search the web, control your system, and execute complex tasks hands-free.",
    "who is barath": "Barath is my creator — a developer building Nexiy as a next-generation multimodal AI operating system.",
    # Time/date handled dynamically
}

# ── APP REGISTRY WITH DESKTOP DETECTION ───────────────────────────────────────
DESKTOP_APPS = {
    "whatsapp": [
        os.path.expandvars(r"%LOCALAPPDATA%\WhatsApp\WhatsApp.exe"),
        os.path.expandvars(r"%APPDATA%\WhatsApp\WhatsApp.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\WhatsApp\WhatsApp.exe"),
        r"C:\Program Files\WhatsApp\WhatsApp.exe",
    ],
    "telegram": [
        os.path.expandvars(r"%APPDATA%\Telegram Desktop\Telegram.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Telegram Desktop\Telegram.exe"),
        r"C:\Program Files\Telegram Desktop\Telegram.exe",
    ],
    "discord": [
        os.path.expandvars(r"%LOCALAPPDATA%\Discord\Update.exe"),
    ],
    "spotify": [
        os.path.expandvars(r"%APPDATA%\Spotify\Spotify.exe"),
    ],
    "zoom": [
        os.path.expandvars(r"%APPDATA%\Zoom\bin\Zoom.exe"),
        r"C:\Program Files\Zoom\bin\Zoom.exe",
    ],
    "vs code": [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
        r"C:\Program Files\Microsoft VS Code\Code.exe",
    ],
    "vscode": [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
    ],
    "chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
    "firefox": [
        r"C:\Program Files\Mozilla Firefox\firefox.exe",
    ],
    "vlc": [
        r"C:\Program Files\VideoLAN\VLC\vlc.exe",
    ],
}

SHELL_CMDS = {
    "notepad": "notepad", "calculator": "calc", "paint": "mspaint",
    "file explorer": "explorer", "task manager": "taskmgr",
    "settings": "ms-settings:", "control panel": "control",
    "terminal": "cmd", "command prompt": "cmd", "powershell": "powershell",
    "snipping tool": "snippingtool", "wordpad": "wordpad",
    "edge": "msedge", "microsoft edge": "msedge",
    "word": "winword", "excel": "excel", "powerpoint": "powerpnt",
    "outlook": "outlook", "camera": "microsoft.windows.camera:",
    "store": "ms-windows-store:", "photos": "ms-photos:",
    "xbox": "xbox:", "teams": "ms-teams:", "paint 3d": "ms-paint:",
}

WEBSITES = {
    "gmail": "https://mail.google.com",
    "youtube": "https://youtube.com",
    "google": "https://google.com",
    "github": "https://github.com",
    "instagram": "https://instagram.com",
    "twitter": "https://twitter.com", "x": "https://x.com",
    "facebook": "https://facebook.com", "linkedin": "https://linkedin.com",
    "reddit": "https://reddit.com", "netflix": "https://netflix.com",
    "amazon": "https://amazon.in", "flipkart": "https://flipkart.com",
    "google drive": "https://drive.google.com",
    "google meet": "https://meet.google.com",
    "google docs": "https://docs.google.com",
    "google sheets": "https://sheets.google.com",
    "google calendar": "https://calendar.google.com",
    "chatgpt": "https://chat.openai.com", "claude": "https://claude.ai",
    "stackoverflow": "https://stackoverflow.com",
    "wikipedia": "https://wikipedia.org",
    "whatsapp web": "https://web.whatsapp.com",
    "figma": "https://figma.com", "notion": "https://notion.so",
}


def find_app(name: str) -> str | None:
    """Find desktop app executable path."""
    paths = DESKTOP_APPS.get(name.lower(), [])
    for p in paths:
        if os.path.exists(p):
            return p
    found = shutil.which(name)
    return found


class NexiyBrain:
    def __init__(self, socketio=None, log_fn=None, tts_fn=None):
        self.io    = socketio
        self.log   = log_fn
        self.speak = tts_fn

    def _emit(self, ev, data):
        if self.io:
            try: self.io.emit(ev, data)
            except: pass

    def _say(self, text: str):
        """Speak and emit to UI simultaneously."""
        self._emit("nexiy_speak", {"text": text})
        if self.speak:
            threading.Thread(target=self.speak, args=(text,), daemon=True).start()

    def _status(self, msg: str):
        self._emit("nexiy_status", {"msg": msg})

    def _log(self, src, cmd, action, icon, color):
        if self.log:
            self.log(src, cmd, action, icon, color)

    # ── MAIN ENTRY ────────────────────────────────────────────────────────────
    def execute(self, text: str, source: str = "voice"):
        if not text or not text.strip():
            return
        text = text.strip()
        self._emit("nexiy_thinking", {"text": text, "source": source})
        state_bus.set("execution_state", "active")

        # Split chained commands: "open youtube and then take a screenshot"
        parts = re.split(r'\s+(?:and then|then|after that|also)\s+', text, flags=re.IGNORECASE)
        for i, part in enumerate(parts):
            part = part.strip()
            if part:
                if i > 0:
                    time.sleep(0.4)
                self._route(part, source)

        state_bus.set("execution_state", "idle")

    def _route(self, text: str, source: str):
        """Route to the right handler. Fast path first."""
        t = text.lower().strip()

        # 1. Cache hit (< 5ms)
        cached = intent_cache.get(t)
        if cached:
            self._exec_cached(t, cached, source)
            return

        # 2. Greeting / identity
        if self._handle_greeting(t, source): return

        # 3. Instant knowledge answer
        if self._handle_instant_kb(t, source): return

        # 4. Time / date
        if self._handle_datetime(t, source): return

        # 5. Question — answer first, search second
        if self._handle_question(t, source): return

        # 6. Messaging (WhatsApp, email, telegram)
        if self._handle_messaging(t, source): return

        # 7. Open app
        if self._handle_open(t, source): return

        # 8. System command
        if self._handle_system(t, source): return

        # 9. Search fallback (anything else)
        self._do_search(t, source)

    # ── GREETING ─────────────────────────────────────────────────────────────
    def _handle_greeting(self, t, src) -> bool:
        greetings = {
            r"hello nexiy|hey nexiy|hi nexiy|nexiy wake|good morning nexiy|good evening nexiy":
                "Hello! I'm Nexiy, your AI assistant. How can I help you today?",
            r"^(hello|hi|hey|sup|what's up)\s*$":
                "Hi! Nexiy here. Say a command or ask me anything.",
            r"how are you":
                "All systems are running perfectly. Voice, camera, and brain are active. What can I do for you?",
            r"who are you|what are you|what is nexiy":
                "I'm Nexiy — a Jarvis-class multimodal AI. I can control your computer, answer any question, send messages, and execute tasks using your voice, hand gestures, or text.",
            r"what can you do|what do you do|help me":
                "I can open any app, search the web, answer questions, send WhatsApp messages, control your system with voice and gestures, take screenshots, and much more. Just tell me what you need!",
            r"thank you|thanks nexiy|thanks":
                "You're welcome! Anything else I can help with?",
            r"good (?:morning|afternoon|evening|night)":
                f"Good {self._time_of_day()}! Ready to help. What would you like to do?",
        }
        for pattern, reply in greetings.items():
            if re.search(pattern, t, re.IGNORECASE):
                self._log(src, t, reply, "🤖", "#8B5CF6")
                self._say(reply)
                return True
        return False

    def _time_of_day(self) -> str:
        h = datetime.now().hour
        if h < 12: return "morning"
        if h < 17: return "afternoon"
        if h < 21: return "evening"
        return "night"

    # ── INSTANT KNOWLEDGE ─────────────────────────────────────────────────────
    def _handle_instant_kb(self, t, src) -> bool:
        for key, answer in INSTANT_KB.items():
            if key in t:
                self._log(src, t, answer[:80], "🧠", "#8B5CF6")
                self._emit("instant_answer", {"query": t, "answer": answer})
                self._say(answer)
                return True
        return False

    # ── TIME / DATE ───────────────────────────────────────────────────────────
    def _handle_datetime(self, t, src) -> bool:
        if re.search(r"what.?s the time|show time|current time|what time is it|time now", t):
            now = datetime.now().strftime("%I:%M %p")
            answer = f"It is {now}."
            self._log(src, t, answer, "🕐", "#8B5CF6")
            self._emit("instant_answer", {"query": t, "answer": answer})
            self._say(answer)
            return True
        if re.search(r"what.?s today|show date|what is the date|today.?s date|what day", t):
            today = datetime.now().strftime("%A, %B %d, %Y")
            answer = f"Today is {today}."
            self._log(src, t, answer, "📅", "#06B6D4")
            self._emit("instant_answer", {"query": t, "answer": answer})
            self._say(answer)
            return True
        return False

    # ── QUESTIONS (answer first, Google second) ───────────────────────────────
    def _handle_question(self, t, src) -> bool:
        question_words = [
            "who is", "who are", "who was", "who were",
            "what is", "what are", "what was", "what were", "what does", "what do",
            "where is", "where are", "where was",
            "when is", "when was", "when did", "when does",
            "why is", "why are", "why was", "why does", "why do",
            "how does", "how do", "how is", "how are", "how many", "how much",
            "tell me about", "explain", "define", "meaning of",
            "what happened to", "what happened with",
        ]
        matched = any(t.startswith(q) or q in t for q in question_words)

        # Also catch "PM of India", "president of", etc.
        if not matched:
            matched = bool(re.search(r"prime minister|president|ceo|founder|inventor|capital of|population of|age of|height of|biography|history of", t))

        if matched:
            # First try DuckDuckGo instant answer (fast, free)
            threading.Thread(target=self._answer_question, args=(t, src), daemon=True).start()
            return True
        return False

    def _answer_question(self, query: str, src: str):
        """Fetch answer and speak it. This is the core of the conversational AI."""
        answered = False

        # Try DuckDuckGo instant answer API first (very fast)
        try:
            import requests
            r = requests.get(
                "https://api.duckduckgo.com/",
                params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
                timeout=4
            )
            d = r.json()

            # Best answer sources in priority order
            answer = ""
            if d.get("Answer"):
                answer = d["Answer"]
            elif d.get("AbstractText"):
                answer = d["AbstractText"]
            elif d.get("Definition"):
                answer = d["Definition"]
            elif d.get("RelatedTopics"):
                for topic in d["RelatedTopics"][:3]:
                    if isinstance(topic, dict) and topic.get("Text"):
                        answer = topic["Text"]
                        break

            if answer and len(answer) > 20:
                # Trim to speakable length
                spoken = answer[:300]
                if len(answer) > 300:
                    spoken += "..."

                self._log(src, query, spoken[:100], "🧠", "#8B5CF6")
                self._emit("instant_answer", {"query": query, "answer": answer[:500]})
                self._say(spoken)
                answered = True

        except Exception as e:
            print(f"[brain] DuckDuckGo: {e}")

        # Also open Google in background (don't wait for it)
        url = f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}"
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()

        if not answered:
            self._log(src, query, f"Searching Google for: {query}", "🔍", "#06B6D4")
            self._say(f"I'm searching Google for {query}. Opening results now.")

    # ── WEB SEARCH ────────────────────────────────────────────────────────────
    def _do_search(self, text: str, src: str):
        # Explicit search commands
        m = re.search(r"(?:search|google|look up|search for|find)\s+(.+?)(?:\s+on\s+(\w+))?$", text)
        if m:
            query  = m.group(1).strip()
            engine = (m.group(2) or "google").lower()
        else:
            query  = text
            engine = "google"

        engines = {
            "google":    "https://www.google.com/search?q={}",
            "youtube":   "https://www.youtube.com/results?search_query={}",
            "maps":      "https://www.google.com/maps/search/{}",
            "amazon":    "https://www.amazon.in/s?k={}",
        }
        url = engines.get(engine, engines["google"]).format(urllib.parse.quote_plus(query))
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
        self._log(src, f"Search: {query}", f"Searching {engine} for '{query}'", "🔍", "#06B6D4")
        self._say(f"Searching for {query}.")
        # Try to get an instant answer too
        threading.Thread(target=self._answer_question, args=(query, src), daemon=True).start()

    # ── MESSAGING ────────────────────────────────────────────────────────────
    def _handle_messaging(self, t, src) -> bool:
        # WhatsApp: "whatsapp message Sam hi" / "send Sam a message on whatsapp hi"
        m = re.search(
            r"(?:open\s+)?whatsapp\s+(?:message|msg|text|send|chat|open|tell)\s+([\w\s]+?)\s+(.*)",
            t, re.IGNORECASE)
        if m:
            contact = m.group(1).strip().title()
            message = m.group(2).strip()
            self._log(src, f"WhatsApp → {contact}", f"Chat with {contact}" + (f": {message}" if message else ""), "💬", "#25D366")
            self._say(f"Opening WhatsApp to message {contact}.")
            threading.Thread(target=self._wa_flow, args=(contact, message), daemon=True).start()
            return True

        # "open whatsapp" alone
        if re.search(r"^(?:open\s+)?whatsapp\s*$", t):
            self._log(src, "open whatsapp", "WhatsApp launched", "💬", "#25D366")
            self._say("Opening WhatsApp.")
            threading.Thread(target=self._launch_whatsapp, daemon=True).start()
            return True

        # Email
        m = re.search(
            r"(?:compose|send|write|draft)\s+(?:an?\s+)?email(?:\s+to\s+([\w\s]+?))?(?:\s+(?:about|subject|saying)\s+(.+))?$",
            t, re.IGNORECASE)
        if m:
            to = (m.group(1) or "").strip()
            sub= (m.group(2) or "").strip()
            params = {}
            if to:
                clean = to.replace(" ","").lower()
                params["to"] = clean if "@" in clean else clean+"@gmail.com"
            if sub: params["su"] = urllib.parse.quote(sub)
            qs  = "&".join(f"{k}={v}" for k,v in params.items())
            url = "https://mail.google.com/#compose" + ("?"+qs if qs else "")
            threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
            self._log(src, t, "Gmail compose opened"+(f" → {to}" if to else ""), "✉️", "#EA4335")
            self._say("Opening email compose" + (f" to {to}" if to else "") + ".")
            return True

        return False

    def _launch_whatsapp(self):
        path = find_app("whatsapp")
        if path:
            try:
                subprocess.Popen([path])
                return
            except Exception as e:
                print(f"[brain] wa desktop: {e}")
        webbrowser.open("https://web.whatsapp.com")

    def _wa_flow(self, contact: str, message: str):
        import time as t
        try:
            import pyautogui as pag
        except ImportError:
            self._say("PyAutoGUI not installed. Please install it.")
            return

        # Try desktop app first
        path = find_app("whatsapp")
        if path:
            try:
                subprocess.Popen([path])
                t.sleep(3.5)
                pag.hotkey("ctrl", "f")
                t.sleep(0.8)
                pag.write(contact, interval=0.07)
                t.sleep(1.8)
                pag.press("enter")
                t.sleep(1.0)
                if message:
                    pag.write(message, interval=0.05)
                    t.sleep(0.4)
                    pag.press("enter")
                    self._say(f"Message sent to {contact}.")
                    self._emit("notify", {"msg": f"✓ Sent to {contact}", "type": "success"})
                else:
                    self._say(f"Chat with {contact} opened.")
                return
            except Exception as e:
                print(f"[brain] wa desktop flow: {e}")

        # Fallback: web
        webbrowser.open("https://web.whatsapp.com")
        t.sleep(5)
        try:
            pag.hotkey("ctrl", "f")
            t.sleep(0.8)
            pag.write(contact, interval=0.07)
            t.sleep(1.8)
            pag.press("enter")
            t.sleep(1.0)
            if message:
                pag.write(message, interval=0.05)
                t.sleep(0.4)
                pag.press("enter")
                self._say(f"Message sent to {contact} on WhatsApp Web.")
        except Exception as e:
            print(f"[brain] wa web flow: {e}")
            self._say(f"WhatsApp is open. Please message {contact} manually.")

    # ── OPEN APP / WEBSITE ────────────────────────────────────────────────────
    def _handle_open(self, t, src) -> bool:
        m = re.match(r"^(?:open|launch|start|run|open up|go to|visit)\s+(.+)$", t)
        if not m: return False
        target = m.group(1).strip()

        # Desktop apps
        for name, paths in DESKTOP_APPS.items():
            if name in target or target in name:
                path = find_app(name)
                if path:
                    self._log(src, f"open {name}", f"{name.title()} launched", "🚀", "#8B5CF6")
                    self._say(f"Opening {name}.")
                    threading.Thread(target=lambda p=path: subprocess.Popen([p]), daemon=True).start()
                    return True
                break  # found name match but no path — fall through to web

        # Shell apps
        for key, cmd in SHELL_CMDS.items():
            if key in target or target in key:
                self._log(src, f"open {key}", f"{key.title()} launched", "🚀", "#8B5CF6")
                self._say(f"Opening {key}.")
                threading.Thread(target=self._shell, args=(cmd,), daemon=True).start()
                return True

        # Websites
        for key, url in WEBSITES.items():
            if key in target or target in key:
                threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
                self._log(src, f"open {key}", f"{key.title()} opened", "🌐", "#06B6D4")
                self._say(f"Opening {key}.")
                return True

        # Raw URL
        if "." in target and " " not in target:
            url = f"https://{target}" if not target.startswith("http") else target
            threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
            self._log(src, f"open {target}", f"Opened {target}", "🌐", "#06B6D4")
            return True

        return False

    def _shell(self, cmd: str):
        try:
            if cmd.endswith(":"): os.system(f"start {cmd}")
            else: subprocess.Popen(cmd, shell=True,
                creationflags=0x08000000 if sys.platform=="win32" else 0)
        except Exception as e:
            print(f"[brain] shell: {e}")

    # ── SYSTEM COMMANDS ───────────────────────────────────────────────────────
    def _handle_system(self, t, src) -> bool:
        try:
            import pyautogui as pag
        except ImportError:
            return False

        def hk(*k): threading.Thread(target=pag.hotkey, args=k, daemon=True).start()
        def pk(k):  threading.Thread(target=pag.press, args=(k,), daemon=True).start()
        def sc(a):  threading.Thread(target=pag.scroll, args=(a,), daemon=True).start()

        rules = [
            # Navigation
            (r"new tab",                 "➕","#06B6D4","New tab",           lambda: hk("ctrl","t")),
            (r"close tab",               "❌","#EF4444","Tab closed",         lambda: hk("ctrl","w")),
            (r"(?:switch|next)\s+tab",   "🔀","#8B5CF6","Switch tab",        lambda: hk("ctrl","tab")),
            (r"previous\s+tab",          "◀️","#8B5CF6","Prev tab",          lambda: hk("ctrl","shift","tab")),
            (r"switch window",           "🪟","#F59E0B","Window switched",    lambda: hk("alt","tab")),
            (r"go back|back",            "⬅️","#F59E0B","Back",              lambda: hk("alt","left")),
            (r"go forward|forward",      "➡️","#F59E0B","Forward",           lambda: hk("alt","right")),
            (r"refresh|reload",          "🔄","#06B6D4","Refreshed",          lambda: hk("ctrl","r")),
            # Scroll
            (r"scroll down",             "⬇️","#F59E0B","Scroll down",       lambda: sc(-700)),
            (r"scroll up",               "⬆️","#F59E0B","Scroll up",         lambda: sc(700)),
            (r"page down",               "⬇️","#F59E0B","Page down",         lambda: pk("pagedown")),
            (r"page up",                 "⬆️","#F59E0B","Page up",           lambda: pk("pageup")),
            # Zoom
            (r"zoom in",                 "🔎","#06B6D4","Zoom in",            lambda: hk("ctrl","=")),
            (r"zoom out",                "🔍","#EF4444","Zoom out",           lambda: hk("ctrl","-")),
            (r"zoom reset",              "🔲","#8B5CF6","Reset zoom",         lambda: hk("ctrl","0")),
            # Edit
            (r"\bcopy\b",                "📋","#8B5CF6","Copied",             lambda: hk("ctrl","c")),
            (r"\bpaste\b",               "📌","#8B5CF6","Pasted",             lambda: hk("ctrl","v")),
            (r"\bcut\b",                 "✂️","#EF4444","Cut",               lambda: hk("ctrl","x")),
            (r"\bundo\b",                "↩️","#F59E0B","Undo",              lambda: hk("ctrl","z")),
            (r"\bredo\b",                "↪️","#06B6D4","Redo",              lambda: hk("ctrl","y")),
            (r"select all",              "🖱️","#8B5CF6","All selected",      lambda: hk("ctrl","a")),
            (r"\bsave\b",                "💾","#06B6D4","Saved",              lambda: hk("ctrl","s")),
            (r"\bfind\b",                "🔍","#06B6D4","Find",               lambda: hk("ctrl","f")),
            # Window
            (r"minimize",                "🪟","#F59E0B","Minimized",          lambda: hk("win","down")),
            (r"maximize",                "⬜","#06B6D4","Maximized",          lambda: hk("win","up")),
            (r"show desktop",            "🖥️","#8B5CF6","Desktop shown",     lambda: hk("win","d")),
            (r"lock screen",             "🔒","#EF4444","Screen locked",      lambda: hk("win","l")),
            (r"full.?screen|fullscreen", "⛶","#8B5CF6","Fullscreen",         lambda: pk("f11")),
            (r"close (?:app|window)",    "❌","#EF4444","App closed",         lambda: hk("alt","f4")),
            # Media
            (r"play|pause|play pause",   "⏯️","#06B6D4","Play/pause",        lambda: pk("playpause")),
            (r"next (?:track|song)",     "⏭️","#06B6D4","Next track",        lambda: pk("nexttrack")),
            (r"previous (?:track|song)", "⏮️","#8B5CF6","Prev track",        lambda: pk("prevtrack")),
            (r"volume up",               "🔊","#06B6D4","Volume up",          lambda: [pag.press("volumeup") for _ in range(5)]),
            (r"volume down",             "🔉","#EF4444","Volume down",        lambda: [pag.press("volumedown") for _ in range(5)]),
            (r"\bmute\b",                "🔇","#EF4444","Muted",              lambda: pk("volumemute")),
            # Util
            (r"take screenshot|screenshot","📸","#8B5CF6","Screenshot saved", lambda: self._screenshot(src)),
            (r"press enter|hit enter",   "↵","#06B6D4","Enter",              lambda: pk("enter")),
            (r"press escape|hit escape", "⎋","#F59E0B","Escape",             lambda: pk("escape")),
            (r"task manager",            "📊","#EF4444","Task Manager",       lambda: hk("ctrl","shift","esc")),
            (r"right click",             "🖱️","#EF4444","Right click",       lambda: pag.rightClick()),
            (r"double click",            "🖱️","#8B5CF6","Double click",      lambda: pag.doubleClick()),
            (r"(?:left )?click",         "🖱️","#06B6D4","Clicked",           lambda: pag.click()),
        ]
        for pattern, icon, color, action, fn in rules:
            if re.search(pattern, t, re.IGNORECASE):
                self._log(src, t, action, icon, color)
                fn()
                return True
        return False

    def _screenshot(self, src):
        import pathlib
        try:
            import pyautogui as pag
            p = pathlib.Path("data/screenshots"); p.mkdir(parents=True, exist_ok=True)
            f = p / f"nexiy_{int(time.time())}.png"
            pag.screenshot(str(f))
            self._emit("notify", {"msg": f"Screenshot: {f.name}", "type": "success"})
            self._say("Screenshot saved.")
        except Exception as e:
            print(f"[brain] screenshot: {e}")

    # ── EXEC CACHED ───────────────────────────────────────────────────────────
    def _exec_cached(self, text, cached, src):
        dtype, dval = cached.get("data", (None, None))
        if not dtype: return
        try:
            import pyautogui as pag
            if   dtype=="browser":  webbrowser.open(dval); self._log(src,text,f"Opened {dval}","🌐","#06B6D4"); self._say(f"Opening {text}.")
            elif dtype=="hotkey":   pag.hotkey(*dval) if isinstance(dval,list) else pag.press(dval); self._log(src,text,"Hotkey","⌨️","#8B5CF6")
            elif dtype=="key":      pag.press(dval); self._log(src,text,f"Key: {dval}","⌨️","#8B5CF6")
            elif dtype=="scroll":   pag.scroll(dval); self._log(src,text,"Scrolled","⬆️" if dval>0 else "⬇️","#F59E0B")
            elif dtype=="screenshot": self._screenshot(src)
            elif dtype=="app":      self._shell(dval); self._log(src,text,f"{dval} launched","🚀","#8B5CF6"); self._say(f"Opening {text}.")
            elif dtype=="volume":
                k="volumeup" if dval>0 else "volumedown"
                [pag.press(k) for _ in range(abs(dval))]
                self._log(src,text,f"Volume {'up' if dval>0 else 'down'}","🔊" if dval>0 else "🔉","#06B6D4")
            elif dtype=="time":    self._handle_datetime(text, src)
            elif dtype=="date":    self._handle_datetime(text, src)
            elif dtype=="greeting": self._handle_greeting(text, src)
        except Exception as e:
            print(f"[brain] exec cached: {e}")
