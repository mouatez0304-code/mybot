from urllib.parse import urlparse, parse_qs
from datetime import datetime, timezone
from telebot import types
import json, telebot, os, re
import hashlib, requests

bot = telebot.TeleBot("tok")
user_states = {}
spl = "http://127.0.01:5000"


def load(fn="users.json"):
 if not os.path.exists(fn):
  return {}
 with open(fn, "r") as f:
  return json.load(f)
def save(data):
 with open("users.json", "w") as f:
  json.dump(data, f, indent=2, ensure_ascii=False)
   def api_otrss(a):
 res = requests.get(
  "https://api-otrss.garena.com/support/callback/",
  allow_redirects=False, params={"access_token":a}
  )
 location = res.headers.get("Location")
 if not location: return None 
 return parse_qs(urlparse(location).query)

def spam_is_running(access_token: str) -> bool:
 try:
  r = requests.get("%s/kt" % spl)
  data = r.json()
  for u in data.get("users", []):
   if u.get("access_token") == access_token and u.get("alive"):
    return True
 except: pass
 return False

def spam_add(access_token: str) -> bool:
 try:
  r = requests.get("%s/user:add" % spl, params={"access_token": access_token})
  return r.json().get("ok", False)
 except: return False

def spam_del(access_token: str) -> bool:
 try:
  r = requests.get("%s/user:del" % spl, params={"access_token": access_token})
  return r.json().get("ok", False)
 except: return False
   class account_security:
 def __init__(self):
  self.url = "https://ff.auth.garena.com"
  self.hd = {
   "User-Agent": "GarenaMSDK/4.0.19P9(OPPO;Android 9;vi;VN;)",
   "Accept": "application/json",
   "Accept-Encoding": "gzip",
   "Connection": "Keep-Alive"}

 def GET(self, m, e, **r):
  try:return requests.request(m, self.url+e, headers=self.hd, **r)
  except:return None

 def Logout(self, a):
  return requests.get("%s/oauth/logout"%self.url, params={"access_token":a})
 def inspect(self, a):
  return requests.get("%s/oauth/token/inspect"%self.url, params={"token":a})

 def get_bind_info(self, a):
  p = {}
  p["app_id"] = 100067
  p["access_token"] = a
  return self.GET("GET", "/game/account_security/bind:get_bind_info", params=p)

 def cancel_request(self, a):
  p = {}
  p["app_id"] = 100067
  p["access_token"] = a
  return self.GET("POST", "/game/account_security/bind:cancel_request", data=p)

 def verify_otp(self, a, e, o):
  p = {}
  p["app_id"] = 100067
  p["access_token"] = a
  p["email"] = e
  p["otp"] = str(o)
  return self.GET("POST", "/game/account_security/bind:verify_otp", data=p)

 def send_otp(self, a, e):
  p = {}
  p["app_id"] = 100067
  p["access_token"] = a
  p["email"] = e
  p["locale"] = "vi_VN"
  return self.GET("POST", "/game/account_security/bind:send_otp", data=p)

 def create_bind_request(self, a, e, m, v):
  p = {}
  p["app_id"] = 100067
  p["access_token"] = a
  p["email"] = e
   def account_keyboard(acc_id, spam_running: bool, token_expired: bool = False):
 kb = types.InlineKeyboardMarkup(row_width=2)
 if not token_expired:
  spam_label = "SPAM LOGIN [ON]" if spam_running else "SPAM LOGIN [OFF]"
  kb.add(
   types.InlineKeyboardButton("Check Mail", callback_data="check_mail|%s" % acc_id),
   types.InlineKeyboardButton("Cancel Mail", callback_data="cancel_mail|%s" % acc_id)
  )
  kb.add(
   types.InlineKeyboardButton("Logout", callback_data="logout|%s" % acc_id),
   types.InlineKeyboardButton("Add Mail", callback_data="add_mail|%s" % acc_id)
  )
  kb.add(types.InlineKeyboardButton(spam_label, callback_data="toggle_spam|%s" % acc_id))
 kb.add(types.InlineKeyboardButton("Back", callback_data="back_accs"))
 return kb

def confirm_keyboard(action, acc_id):
 kb = types.InlineKeyboardMarkup(row_width=2)
 kb.add(types.InlineKeyboardButton("NO", callback_data="confirm_no|%s|%s" % (action, acc_id)), types.InlineKeyboardButton("OK", callback_data="confirm_yes|%s|%s" % (action, acc_id)))
 return kb

def accs_keyboard(accounts):
 kb = types.InlineKeyboardMarkup(row_width=2)
 buttons = []
 for i, r in accounts.items():
  nickname = r.get("nickname", '')
  buttons.append(types.InlineKeyboardButton(nickname, callback_data="acc|%s" % i))
 kb.add(*buttons)
 return kb
