import threading, json, socket, time, datetime, os, traceback
from flask import Flask, jsonify, request
from sa import FreeFireAPI

app = Flask(__name__)

dd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
up = os.path.join(dd, "access.json")
os.makedirs(dd, exist_ok=True)

def _ts() -> str:
 n = datetime.datetime.now()
 return f"[{n.day}/{n.month}/{n.year}, {n.hour}:{n.minute}:{n.second}]"
def _now_iso() -> str:
 return datetime.datetime.now().isoformat()

_user_lock = threading.Lock()

def _load_users() -> dict:
 if not os.path.exists("access.json"):
  return {}
 try:
  with open("access.json", "r", encoding="utf-8") as f:
   data = json.load(f)
  if isinstance(data, list):
   return {u["access_token"]: u for u in data if "access_token" in u}
  return data if isinstance(data, dict) else {}
 except Exception:
  return {}

def _save_users(users: dict):
 tmp = "access.json" + ".tmp"
 try:
  with open(tmp, "w", encoding="utf-8") as f:
   json.dump(users, f, ensure_ascii=False, indent=2)
  os.replace(tmp, "access.json")
 except Exception:
  traceback.print_exc()

def _ensure_user_file():
 if not os.path.exists("access.json"):
  _save_users({})

_registry: dict = {}
_reg_lock = threading.Lock()

class FreeFireTCP:
 def __init__(self, access_token: str):
  self.access_token = access_token
  self._stop_event  = threading.Event()
  self._socket_lock = threading.Lock()
  self._sock  = None
  self._thread   = None
  self.packetAuth = None
  self.OnlineIP   = None
  self.OnlinePort = None

 def _single_connect(self):
  sock = None
  try:
   sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
   sock.settimeout(10)
   sock.connect((self.OnlineIP, int(self.OnlinePort)))
   with self._socket_lock:
    self._sock = sock
   sock.sendall(self.packetAuth)
   while not self._stop_event.is_set():
    try:
     data = sock.recv(1024)
     if not data: return
    except socket.timeout: return
  except OSError as e: print()
  except Exception: traceback.print_exc()
  finally:
   with self._socket_lock:
    self._sock = None
   if sock:
    try: sock.close()
    except Exception: pass

 def _connect_loop(self):
  while not self._stop_event.is_set():
   self._single_connect()

 def _run(self):
  while not self._stop_event.is_set():
   try:
    data = FreeFireAPI().get(self.access_token)
    if data is None or "not" in data:
     self._stop_event.set()
     self._remove_self()
     return
    self.packetAuth = bytes(data["UserAuthPacket"])
    self.OnlineIP   = data["GameServerAddress"]["onlineip"]
    self.OnlinePort = data["GameServerAddress"]["onlineport"]
    self._connect_loop()
   except Exception:
    traceback.print_exc()
    if not self._stop_event.is_set():
     time.sleep(60)

 def _remove_self(self):
  with _reg_lock:
   _registry.pop(self.access_token, None)
  with _user_lock:
   users = _load_users()
   users.pop(self.access_token, None)
   _save_users(users)

 def start(self):
  self._stop_event.clear()
  self._thread = threading.Thread(target=self._run, daemon=True)
  self._thread.start()

 def kill(self):
  self._stop_event.set()
  with self._socket_lock:
   if self._sock:
    try:
     self._sock.shutdown(socket.SHUT_RDWR)
     self._sock.close()
    except Exception: pass

 @property
 def is_alive(self) -> bool:
  return not self._stop_event.is_set()

   def _restore_users():
 _ensure_user_file()
 with _user_lock:
  users = _load_users()
 for token, info in users.items():
  tcp = FreeFireTCP(token)
  with _reg_lock:
   _registry[token] = {"tcp": tcp}
  tcp.start()

def _get_token():
 token = request.args.get("access_token", "").strip()
 if not token:
  return None, (jsonify({"ok": False, "msg": "access_token ?"}), 400)
 return token, None

@app.get("/user:add")
def user_add():
 token, err = _get_token()
 if err: return err
 with _user_lock:
  users = _load_users()
  if token in users:
   return jsonify({"ok": False, "msg": "already"}), 409
  users[token] = {"access_token": token, "added": _ts(), "added_iso": _now_iso()}
  _save_users(users)
 tcp = FreeFireTCP(token)
 with _reg_lock:
  _registry[token] = {"tcp": tcp}
 tcp.start()
 return jsonify({"ok": True, "msg": token})

@app.get("/user:del")
def user_del():
 token, err = _get_token()
 if err: return err
 with _reg_lock:
  entry = _registry.pop(token, None)
 if entry: entry["tcp"].kill()
 with _user_lock:
  users = _load_users()
  removed = users.pop(token, None)
  _save_users(users)
 if removed is None and entry is None:
  return jsonify({"ok": False, "msg": "invalid user"}), 404
 return jsonify({"ok": True, "msg": token})

@app.get("/kt")
def kt():
 with _user_lock:
  users = _load_users()
 with _reg_lock:
  snapshot = dict(_registry)
 result = [
  {
   "access_token": token,
   "alive": snapshot[token]["tcp"].is_alive if token in snapshot else False,
   "added": info.get("added", "?"),
  }
  for token, info in users.items()
 ]
 return jsonify({"ok": True, "total": len(result), "users": result})

if __name__ == "__main__":
 threading.Thread(target=_restore_users, daemon=True).start()
 app.run(host="0.0.0.0", port=5000)
