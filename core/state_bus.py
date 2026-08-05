import threading, time
_l=threading.Lock(); _s={"active_modality":"voice","noise_db":0.0,"hands_detected":0,"execution_state":"idle","session_start":time.time(),"total_actions":0}
def get(k,d=None):
    with _l: return _s.get(k,d)
def set(k,v):
    with _l: _s[k]=v
def update(p):
    with _l: _s.update(p)
def snapshot():
    with _l: return dict(_s)