def _fmt_ts(ts):
 try:
  dt = datetime.fromtimestamp(int(ts), tz=timezone.utc)
  day = dt.day
  month = dt.strftime("%B")
  hour = dt.strftime("%I").lstrip("0") or "12"
  minute = dt.strftime("%M")
  ampm = dt.strftime("%p")
  return "%s %s at %s:%s %s" % (month, day, hour, minute, ampm)
 except: return str(ts)

def _inspect_ok(data: dict) -> bool:
 if not data: return False
 if "error" in data: return False
 return "create_time" in data and "expiry_time" in data

def _account_text(aid, res, spam_running):
 status = "running" if spam_running else "not running"
 access_token = res.get("access_token", "")
 try:
  r = api.inspect(access_token)
  ti = r.json() if r else {}
 except:
  ti = {}
 if _inspect_ok(ti):
  token_section = "\nTOKEN:\ncreate: %s\nexpiry: %s\n" % (
   _fmt_ts(ti["create_time"]),
   _fmt_ts(ti["expiry_time"])
  )
  expired = False
 else:
  token_section = "\nTOKEN HAS EXPIRED\n"
  expired = True
 text = """ACCOUNT [%s]
- nickname: %s
- region: %s
- uid: %s
%s
SPL STATUS: %s""" % (
  aid,
  res.get("nickname", ""),
  res.get("region", ""),
  res.get("account_id", ""),
  token_section,
  status
 )
 return text, expired

def _show_account(call, acc_id, uid, users):
 res = users.get(uid, {}).get(acc_id)
 if not res:
  return bot.answer_callback_query(call.id, "ACCOUNT NOT FOUND.")
 running = spam_is_running(res["access_token"])
 text, expired = _account_text(acc_id, res, running)
 bot.edit_message_text(
  text,
  chat_id=call.message.chat.id,
  message_id=call.message.message_id,
  reply_markup=account_keyboard(acc_id, running, expired))

isEat = lambda t: bool(re.compile(r'^[0-9a-f]{160}$').match(t.strip()))
@bot.message_handler(commands=["add"])
def add(msg):
 s = msg.text.strip().split()
 if len(s) < 2: return bot.reply_to(msg, "/add [access/eat token]")
 token = s[1].strip()
 sent = bot.reply_to(msg, "Requesting..")
 if isEat(token):
  result = api_otrss(token)
  if "access_token" not in result:
   return bot.edit_message_text(
   "INVALID TOKEN\n```json\n%s\n```"%
 json.dumps(result, indent=2, ensure_ascii=False),
 chat_id=sent.chat.id, message_id=sent.message_id)
  access = result["access_token"][0]
 else:
  access = token
  result = api_otrss(access)
  if not result or "err" in result:
   return bot.edit_message_text("Invalid token",
   chat_id=sent.chat.id, message_id=sent.message_id)
 nickname = result.get("nickname", [""])[0]
 account_id = result.get("account_id", [""])[0]
 region = result.get("region", [""])[0]
 users = load()
 uid = str(msg.from_user.id)
 if uid not in users: users[uid] = {}
 count = str(len(users[uid]) + 1)
 users[uid][count] = {
  "access_token": access,
  "nickname": nickname,
  "account_id": account_id,
  "region": region}
 save(users)
 bot.edit_message_text(
 """ACCOUNT ADDED [%s]
nickname: %s
uid: %s
region: %s""" % (count, nickname, account_id, region),
  chat_id=sent.chat.id, message_id=sent.message_id)

@bot.message_handler(commands=["del"])
def delete(msg):
 s = msg.text.strip().split()
 if len(s) < 2: return bot.reply_to(msg, "/del [id]")
 aid = s[1].strip()
 uid = str(msg.from_user.id)
 users = load()
 if uid not in users or aid not in users[uid]:
  return bot.reply_to(msg, "ACCOUNT NOT FOUND")
 nickname = users[uid][aid].get("nickname", aid)
 del users[uid][aid]
 save(users)
 bot.reply_to(msg, "%s has been deleted" % nickname)

@bot.message_handler(commands=["accs"])
def accs(msg):
 uid = str(msg.from_user.id)
 users = load()
 accounts = users.get(uid, {})
 if not accounts:return bot.reply_to(msg, "NO ACCOUNTS.")
 bot.reply_to(msg, "LIST OF ACCOUNT", reply_markup=accs_keyboard(accounts))
  @bot.callback_query_handler(func=lambda c: c.data == "back_accs")
def back_accs(call):
 uid = str(call.from_user.id)
 users = load()
 accounts = users.get(uid, {})
 if not accounts: return bot.answer_callback_query(call.id, "NO ACCOUNTS.")
 bot.edit_message_text("LIST OF ACCOUNT", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=accs_keyboard(accounts))

