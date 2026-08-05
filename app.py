import os, sys, time, sqlite3, threading
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
from core import state_bus
from core.tts import speak
from core.brain import NexiyBrain
from core.intent_cache import stats as cache_stats

app = Flask(__name__)
app.config["SECRET_KEY"] = "nexiy-v1-2025"
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

# ── L5: SQLite ────────────────────────────────────────────────────────────────
Path("data").mkdir(exist_ok=True)
DB = "data/nexiy.db"
conn0 = sqlite3.connect(DB, check_same_thread=False)
conn0.execute("""CREATE TABLE IF NOT EXISTS actions(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL, src TEXT, cmd TEXT, action TEXT, icon TEXT, color TEXT)""")
conn0.commit()
_db_lock = threading.Lock()

task_log=[]; stats={"total":0,"voice":0,"gesture":0,"manual":0}; session_t=time.time()
voice_active=[False]; cam_active=[False]

def log_task(src,cmd,action,icon,color):
    ts=time.time()
    entry={"id":int(ts*1000),"time":datetime.now().strftime("%H:%M:%S"),
           "source":src,"command":cmd,"action":action,"icon":icon,"color":color}
    task_log.insert(0,entry)
    if len(task_log)>150: task_log.pop()
    stats["total"]+=1; stats[src if src in stats else "manual"]+=1
    state_bus.set("total_actions",stats["total"])
    socketio.emit("task",entry); socketio.emit("stats",stats)
    socketio.emit("cache",cache_stats())
    def _w():
        with _db_lock:
            try: conn0.execute("INSERT INTO actions(ts,src,cmd,action,icon,color) VALUES(?,?,?,?,?,?)",(ts,src,cmd,action,icon,color)); conn0.commit()
            except: pass
    threading.Thread(target=_w,daemon=True).start()
    return entry

def tts(text): speak(text)

brain = NexiyBrain(socketio=socketio, log_fn=log_task, tts_fn=tts)

def _voice():
    from core.voice_engine import run_voice_engine
    run_voice_engine(socketio,brain,voice_active)

def _gesture():
    from core.gesture_engine import run_gesture_engine
    run_gesture_engine(socketio,log_task,cam_active)

@socketio.on("connect")
def on_connect():
    emit("init",{"log":task_log[:80],"stats":stats,"cache":cache_stats(),
                 "uptime":int(time.time()-session_t)})

@socketio.on("cmd")
def on_cmd(d):
    text=(d.get("text") or "").strip()
    if text: threading.Thread(target=brain.execute,args=(text,"manual"),daemon=True).start()

@socketio.on("start_voice")
def sv():
    if not voice_active[0]: threading.Thread(target=_voice,daemon=True).start()

@socketio.on("stop_voice")
def stv(): voice_active[0]=False

@socketio.on("start_cam")
def sc():
    if not cam_active[0]: cam_active[0]=True; threading.Thread(target=_gesture,daemon=True).start()

@socketio.on("stop_cam")
def stc(): cam_active[0]=False

@socketio.on("emergency_stop")
def on_stop():
    state_bus.set("execution_state","stopped")
    log_task("gesture","✊✊ Emergency stop","ALL tasks cancelled","🛑","#EF4444")
    socketio.emit("notify",{"msg":"⚠ Emergency stop","type":"error"})

@app.route("/")
def index(): return render_template("index.html")
@app.route("/api/log")
def api_log(): return jsonify(task_log)
@app.route("/api/history")
def api_hist():
    try:
        with _db_lock:
            rows=conn0.execute("SELECT ts,src,cmd,action FROM actions ORDER BY id DESC LIMIT 100").fetchall()
        return jsonify([{"ts":r[0],"src":r[1],"cmd":r[2],"act":r[3]} for r in rows])
    except Exception as e: return jsonify({"error":str(e)}),500

if __name__=="__main__":
    print(f"\n{'='*52}\n  NEXIY  v1.0  |  Multimodal AI OS Agent\n{'='*52}")
    print(f"  Dashboard -> http://localhost:5000\n  Python   -> {sys.version.split()[0]}\n{'='*52}\n")
    def _boot():
        time.sleep(2)
        threading.Thread(target=_voice,daemon=True).start()
        cam_active[0]=True; threading.Thread(target=_gesture,daemon=True).start()
    threading.Thread(target=_boot,daemon=True).start()
    socketio.run(app,host="0.0.0.0",port=5000,debug=False,allow_unsafe_werkzeug=True)
