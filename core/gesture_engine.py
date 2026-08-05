"""
Nexiy Gesture Engine — Optimized for minimum lag.
Only gestures with genuinely useful system actions.
Kalman filter smoothing. 3-frame confidence gate.
"""
import cv2, mediapipe as mp, urllib.request, os, math, time, base64, threading, ctypes
from core import state_bus

MODEL_PATH = "models/hand_landmarker.task"
MODEL_URL  = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"

def ensure_model():
    os.makedirs("models", exist_ok=True)
    if not os.path.exists(MODEL_PATH):
        print("[gesture] Downloading model (~9MB)...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("[gesture] Model ready.")
    return True

try:
    SCR_W = ctypes.windll.user32.GetSystemMetrics(0)
    SCR_H = ctypes.windll.user32.GetSystemMetrics(1)
except:
    SCR_W, SCR_H = 1920, 1080

# ── Kalman filter ─────────────────────────────────────────────────────────────
class Kalman2D:
    def __init__(self, Q=0.002, R=0.05):
        self.Q=Q; self.R=R
        self.x=SCR_W/2; self.y=SCR_H/2
        self.Px=1.0; self.Py=1.0

    def update(self, mx, my):
        self.Px+=self.Q; Kx=self.Px/(self.Px+self.R)
        self.x+=Kx*(mx-self.x); self.Px*=(1-Kx)
        self.Py+=self.Q; Ky=self.Py/(self.Py+self.R)
        self.y+=Ky*(my-self.y); self.Py*=(1-Ky)
        return int(max(0,min(SCR_W-1,self.x))), int(max(0,min(SCR_H-1,self.y)))

kal = Kalman2D()
MARGIN = 0.10

def cursor_move(lx, ly):
    mx = max(0.0, min(1.0, (lx-MARGIN)/(1-2*MARGIN)))
    my = max(0.0, min(1.0, (ly-MARGIN)/(1-2*MARGIN)))
    sx, sy = kal.update(mx*SCR_W, my*SCR_H)
    try:
        import pyautogui
        pyautogui.moveTo(sx, sy, duration=0)
    except: pass
    return sx, sy

# ── Geometry ──────────────────────────────────────────────────────────────────
def dist(a,b): return math.hypot(a.x-b.x, a.y-b.y)
def fi(lm): return [lm[t].y<lm[p].y for t,p in [(8,6),(12,10),(16,14),(20,18)]]
def th(lm): return lm[4].y<lm[3].y

# ── ONE-HAND (12 gestures — only useful system actions) ───────────────────────
def detect_1h(lm):
    f=fi(lm); t=th(lm); n=sum(f)
    pd=dist(lm[4],lm[8]); mpd=dist(lm[4],lm[12])
    if pd<0.05:                                              return "pinch"
    if mpd<0.05:                                             return "mid_pinch"
    if f[0] and not f[1] and not f[2] and not f[3]:         return "point"
    if f[0] and f[1] and not f[2] and not f[3]:             return "peace"
    if f[0] and f[1] and f[2] and not f[3]:                 return "three"
    if n==4:                                                 return "open_palm"
    if n==0 and not t:                                       return "fist"
    if t and n==0 and lm[4].y<lm[0].y:                     return "thumbs_up"
    if lm[4].y>lm[0].y and n==0:                           return "thumbs_down"
    if t and f[3] and not f[0] and not f[1] and not f[2]:  return "shaka"
    if f[0] and f[3] and not f[1] and not f[2]:            return "rock"
    if pd<0.08 and n>=2 and f[1] and f[2]:                 return "ok"
    return None

# ── TWO-HAND (10 gestures — useful combos only) ───────────────────────────────
def detect_2h(lm_a, lm_b):
    fa=fi(lm_a); fb=fi(lm_b); ta=th(lm_a); tb=th(lm_b)
    ca=sum(fa); cb=sum(fb)
    if ca==4 and cb==4:                                      return "both_open"
    if ca==0 and cb==0 and not ta and not tb:               return "both_fist"
    if (fa[0] and fa[1] and not fa[2] and not fa[3]
       and fb[0] and fb[1] and not fb[2] and not fb[3]):    return "both_peace"
    if dist(lm_a[4],lm_a[8])<0.06 and dist(lm_b[4],lm_b[8])<0.06: return "both_pinch"
    if fa[0] and ca==1 and fb[0] and cb==1:                 return "two_points"
    if fa[0] and ca==1 and cb==0 and not tb:                return "point_fist"
    if ca==4 and cb==0 and not tb:                          return "palm_fist"
    if ta and ca==0 and tb and cb==0:                       return "both_thumbs"
    if ca==0 and not ta and cb==4:                          return "fist_wave"
    if ca==4 and fb[0] and fb[1] and fb[2] and not fb[3]:  return "stop_three"
    return None

# ── GESTURE → ACTION MAP ──────────────────────────────────────────────────────
# Only useful OS actions. Emoji, label, description, is_cursor
G1 = {
    "point":       ("☝️","#06B6D4","Air cursor",     "Moving cursor",            True),
    "pinch":       ("🤏","#F59E0B","Left click",     "Left click",               False),
    "mid_pinch":   ("🤌","#EF4444","Right click",    "Right click",              False),
    "peace":       ("✌️","#8B5CF6","Switch tab",     "Ctrl+Tab",                 False),
    "three":       ("🤟","#8B5CF6","New tab",        "Ctrl+T",                   False),
    "open_palm":   ("🖐","#06B6D4","Scroll down",    "Scrolled down",            False),
    "fist":        ("✊","#EF4444","Play/Pause",     "Media toggled",            False),
    "thumbs_up":   ("👍","#06B6D4","Confirm",        "Enter pressed",            False),
    "thumbs_down": ("👎","#EF4444","Close tab",      "Ctrl+W",                   False),
    "shaka":       ("🤙","#8B5CF6","Launcher",       "Windows key",              False),
    "rock":        ("🤘","#F59E0B","Volume up",      "Volume +5",               False),
    "ok":          ("👌","#06B6D4","Screenshot",     "Screenshot saved",         False),
}
G2 = {
    "both_open":   ("🙌","#06B6D4","Fullscreen",     "F11 fullscreen"),
    "both_fist":   ("✊✊","#EF4444","EMERGENCY STOP","All tasks cancelled"),
    "both_peace":  ("✌️✌️","#8B5CF6","Split screen", "Win snap"),
    "both_pinch":  ("🤏🤏","#F59E0B","Drag & drop",  "Hold-drag"),
    "two_points":  ("☝️☝️","#06B6D4","Resize",       "Window resize"),
    "point_fist":  ("☝️✊","#EF4444","Right click",  "Context menu"),
    "palm_fist":   ("🖐✊","#8B5CF6","Show desktop", "Win+D"),
    "both_thumbs": ("👍👍","#06B6D4","Confirm all",  "Enter"),
    "fist_wave":   ("✊👋","#EF4444","Close app",    "Alt+F4"),
    "stop_three":  ("🤚🤟","#8B5CF6","Task view",   "Win+Tab"),
}

def do_action(g, is_two):
    try:
        import pyautogui as pg, pathlib
        if is_two:
            if g=="both_open":    pg.press("f11")
            elif g=="both_fist":  pass  # handled above
            elif g=="both_peace": pg.hotkey("win","left"); time.sleep(0.3); pg.hotkey("win","right")
            elif g=="palm_fist":  pg.hotkey("win","d")
            elif g=="fist_wave":  pg.hotkey("alt","f4")
            elif g=="stop_three": pg.hotkey("win","tab")
            elif g=="both_thumbs":pg.press("enter")
            elif g=="point_fist": pg.rightClick()
        else:
            if g=="pinch":       pg.click()
            elif g=="mid_pinch": pg.rightClick()
            elif g=="peace":     pg.hotkey("ctrl","tab")
            elif g=="three":     pg.hotkey("ctrl","t")
            elif g=="open_palm": pg.scroll(-600)
            elif g=="fist":      pg.press("playpause")
            elif g=="thumbs_up": pg.press("enter")
            elif g=="thumbs_down":pg.hotkey("ctrl","w")
            elif g=="shaka":     pg.press("win")
            elif g=="rock":      [pg.press("volumeup") for _ in range(5)]
            elif g=="ok":
                p=pathlib.Path("data/screenshots"); p.mkdir(parents=True,exist_ok=True)
                f=p/f"nexiy_{int(time.time())}.png"; pg.screenshot(str(f))
    except Exception as e:
        print(f"[gesture] action {g}: {e}")

# ── Confidence gate ───────────────────────────────────────────────────────────
class Gate:
    def __init__(self, frames=3, thresh=0.80):
        self.n=frames; self.th=thresh; self.cur=None; self.cnt=0
    def feed(self, g, conf=1.0):
        if g and conf>=self.th:
            if g==self.cur: self.cnt+=1
            else: self.cur=g; self.cnt=1
            if self.cnt>=self.n: self.cnt=0; return g
        else: self.cur=None; self.cnt=0
        return None

# ── Drawing helpers ───────────────────────────────────────────────────────────
CONN=[(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),(0,9),(9,10),(10,11),(11,12),
      (0,13),(13,14),(14,15),(15,16),(0,17),(17,18),(18,19),(19,20),(5,9),(9,13),(13,17),(5,17)]
TIPS={4,8,12,16,20}

def draw_hand(f,lm,w,h,col=(60,200,120)):
    pts=[(int(p.x*w),int(p.y*h)) for p in lm]
    for a,b in CONN: cv2.line(f,pts[a],pts[b],col,2)
    for i,pt in enumerate(pts):
        cv2.circle(f,pt,6 if i in TIPS else 3,(220,160,255) if i in TIPS else (140,240,180),-1)
    return pts

def draw_crosshair(f,lm,w,h):
    x,y=int(lm[8].x*w),int(lm[8].y*h)
    cv2.line(f,(x-18,y),(x+18,y),(0,200,255),1)
    cv2.line(f,(x,y-18),(x,y+18),(0,200,255),1)
    cv2.circle(f,(x,y),6,(0,200,255),1); cv2.circle(f,(x,y),2,(200,240,255),-1)

def draw_hud(f,g1,g2,fps,nh,cur):
    h,w=f.shape[:2]
    ov=f.copy(); cv2.rectangle(ov,(0,0),(w,50),(9,9,14),-1); cv2.addWeighted(ov,0.88,f,0.12,0,f)
    cv2.putText(f,"NEXIY  Gesture Engine",(12,20),cv2.FONT_HERSHEY_SIMPLEX,0.48,(139,92,246),2)
    info=f"FPS {fps:.0f}  Hands:{nh}"
    if cur: info+="  CURSOR MODE"
    cv2.putText(f,info,(12,40),cv2.FONT_HERSHEY_SIMPLEX,0.34,(90,210,140) if nh else (55,53,70),1)
    cv2.line(f,(0,50),(w,50),(35,32,55),1)
    active=g2 or g1
    db=G2 if g2 else G1
    if active and active in db:
        e=db[active]; lbl=e[2]
        bh=58; ov2=f.copy()
        cv2.rectangle(ov2,(8,h-bh-8),(300,h-8),(9,9,14),-1); cv2.addWeighted(ov2,0.82,f,0.18,0,f)
        bc=(200,55,55) if active=="both_fist" else (139,92,246)
        cv2.rectangle(f,(8,h-bh-8),(300,h-8),bc,1)
        cv2.putText(f,"ACTIVE",(16,h-bh+12),cv2.FONT_HERSHEY_SIMPLEX,0.30,(70,68,90),1)
        cv2.putText(f,lbl,(16,h-bh+44),cv2.FONT_HERSHEY_SIMPLEX,0.68,bc,2)
    return f

# ── Main engine ───────────────────────────────────────────────────────────────
def run_gesture_engine(socketio, log_task, cam_ref):
    if not ensure_model(): return
    try:
        from mediapipe.tasks import python as mpp
        from mediapipe.tasks.python import vision as mpv
        det=mpv.HandLandmarker.create_from_options(mpv.HandLandmarkerOptions(
            base_options=mpp.BaseOptions(model_asset_path=MODEL_PATH),
            num_hands=2,
            min_hand_detection_confidence=0.55,
            min_hand_presence_confidence=0.55,
            min_tracking_confidence=0.50))
    except Exception as e:
        socketio.emit("cam_status",{"state":"error","msg":str(e)}); return

    cap=cv2.VideoCapture(0)
    if not cap.isOpened():
        socketio.emit("cam_status",{"state":"error","msg":"No webcam"}); return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
    cap.set(cv2.CAP_PROP_FPS,30)
    cap.set(cv2.CAP_PROP_BUFFERSIZE,1)  # reduce buffer lag

    socketio.emit("cam_status",{"state":"active","msg":"Camera live"})
    print(f"[gesture] Running {SCR_W}x{SCR_H}")

    gate1=Gate(3); gate2=Gate(2)
    last_ts=0; CD=1.5
    fn=0; pt=time.time()
    enc=[cv2.IMWRITE_JPEG_QUALITY,65]

    while cam_ref[0]:
        ret,frame=cap.read()
        if not ret: time.sleep(0.02); continue

        frame=cv2.flip(frame,1)
        now=time.time(); fps=1.0/max(now-pt,0.001); pt=now; fn+=1

        hp,wp=frame.shape[:2]
        rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
        try: res=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb))
        except: continue

        hands=res.hand_landmarks or []
        hness=res.handedness or []
        nh=len(hands); lm_map={}
        g1r=None; g2r=None; cur=False

        cols={"Right":(60,200,120),"Left":(200,130,60)}
        for hlm,hnd in zip(hands,hness):
            side=hnd[0].display_name; lm_map[side]=hlm
            draw_hand(frame,hlm,wp,hp,cols.get(side,(60,200,120)))

        if nh==2 and len(lm_map)==2:
            sides=list(lm_map.keys())
            g2r=detect_2h(lm_map[sides[0]],lm_map[sides[1]])
            g2f=gate2.feed(g2r); state_bus.set("hands_detected",2)
            if g2f and (now-last_ts)>CD:
                last_ts=now
                if g2f=="both_fist": socketio.emit("emergency_stop",{})
                e=G2.get(g2f)
                if e:
                    log_task("gesture",f"{e[0]} {e[2]}",e[3],e[0],e[1])
                    socketio.emit("gesture_event",{"g":g2f,"two":True})
                    threading.Thread(target=do_action,args=(g2f,True),daemon=True).start()
        elif nh==1:
            lm=hands[0]; g1r=detect_1h(lm)
            g1f=gate1.feed(g1r); state_bus.set("hands_detected",1)
            if g1r=="point":
                cur=True; draw_crosshair(frame,lm,wp,hp)
                sx,sy=cursor_move(lm[8].x,lm[8].y)
                if fn%6==0: socketio.emit("cursor_move",{"x":sx,"y":sy})
            elif g1f and g1f!="point" and (now-last_ts)>CD:
                last_ts=now
                e=G1.get(g1f)
                if e:
                    log_task("gesture",f"{e[0]} {e[2]}",e[3],e[0],e[1])
                    socketio.emit("gesture_event",{"g":g1f,"two":False})
                    threading.Thread(target=do_action,args=(g1f,False),daemon=True).start()
        else:
            state_bus.set("hands_detected",0)

        frame=draw_hud(frame,g1r,g2r,fps,nh,cur)

        if fn%3==0:
            try:
                _,buf=cv2.imencode(".jpg",frame,enc)
                socketio.emit("cam_frame",{"d":base64.b64encode(buf).decode()})
            except: pass

    cap.release()
    try: det.close()
    except: pass
    socketio.emit("cam_status",{"state":"stopped","msg":"Camera stopped"})