@bot.callback_query_handler(func=lambda c: c.data.startswith("acc|"))
def select_account(call):
 aid = call.data.split("|")[1]
 uid = str(call.from_user.id)
 users = load()
 res = users.get(uid, {}).get(aid)
 if not res: return bot.answer_callback_query(call.id, "ACCOUNT NOT FOUND.")
 running = spam_is_running(res["access_token"])
 text, expired = _account_text(aid, res, running)
 bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=account_keyboard(aid, running, expired))

@bot.callback_query_handler(func=lambda c: c.data.startswith("toggle_spam|"))
def cb_toggle_spam(call):
 aid = call.data.split("|")[1]
 uid = str(call.from_user.id)
 users = load()
 res = users.get(uid, {}).get(aid)
 if not res: return bot.answer_callback_query(call.id, "ACCOUNT NOT FOUND.")
 access_token = res["access_token"]
 running = spam_is_running(access_token)
 if running:
  ok = spam_del(access_token)
  running = False
 else:
  ok = spam_add(access_token)
  running = ok
 text, expired = _account_text(aid, res, running)
 bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=account_keyboard(aid, running, expired))

@bot.callback_query_handler(func=lambda c: c.data.startswith("check_mail|"))
def cb_check_mail(call):
 acc_id = call.data.split("|")[1]
 uid = str(call.from_user.id)
 users = load()
 res = users.get(uid, {}).get(acc_id)
 if not res: return bot.answer_callback_query(call.id, "ACCOUNT NOT FOUND.")
 access_token = res["access_token"]
 bot.answer_callback_query(call.id, "Requesting...")
 r = api.get_bind_info(access_token)
 try: data = r.json() if r else {"e": "NO RESPONSE"}
 except: data = {"e": "REQUEST FAILED"}
 running = spam_is_running(access_token)
 _, expired = _account_text(acc_id, res, running)
 bot.edit_message_text("```json\n%s\n```" % json.dumps(data, indent=2, ensure_ascii=False), chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=account_keyboard(acc_id, running, expired))

@bot.callback_query_handler(func=lambda c: c.data.startswith("cancel_mail|"))
def cb_cancel_mail(call):
 acc_id = call.data.split("|")[1]
 uid = str(call.from_user.id)
 users = load()
 res = users.get(uid, {}).get(acc_id)
 if not res: return bot.answer_callback_query(call.id, "ACCOUNT NOT FOUND.")
 bot.edit_message_text("Confirm??", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=confirm_keyboard("cancel_mail", acc_id))

@bot.callback_query_handler(func=lambda c: c.data.startswith("logout|"))
def cb_logout(call):
 acc_id = call.data.split("|", 1)[1]
 uid = str(call.from_user.id)
 users = load()
 res = users.get(uid, {}).get(acc_id)
 if not res: return bot.answer_callback_query(call.id, "ACCOUNT NOT FOUND.")
 bot.edit_message_text("Confirm????", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=confirm_keyboard("logout", acc_id))

@bot.callback_query_handler(func=lambda c: c.data.startswith("confirm_no|"))
def cb_confirm_no(call):
 parts = call.data.split("|")
 acc_id = parts[2]
 uid = str(call.from_user.id)
 users = load()
 _show_account(call, acc_id, uid, users)

@bot.callback_query_handler(func=lambda c: c.data.startswith("confirm_yes|"))
def cb_confirm_yes(call):
 parts = call.data.split("|")
 action = parts[1]
 acc_id = parts[2]
 uid = str(call.from_user.id)
 users = load()
 info = users.get(uid, {}).get(acc_id)
 if not info: return bot.answer_callback_query(call.id, "ACCOUNT NOT FOUND.")
 access_token = info["access_token"]
 if action == "logout":
  res = api.Logout(access_token)
 elif action == "cancel_mail":
  res = api.cancel_request(access_token)
 else: return
 try: data = res.json() if res else {"e": "NO RESPONSE"}
 except: data = {"e": "REQUEST FAILED"}
 running = spam_is_running(access_token)
 _, expired = _account_text(acc_id, info, running)
 bot.edit_message_text("```json\n%s\n```" % json.dumps(data, indent=2, ensure_ascii=False), chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=account_keyboard(acc_id, running, expired))

@bot.callback_query_handler(func=lambda c: c.data.startswith("add_mail|"))
def cb_add_mail(call):
 acc_id = call.data.split("|")[1]
 uid = str(call.from_user.id)
 users = load()
 res = users.get(uid, {}).get(acc_id)
 if not res: return bot.answer_callback_query(call.id, "ACCOUNT NOT FOUND.")
 user_states[uid] = {"step": "email", "data": {"acc_id": acc_id, "message_id": call.message.message_id, "chat_id": call.message.chat.id}}
 bot.edit_message_text("Enter a valid email:", chat_id=call.message.chat.id, message_id=call.message.message_id)

