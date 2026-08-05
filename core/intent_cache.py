import hashlib, re, time
from collections import OrderedDict

CAPACITY = 512
_cache: OrderedDict = OrderedDict()
_hits = 0; _misses = 0

PRELOADED = {
    "open chrome":       ("browser","https://google.com"),
    "open youtube":      ("browser","https://youtube.com"),
    "open gmail":        ("browser","https://mail.google.com"),
    "open github":       ("browser","https://github.com"),
    "open instagram":    ("browser","https://instagram.com"),
    "open netflix":      ("browser","https://netflix.com"),
    "open twitter":      ("browser","https://twitter.com"),
    "open reddit":       ("browser","https://reddit.com"),
    "open chatgpt":      ("browser","https://chat.openai.com"),
    "new tab":           ("hotkey",["ctrl","t"]),
    "close tab":         ("hotkey",["ctrl","w"]),
    "switch tab":        ("hotkey",["ctrl","tab"]),
    "scroll down":       ("scroll",-600),
    "scroll up":         ("scroll",600),
    "zoom in":           ("hotkey",["ctrl","="]),
    "zoom out":          ("hotkey",["ctrl","-"]),
    "screenshot":        ("screenshot",None),
    "take screenshot":   ("screenshot",None),
    "show time":         ("time",None),
    "show date":         ("date",None),
    "volume up":         ("volume",5),
    "volume down":       ("volume",-5),
    "mute":              ("hotkey",["volumemute"]),
    "play pause":        ("hotkey",["playpause"]),
    "next track":        ("hotkey",["nexttrack"]),
    "previous track":    ("hotkey",["prevtrack"]),
    "minimize":          ("hotkey",["win","down"]),
    "maximize":          ("hotkey",["win","up"]),
    "show desktop":      ("hotkey",["win","d"]),
    "lock screen":       ("hotkey",["win","l"]),
    "task manager":      ("hotkey",["ctrl","shift","esc"]),
    "go back":           ("hotkey",["alt","left"]),
    "go forward":        ("hotkey",["alt","right"]),
    "refresh":           ("hotkey",["ctrl","r"]),
    "copy":              ("hotkey",["ctrl","c"]),
    "paste":             ("hotkey",["ctrl","v"]),
    "cut":               ("hotkey",["ctrl","x"]),
    "undo":              ("hotkey",["ctrl","z"]),
    "redo":              ("hotkey",["ctrl","y"]),
    "select all":        ("hotkey",["ctrl","a"]),
    "save":              ("hotkey",["ctrl","s"]),
    "find":              ("hotkey",["ctrl","f"]),
    "full screen":       ("key","f11"),
    "fullscreen":        ("key","f11"),
    "close app":         ("hotkey",["alt","f4"]),
    "press enter":       ("key","enter"),
    "press escape":      ("key","escape"),
    "open notepad":      ("app","notepad"),
    "open calculator":   ("app","calc"),
    "open file explorer":("app","explorer"),
    "open settings":     ("app","ms-settings:"),
    "open terminal":     ("app","cmd"),
    "open paint":        ("app","mspaint"),
    "hello nexiy":       ("greeting",None),
    "hey nexiy":         ("greeting",None),
    "nexiy":             ("greeting",None),
}

def _norm(t): return re.sub(r'\s+',' ',re.sub(r'[^\w\s]','',t.lower().strip()))
def _hash(t): return hashlib.md5(t.encode()).hexdigest()[:16]

def get(text):
    global _hits, _misses
    k=_norm(text)
    if k in PRELOADED: _hits+=1; return {"type":"preloaded","data":PRELOADED[k]}
    h=_hash(k)
    if h in _cache: _cache.move_to_end(h); _hits+=1; return _cache[h]
    _misses+=1; return None

def put(text, result):
    k=_norm(text); h=_hash(k)
    if h in _cache: _cache.move_to_end(h)
    else:
        if len(_cache)>=CAPACITY: _cache.popitem(last=False)
    result["cached_at"]=time.time(); _cache[h]=result

def stats():
    total=_hits+_misses
    return {"hits":_hits,"misses":_misses,"hit_rate":round(_hits/total*100,1) if total else 0,"size":len(_cache),"preloaded":len(PRELOADED)}