@bot.message_handler(func=lambda m: str(m.from_user.id) in user_states and user_states[str(m.from_user.id)]["step"] == "email")
def handle_email(msg):
 uid = str(msg.from_user.id)
 email = msg.text.strip()
 state = user_states[uid]
 acc_id = state["data"]["acc_id"]
 users = load()
 info = users.get(uid, {}).get(acc_id)
 access_token = info["access_token"]
 chat_id = state["data"]["chat_id"]
 message_id = state["data"]["message_id"]
 res = api.send_otp(access_token, email)
 try: data = res.json() if res else {"e": "NO RESPONSE"}
 except: data = {"e": "REQUEST FAILED"}
 bot.delete_message(msg.chat.id, msg.message_id)
 if res and res.status_code == 200:
  state["step"] = "otp"
  state["data"]["email"] = email
  bot.edit_message_text("Enter OTP:", chat_id=chat_id, message_id=message_id)
 else:
  running = spam_is_running(access_token)
  _, expired = _account_text(acc_id, info, running)
  bot.edit_message_text("```json\n%s\n```" % json.dumps(data, indent=2, ensure_ascii=False), chat_id=chat_id, message_id=message_id, parse_mode="Markdown", reply_markup=account_keyboard(acc_id, running, expired))
  user_states.pop(uid, None)

@bot.message_handler(func=lambda m: str(m.from_user.id) in user_states and user_states[str(m.from_user.id)]["step"] == "otp")
def handle_otp(msg):
 uid = str(msg.from_user.id)
 otp = msg.text.strip()
 state = user_states[uid]
 acc_id = state["data"]["acc_id"]
 email = state["data"]["email"]
 users = load()
 info = users.get(uid, {}).get(acc_id)
 access_token = info["access_token"]
 chat_id = state["data"]["chat_id"]
 message_id = state["data"]["message_id"]
 res = api.verify_otp(access_token, email, otp)
 try: data = res.json() if res else {"e": "NO RESPONSE"}
 except: data = {"e": "REQUEST FAILED"}
 bot.delete_message(msg.chat.id, msg.message_id)
 verifier_token = data.get("verifier_token") or data.get("data", {}).get("verifier_token")
 if res and res.status_code == 200 and verifier_token:
  state["step"] = "secpass"
  state["data"]["verifier_token"] = verifier_token
  bot.edit_message_text("Enter security code (6 num):", chat_id=chat_id, message_id=message_id)
 else:
  running = spam_is_running(access_token)
  _, expired = _account_text(acc_id, info, running)
  bot.edit_message_text("```json\n%s\n```" % json.dumps(data, indent=2, ensure_ascii=False), chat_id=chat_id, message_id=message_id, parse_mode="Markdown", reply_markup=account_keyboard(acc_id, running, expired))
  user_states.pop(uid, None)

@bot.message_handler(func=lambda m: str(m.from_user.id) in user_states and user_states[str(m.from_user.id)]["step"] == "secpass")
def handle_secpass(msg):
 uid = str(msg.from_user.id)
 sec_pass = msg.text.strip()
 state = user_states[uid]
 acc_id = state["data"]["acc_id"]
 chat_id = state["data"]["chat_id"]
 message_id = state["data"]["message_id"]
 bot.delete_message(msg.chat.id, msg.message_id)
 if not re.fullmatch(r'\d{6}', sec_pass):
  bot.edit_message_text("Invalid!! It must be 6 digits, Re-enter", chat_id=chat_id, message_id=message_id)
  return
 email = state["data"]["email"]
 verifier_token = state["data"]["verifier_token"]
 users = load()
 info = users.get(uid, {}).get(acc_id)
 access_token = info["access_token"]
 res = api.create_bind_request(access_token, email, sec_pass, verifier_token)
 try: data = res.json() if res else {"e": "NO RESPONSE"}
 except: data = {"e": "REQUEST FAILED"}
 user_states.pop(uid, None)
 running = spam_is_running(access_token)
 _, expired = _account_text(acc_id, info, running)
 bot.edit_message_text("```json\n%s\n```" % json.dumps(data, indent=2, ensure_ascii=False), chat_id=chat_id, message_id=message_id, parse_mode="Markdown", reply_markup=account_keyboard(acc_id, running, expired))

@bot.message_handler(commands=["start"])
def start(m): bot.reply_to(m, """/add [access/eat token]
/del [id]\n/accs list of accounts""")

bot.infinity_polling(skip_pending=True)
