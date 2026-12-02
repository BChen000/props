#!/usr/bin/env python3
"""Marble Pop chat host: a bot for the live chats of your YouTube streams.

Posting as your channel, it greets new viewers, answers questions, thanks Super Chats and memberships,
posts your welcome message every 30 minutes and posts each stream's poll once. Replies are written by
Claude when an Anthropic API key is set, otherwise greetings come from templates and questions get no reply.

Once:   python3 -m pip install grpcio
        put client_secret.json (Google Cloud, OAuth client of type "Desktop app") in this folder
        optional, for AI replies: put your Anthropic API key in anthropic_key.txt in this folder
Run:    python3 chat_host.py              runs until Ctrl+C (the streams keep running)
        python3 chat_host.py --check      signs in and lists your live streams, posts nothing
        python3 chat_host.py --say "Hi!"  posts one message in every live chat, then quits
"""
import base64
import hashlib
import http.server
import json
import os
import queue
import random
import re
import secrets
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from collections import deque
from datetime import datetime, timedelta, timezone

# ---------------------------------------------------------------------------------------------- settings
# Each setting can be overridden with an environment variable named CHAT_HOST_<NAME>.
BOT_TAG = "🤖 "              # goes in front of every bot message; "" for none
MODEL = "claude-haiku-5-5"   # Claude model that writes the replies
WELCOME = ("Welcome to the stream! 👋 Grab a snack, relax and stay as long as you like 🎶 Pick your marble color "
           "⚪🔵🟠🩷🟢🟡🟣 and join our Discord community 💬 https://discord.gg/GfbHfPHnn (13+)")
WELCOME_EVERY_MIN = 30.0     # repost the welcome message this often in each chat (0 = never)
FIRST_WELCOME_S = 60         # the first welcome goes out this long after the bot joins a chat
POST_POLLS = 1               # post each stream's poll once (1) or not (0)
MIN_GAP_S = 20               # at least this long between two bot messages in one chat
MAX_PER_HOUR = 10            # bot messages per chat per hour, all kinds together
GREET_WAIT_S = 10            # wait this long after a newcomer's first message, to greet several at once
MAX_GREET_NAMES = 4
QUESTION_MAX_AGE_S = 180     # questions older than this get no answer
MAX_CONNECTS_PER_HOUR = 120  # chat-reading connections per chat per hour, at most (5 quota units each). YouTube
                             # closes these connections now and then; the next one picks up where it stopped
CONNECT_BURST = 6            # this many reconnects may come back to back before that limit spaces them out
IDLE_RECONNECT_S = 120       # replace a chat connection that has been silent this long (it may have died quietly)
DAILY_UNITS = 9500           # YouTube API quota units the bot may use per day (Google's default is 10,000)
CHECK_STREAMS_S = 120        # look for streams that started or ended this often

for _name in [n for n in list(globals()) if n.isupper()]:
    _env = os.environ.get("CHAT_HOST_" + _name)
    if _env is not None:
        _cur = globals()[_name]
        globals()[_name] = _env if isinstance(_cur, str) else type(_cur)(float(_env))

# What the bot knows about each stream. A live stream gets the first profile whose word appears in its
# stream key's name, else in its title.
STREAMS = [
    dict(name="spiral", keys=("default",), titles=("spiral", "marble run", "music box"),
         about="A rainbow spiral marble run: marbles roll down a spiral track around a pole and every colored step "
               "rings a calm bell. A Ring Escape game plays on the left side: 8 marbles try to escape 10 rings and "
               "the first one out wins the crown. The music is a 10-minute bell mix of public-domain tunes on repeat: "
               "Twinkle Twinkle, Jingle Bells, Ode to Joy, Deck the Halls, Row Row Row Your Boat, We Wish You a Merry "
               "Christmas, London Bridge, the Sugar Plum Fairy and God Rest Ye Merry Gentlemen; no song name is shown, "
               "so you can't tell which one is playing right now. Viewers pick a marble color: white, blue, orange, "
               "pink, green, yellow or purple.",
         poll=("Which marble is yours?", ["🔵 Blue", "🩷 Pink", "🟢 Green", "🟡 Yellow"])),
    dict(name="stairs", keys=("music",), titles=("lullab", "twinkle"),
         about="Marble Lullabies: marbles hop down a rainbow staircase and every step plays one note on bells. The "
               "songs loop: Twinkle Twinkle Little Star, Are You Sleeping (Frère Jacques), Mary Had a Little Lamb and "
               "Silent Night. The NOW PLAYING box shows the current song. Viewers pick a marble color: white, blue, "
               "orange, pink, green, yellow or purple.",
         poll=("Favorite lullaby?", ["⭐ Twinkle Twinkle", "🔔 Frère Jacques", "🐑 Mary Had a Little Lamb",
                                     "🌙 Silent Night"])),
    dict(name="twin", keys=("ring",), titles=("left or right", "two rainbow", "ode to joy"),
         about="Two rainbow staircases side by side: marbles hop down both and play classics on bells: Ode to Joy, "
               "Minuet in G, Greensleeves and Row, Row, Row Your Boat (also as a round). Viewers pick a side, left or "
               "right, and a marble color.",
         poll=("Left or right staircase?", ["⬅️ Left", "➡️ Right"])),
]
OTHER = dict(name="stream", about="A calm marble music stream from Marble Pop.", poll=None)

SYSTEM = """You are the chat host bot of Marble Pop, a YouTube channel of satisfying marble simulations with calm \
bell music, made with code and math. You write one short message for the live chat of the stream described below.

How to write:
- Under 150 characters. Warm, playful and simple, so young kids can read it. At most 2 emojis.
- Mention people by the @name you are given.
- Talk only about the stream: the marbles, colors, songs and the channel. Invite people to pick a marble color.

Rules:
- Never ask for or repeat personal information: age, school, where someone lives, real names, contact details or \
social accounts.
- Never write links. If someone asks for the Discord or the community, say the link is in the welcome message.
- If someone asks whether you are a bot or an AI, say yes, you are Marble Pop's chat bot.
- Don't make up facts about the channel, such as numbers, upload plans, giveaways or shout-outs.
- Reply with exactly SKIP when no reply is needed, or when the message is spam, rude, mean, sexual, about violence, \
self-harm, drugs, politics or religion, or anything else a kids' marble stream shouldn't answer."""

GREETINGS = ["Welcome {names}! 👋 Pick your marble color ⚪🔵🟠🩷🟢🟡🟣",
             "Hi {names}! 🎶 Which marble is yours?",
             "Glad you're here {names}! ✨ Comment your marble color",
             "Hello {names}! 🌈 Pick a marble and enjoy the music"]

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE = os.path.join(HERE, "youtube_token.json")
STATE_FILE = os.path.join(HERE, "chat_host_state.json")
LOG_FILE = os.path.join(HERE, "chat_host.log")
KEY_FILE = os.path.join(HERE, "anthropic_key.txt")
REST = os.environ.get("CHAT_HOST_REST_URL", "https://www.googleapis.com/youtube/v3")
GRPC_TARGET = os.environ.get("CHAT_HOST_GRPC_TARGET", "youtube.googleapis.com:443")
GRPC_METHOD = "/youtube.api.v3.V3DataLiveChatMessageService/StreamList"
ANTHROPIC_URL = os.environ.get("CHAT_HOST_ANTHROPIC_URL", "https://api.anthropic.com/v1/messages")
SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"

# liveChatMessage types (stream_list.proto, LiveChatMessageSnippet.TypeWrapper.Type)
TEXT, CHAT_ENDED, NEW_MEMBER, SUPER_CHAT, SUPER_STICKER, MILESTONE, GIFTING = 1, 4, 7, 15, 16, 17, 18
KINDS = {SUPER_CHAT: "Super Chat", SUPER_STICKER: "Super Sticker", NEW_MEMBER: "membership",
         MILESTONE: "membership milestone", GIFTING: "gifted memberships"}

try:
    from zoneinfo import ZoneInfo
    PACIFIC = ZoneInfo("America/Los_Angeles")   # Google resets the daily quota at midnight Pacific time
except Exception:
    PACIFIC = timezone(timedelta(hours=-8))

_log_lock = threading.Lock()


def log(text):
    line = datetime.now().strftime("%H:%M:%S ") + text
    with _log_lock:
        print(line, flush=True)
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(datetime.now().strftime("%Y-%m-%d ") + line + "\n")
        except OSError:
            pass


class ApiError(Exception):
    def __init__(self, status, reason, message):
        super().__init__(f"{status} {reason}: {message}")
        self.status, self.reason, self.message = status, reason, message


class SignInError(Exception):
    pass


def http_json(url, data=None, headers=None, form=False, method=None, timeout=30):
    headers = dict(headers or {})
    body = None
    if data is not None:
        body = urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
    request = urllib.request.Request(url, data=body, headers=headers, method=method or ("POST" if body else "GET"))
    try:
        with urllib.request.urlopen(request, timeout=timeout) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        raw = e.read()
        reason, message = "", raw[:300].decode("utf-8", "replace")
        try:
            j = json.loads(raw)
            err = j.get("error")
            if isinstance(err, dict):
                message = err.get("message", message)
                reason = (err.get("errors") or [{}])[0].get("reason") or err.get("status") or err.get("type") or ""
            elif err:
                reason, message = str(err), j.get("error_description", message)
        except (ValueError, AttributeError):
            pass
        raise ApiError(e.code, reason, message) from None
    return json.loads(raw) if raw else {}


class State:
    """Quota units used today (Pacific time) and which broadcasts already got their poll, kept in a file."""

    def __init__(self):
        self.lock = threading.Lock()
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                self.d = json.load(f)
        except (OSError, ValueError):
            self.d = {}
        self.d.setdefault("polled", [])

    def _today(self):
        day = datetime.now(PACIFIC).strftime("%Y-%m-%d")
        if self.d.get("day") != day:
            self.d["day"], self.d["units"] = day, 0

    def units(self):
        with self.lock:
            self._today()
            return self.d["units"]

    def can(self, n):
        return self.units() + n <= DAILY_UNITS

    def spend(self, n):
        with self.lock:
            self._today()
            self.d["units"] += n
            self._save()

    def used_up(self):
        with self.lock:
            self._today()
            self.d["units"] = max(self.d["units"], DAILY_UNITS)
            self._save()

    def polled(self, broadcast_id):
        with self.lock:
            return broadcast_id in self.d["polled"]

    def mark_polled(self, broadcast_id):
        with self.lock:
            self.d["polled"] = (self.d["polled"] + [broadcast_id])[-200:]
            self._save()

    def _save(self):
        with open(STATE_FILE + ".tmp", "w", encoding="utf-8") as f:
            json.dump(self.d, f)
        os.replace(STATE_FILE + ".tmp", STATE_FILE)


def find_client_secret():
    names = sorted(os.listdir(HERE))
    for name in ["client_secret.json"] + names:
        if name.startswith("client_secret") and name.endswith(".json") and os.path.isfile(os.path.join(HERE, name)):
            return os.path.join(HERE, name)
    return None


class Google:
    """Signs in as the channel (OAuth for desktop apps: browser, loopback redirect, PKCE) and keeps the token."""

    def __init__(self, client_secret_path):
        with open(client_secret_path, encoding="utf-8") as f:
            cs = json.load(f)
        cs = cs.get("installed") or cs.get("web") or cs
        self.client_id, self.client_secret = cs["client_id"], cs.get("client_secret", "")
        self.auth_uri = cs.get("auth_uri", "https://accounts.google.com/o/oauth2/auth")
        self.token_uri = os.environ.get("CHAT_HOST_TOKEN_URL") or cs.get("token_uri", "https://oauth2.googleapis.com/token")
        self.lock = threading.Lock()
        self.access, self.expiry = None, 0.0
        try:
            with open(TOKEN_FILE, encoding="utf-8") as f:
                self.refresh = json.load(f).get("refresh_token")
        except (OSError, ValueError):
            self.refresh = None

    def token(self, fresh=False):
        with self.lock:
            if not fresh and self.access and time.time() < self.expiry - 120:
                return self.access
            if self.refresh:
                try:
                    self._got(http_json(self.token_uri, {"client_id": self.client_id, "client_secret": self.client_secret,
                                                         "refresh_token": self.refresh, "grant_type": "refresh_token"},
                                        form=True))
                    return self.access
                except ApiError as e:
                    if e.status not in (400, 401):
                        raise
                    log(f"Google sign-in expired ({e.reason or e.status}), so it has to be done again.")
            self._sign_in()
            return self.access

    def _got(self, r):
        self.access = r["access_token"]
        self.expiry = time.time() + float(r.get("expires_in", 3600))
        if r.get("refresh_token"):
            self.refresh = r["refresh_token"]
            with open(TOKEN_FILE, "w", encoding="utf-8") as f:
                json.dump({"refresh_token": self.refresh}, f)
            os.chmod(TOKEN_FILE, 0o600)

    def _sign_in(self):
        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        state = secrets.token_urlsafe(16)
        got = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).items()}
                if q.get("state") == state and ("code" in q or "error" in q):
                    got.update(q)
                text = ("Signed in. You can close this tab and go back to Terminal." if "code" in got
                        else "Sign-in was cancelled." if got else "Waiting for Google...")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"<html><body style='font:20px sans-serif;margin:40px'>{text}</body></html>".encode())

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        server.timeout = 1
        redirect = f"http://127.0.0.1:{server.server_port}/"
        url = self.auth_uri + "?" + urllib.parse.urlencode({
            "client_id": self.client_id, "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
            "access_type": "offline", "prompt": "consent", "state": state,
            "code_challenge": challenge, "code_challenge_method": "S256"})
        log("Sign in to Google in the browser window that opened. Pick the channel your streams are on, then Allow.")
        log("No browser window? Open this link: " + url)
        webbrowser.open(url)
        deadline = time.time() + 600
        while not got and time.time() < deadline:
            server.handle_request()
        server.server_close()
        if "code" not in got:
            raise SignInError("Google sign-in didn't finish: " + got.get("error", "timed out after 10 minutes"))
        self._got(http_json(self.token_uri, {
            "code": got["code"], "client_id": self.client_id, "client_secret": self.client_secret,
            "redirect_uri": redirect, "grant_type": "authorization_code", "code_verifier": verifier}, form=True))


class YouTube:
    def __init__(self, google, state):
        self.google, self.state, self.keys = google, state, {}

    def call(self, method, path, params, body=None, cost=1):
        self.state.spend(cost)
        url = REST + path + "?" + urllib.parse.urlencode(params)
        try:
            return http_json(url, body, {"Authorization": "Bearer " + self.google.token()}, method=method)
        except ApiError as e:
            if e.status != 401:
                raise
            return http_json(url, body, {"Authorization": "Bearer " + self.google.token(fresh=True)}, method=method)

    def me(self):
        items = self.call("GET", "/channels", {"part": "snippet", "mine": "true"}).get("items") or []
        if not items:
            raise SignInError("That Google account has no YouTube channel. Delete youtube_token.json, run again "
                              "and pick the channel when signing in.")
        return items[0]["id"], items[0]["snippet"]["title"]

    def live_now(self):
        r = self.call("GET", "/liveBroadcasts", {"part": "id,snippet,contentDetails,status", "broadcastStatus": "active",
                                                  "broadcastType": "all", "maxResults": 50})
        return [b for b in r.get("items", []) if b.get("snippet", {}).get("liveChatId")]

    def key_names(self, stream_ids):
        """Names of the stream keys, asked once per key."""
        missing = [i for i in stream_ids if i not in self.keys]
        if missing:
            r = self.call("GET", "/liveStreams", {"part": "snippet", "id": ",".join(missing), "maxResults": 50})
            self.keys.update({i: "" for i in missing})
            self.keys.update({s["id"]: s.get("snippet", {}).get("title", "") for s in r.get("items", [])})
        return {i: self.keys[i] for i in stream_ids}

    def say(self, chat_id, text):
        self.call("POST", "/liveChat/messages", {"part": "snippet"}, {"snippet": {
            "liveChatId": chat_id, "type": "textMessageEvent", "textMessageDetails": {"messageText": text}}}, cost=20)

    def poll(self, chat_id, question, options):
        self.call("POST", "/liveChat/messages", {"part": "snippet"}, {"snippet": {
            "liveChatId": chat_id, "type": "pollEvent",
            "pollDetails": {"metadata": {"questionText": question,
                                         "options": [{"optionText": o} for o in options]}}}}, cost=20)


# -------------------------------------------------------- protobuf wire format for liveChatMessages.streamList
# Field numbers from YouTube's stream_list.proto. Only the fields the bot uses are read.

def _varint(n):
    out = bytearray()
    while True:
        byte, n = n & 0x7F, n >> 7
        out.append(byte | (0x80 if n else 0))
        if not n:
            return bytes(out)


def _field(num, text):
    data = text.encode()
    return _varint(num << 3 | 2) + _varint(len(data)) + data


def encode_request(chat_id, page_token=None, parts=("snippet", "authorDetails")):
    out = _field(1, chat_id)                                    # live_chat_id
    if page_token:
        out += _field(99, page_token)                           # page_token
    return out + b"".join(_field(100, p) for p in parts)        # part


def _read_varint(buf, i):
    shift = result = 0
    while True:
        b = buf[i]
        i += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, i
        shift += 7


def _fields(buf):
    out, i = {}, 0
    while i < len(buf):
        key, i = _read_varint(buf, i)
        num, wire = key >> 3, key & 7
        if wire == 0:
            val, i = _read_varint(buf, i)
        elif wire == 2:
            size, i = _read_varint(buf, i)
            val, i = bytes(buf[i:i + size]), i + size
        elif wire in (1, 5):
            size = 8 if wire == 1 else 4
            val, i = bytes(buf[i:i + size]), i + size
        else:
            raise ValueError(f"unexpected protobuf wire type {wire}")
        out.setdefault(num, []).append(val)
    return out


def _str(f, num):
    v = f.get(num)
    return v[0].decode("utf-8", "replace") if v and isinstance(v[0], bytes) else ""


def _num(f, num):
    v = f.get(num)
    return v[0] if v and isinstance(v[0], int) else 0


def _msg(f, num):
    v = f.get(num)
    return _fields(v[0]) if v and isinstance(v[0], bytes) else {}


def decode_response(raw):
    r = _fields(raw)
    items = []
    for blob in r.get(1007, []):                                # items
        m = _fields(blob)
        snippet, author = _msg(m, 2), _msg(m, 3)
        paid = _msg(snippet, 27) or _msg(snippet, 28)           # super_chat_details / super_sticker_details
        items.append({
            "id": _str(m, 101), "type": _num(snippet, 1), "at": _str(snippet, 4),
            "text": _str(_msg(snippet, 19), 1) or _str(snippet, 16),   # text_message_details / display_message
            "author": _str(author, 10101) or _str(snippet, 301), "name": _str(author, 103),
            "owner": bool(_num(author, 5)), "amount": _str(paid, 3), "comment": _str(paid, 4)})
    return {"items": items, "next": _str(r, 100602), "offline": _str(r, 2)}


def parse_time(s):
    m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d+)?(Z|[+-]\d\d:?\d\d)?$", (s or "").strip())
    if not m:
        return time.time()
    base, frac, tz = m.groups()
    zone = timezone.utc
    if tz and tz != "Z":
        zone = timezone((1 if tz[0] == "+" else -1) * timedelta(hours=int(tz[1:3]), minutes=int(tz[-2:])))
    return datetime.strptime(base, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=zone).timestamp() + float(frac or 0)


def _watch(call, heard, idle, done):
    """Cancels a chat connection that has been silent for IDLE_RECONNECT_S, so read_chat opens a fresh one."""
    while not done.wait(1.0):
        if time.time() - heard[0] > IDLE_RECONNECT_S:
            idle[0] = True
            call.cancel()
            return


def read_chat(chat, google, state, events, grpc, stream_list):
    """Reads one live chat over streamList connections. When YouTube closes one (it does so now and then), or one
    goes silent, the next connection resumes where the last left off, at once. Reconnects are spaced out only as much
    as MAX_CONNECTS_PER_HOUR needs to keep the daily quota safe."""
    token, backoff, parts = None, 5, ("snippet", "authorDetails")
    budget, budget_at, last, quota_noted = float(CONNECT_BURST), time.time(), 0.0, False
    while chat.alive:
        now = time.time()
        budget = min(float(CONNECT_BURST), budget + (now - budget_at) * MAX_CONNECTS_PER_HOUR / 3600)
        budget_at = now
        wait = max((1 - budget) * 3600 / MAX_CONNECTS_PER_HOUR, last + 1 - now)
        if wait > 0:
            time.sleep(min(wait, 30.0))
            continue
        if not state.can(5):
            if not quota_noted:
                log(f"{chat.tag} today's YouTube API quota is used up; chat reading resumes after midnight Pacific.")
                quota_noted = True
            time.sleep(60)
            continue
        budget -= 1
        last = now
        chat.connects.append(now)
        state.spend(5)
        heard, idle, done = [now], [False], threading.Event()
        try:
            call = stream_list(encode_request(chat.id, token, parts),
                               metadata=(("authorization", "Bearer " + google.token()),))
            chat.call = call
            threading.Thread(target=_watch, args=(call, heard, idle, done), daemon=True).start()
            for raw in call:
                heard[0] = time.time()
                resp = decode_response(raw)
                token = resp["next"] or token
                if resp["items"]:
                    events.put((chat, resp["items"]))
                if resp["offline"]:
                    events.put((chat, None))
                    return
                backoff = 5
            continue                                            # YouTube closed the connection: open the next one
        except grpc.RpcError as e:
            if not chat.alive:
                return
            code = e.code()
            if idle[0] and code == grpc.StatusCode.CANCELLED:
                continue                                        # silent too long: open a fresh one
            if code == grpc.StatusCode.DEADLINE_EXCEEDED:
                continue
            if code in (grpc.StatusCode.FAILED_PRECONDITION, grpc.StatusCode.NOT_FOUND):
                log(f"{chat.tag} chat closed ({e.details()})")
                events.put((chat, None))
                return
            if code == grpc.StatusCode.INVALID_ARGUMENT:
                if token:
                    token = None                                # start again from the recent messages
                elif len(parts) > 1:
                    parts = ("snippet",)
                    log(f"{chat.tag} YouTube refused the author details, so names won't be known.")
            if code == grpc.StatusCode.RESOURCE_EXHAUSTED:
                backoff = max(backoff, 15)
            if code == grpc.StatusCode.UNAUTHENTICATED:
                google.access = None
            log(f"{chat.tag} chat connection: {code.name} {e.details() or ''}; reconnecting in {backoff} s")
        except Exception as e:
            if not chat.alive:
                return
            log(f"{chat.tag} chat connection error: {e}; reconnecting in {backoff} s")
        finally:
            done.set()
        if not chat.alive:
            return
        lasted = time.time() - last
        time.sleep(2 if lasted > 60 else backoff)
        backoff = 5 if lasted > 60 else min(backoff * 2, 120)


def fit(text, limit=200):
    """YouTube chat messages are at most 200 characters."""
    if len(text.encode("utf-16-le")) // 2 <= limit:
        return text
    out = ""
    for word in text.split(" "):
        longer = f"{out} {word}" if out else word
        if len((longer + "…").encode("utf-16-le")) // 2 > limit:
            break
        out = longer
    return out + "…"


ASK =re.compile(r"\?|\b(bot|ai|marble ?pop|admin|owner|song|music|how|what|why|who|when|which|where)\b", re.I)


def wants_answer(text):
    lower = text.lower()
    if lower.startswith("@") and not re.search(r"marble ?pop|\bbot\b", lower):
        return False                                            # talking to someone else
    return len(text) >= 4 and bool(ASK.search(text))


class Host:
    """Writes the bot's messages: with Claude when there's an API key, else from templates."""

    def __init__(self, key):
        self.key = key

    def _ask(self, chat, task):
        """None = no key, "" = Claude failed, "SKIP" = no reply wanted, else the message."""
        if not self.key:
            return None
        transcript = "\n".join(f"{n}: {t}" for n, t in chat.recent) or "(quiet so far)"
        prompt = (f"Stream: {chat.p['about']}\nStream title: {chat.title}\n\nRecent chat, oldest first:\n{transcript}"
                  f"\n\nYour task: {task}\nWrite only the chat message, or SKIP.")
        body = {"model": MODEL, "max_tokens": 200, "system": SYSTEM, "messages": [{"role": "user", "content": prompt}]}
        try:
            r = http_json(ANTHROPIC_URL, body, {"x-api-key": self.key, "anthropic-version": "2023-06-01"}, timeout=40)
        except (ApiError, OSError) as e:
            log(f"{chat.tag} Claude didn't answer: {e}")
            return ""
        text = "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")
        text = " ".join(re.sub(r"https?://\S+|www\.\S+", "", text).split()).strip('"').strip()
        return "SKIP" if not text or text.upper().startswith("SKIP") else text

    def greet(self, chat, people):
        lines = "\n".join(f"- {n}: {t}" for n, t in people)
        text = self._ask(chat, "Welcome these viewers, who just sent their first message, in one message that "
                               "mentions each of them. Leave out anyone whose message isn't OK for a kids' stream."
                               f"\n{lines}")
        if text == "SKIP":
            return None
        return text or random.choice(GREETINGS).format(names=" ".join(n for n, _ in people))

    def answer(self, chat, name, text):
        reply = self._ask(chat, f'Reply to {name}, who wrote: "{text}". Mention them.')
        return None if reply in (None, "", "SKIP") else reply

    def thank(self, chat, m):
        what = KINDS.get(m["type"], "support") + (f" ({m['amount']})" if m["amount"] else "")
        said = f' They wrote: "{m["comment"]}"' if m["comment"] else ""
        text = self._ask(chat, f"Thank {m['name']} for their {what}.{said}")
        if text == "SKIP":
            return None
        return text or f"Thank you {m['name']} for the {KINDS.get(m['type'], 'support')}! 💖"


class Chat:
    def __init__(self, broadcast, profile, me_id, state, answers):
        snippet = broadcast["snippet"]
        self.id, self.broadcast_id, self.title = snippet["liveChatId"], broadcast["id"], snippet.get("title", "")
        self.p, self.me, self.state, self.answers = profile, me_id, state, answers
        self.tag = f"[{profile['name']}]"
        self.alive, self.call = True, None
        self.joined = time.time()
        self.seen, self.seen_order = set(), deque()
        self.known, self.greet = set(), {}
        self.questions, self.thanks = deque(maxlen=3), deque(maxlen=5)
        self.recent = deque(maxlen=12)
        self.last_post, self.posts, self.connects = 0.0, deque(), deque()
        self.next_welcome = (self.joined + FIRST_WELCOME_S) if WELCOME and WELCOME_EVERY_MIN > 0 else float("inf")
        self.poll_due = bool(POST_POLLS and profile.get("poll") and not state.polled(self.broadcast_id))

    def stop(self):
        self.alive = False
        if self.call is not None:
            self.call.cancel()

    def take(self, m):
        if not m["id"] or m["id"] in self.seen:
            return
        self.seen.add(m["id"])
        self.seen_order.append(m["id"])
        if len(self.seen_order) > 5000:
            self.seen.discard(self.seen_order.popleft())
        if m["type"] == CHAT_ENDED:
            self.alive = False
            return
        name, text = m["name"] or "friend", " ".join(m["text"].split())
        mine = m["author"] == self.me or m["owner"]
        if text:
            self.recent.append(("Marble Pop (host)" if mine else name, text))
        if mine:
            return
        if parse_time(m["at"]) < self.joined - 15:             # chat history sent on connect
            self.known.add(m["author"])
            return
        if m["type"] in KINDS:
            log(f"{self.tag} {name} sent a {KINDS[m['type']]} {m['amount']}".rstrip())
            self.thanks.append(m)
            self.known.add(m["author"])
            self.greet.pop(m["author"], None)
            return
        if m["type"] != TEXT or not text:
            return
        log(f"{self.tag} {name}: {text}")
        if self.answers and wants_answer(text):
            self.questions.append((name, text, time.time()))
            self.known.add(m["author"])
            self.greet.pop(m["author"], None)
        elif m["author"] not in self.known:
            self.known.add(m["author"])
            self.greet[m["author"]] = (name, text, time.time())

    def tick(self, yt, host):
        now = time.time()
        if not self.alive or now - self.last_post < MIN_GAP_S:
            return
        while self.posts and now - self.posts[0] > 3600:
            self.posts.popleft()
        if len(self.posts) >= MAX_PER_HOUR or not self.state.can(20):
            return
        if self.poll_due:
            self.poll_due = False
            self.state.mark_polled(self.broadcast_id)
            question, options = self.p["poll"]
            self._post(yt, lambda: yt.poll(self.id, question, options), f"poll: {question} {' / '.join(options)}")
            return
        while self.thanks:
            text = host.thank(self, self.thanks.popleft())
            if text:
                self.say(yt, text)
                return
        while self.questions and now - self.questions[0][2] > QUESTION_MAX_AGE_S:
            self.questions.popleft()
        if self.questions:
            name, text, _ = self.questions.popleft()
            reply = host.answer(self, name, text)
            if reply:
                self.say(yt, reply)
            else:
                log(f"{self.tag} (no reply to {name})")
            return
        for author in [a for a, (_, _, t) in self.greet.items() if now - t > 600]:
            del self.greet[author]
        if self.greet and now - min(t for _, _, t in self.greet.values()) >= GREET_WAIT_S:
            batch = sorted(self.greet.items(), key=lambda kv: kv[1][2])[:MAX_GREET_NAMES]
            for author, _ in batch:
                del self.greet[author]
            text = host.greet(self, [(n, t) for _, (n, t, _) in batch])
            if text:
                self.say(yt, text)
            return
        if now >= self.next_welcome:
            self.next_welcome = now + WELCOME_EVERY_MIN * 60
            self.say(yt, WELCOME)

    def say(self, yt, text):
        text = fit(BOT_TAG + text)
        self._post(yt, lambda: yt.say(self.id, text), text)

    def _post(self, yt, send, label):
        self.last_post = time.time()
        self.posts.append(self.last_post)
        try:
            send()
            log(f"{self.tag} → {label}")
        except ApiError as e:
            log(f"{self.tag} couldn't post: {e}")
            if e.reason in ("liveChatEnded", "liveChatNotFound", "liveChatDisabled"):
                self.alive = False
            elif e.reason in ("quotaExceeded", "dailyLimitExceeded"):
                self.state.used_up()
                log("YouTube API quota is used up for today; the bot stops posting until midnight Pacific time.")
            elif e.reason == "rateLimitExceeded":
                self.last_post = time.time() + 60
        except OSError as e:
            log(f"{self.tag} couldn't post (network): {e}")


def pick_profile(key_name, title):
    key_name, title = key_name.lower(), title.lower()
    for p in STREAMS:
        if any(w in key_name for w in p["keys"]):
            return p
    for p in STREAMS:
        if any(w in title for w in p["titles"]):
            return p
    return OTHER


def find_streams(yt):
    live = yt.live_now()
    names = yt.key_names(sorted({b.get("contentDetails", {}).get("boundStreamId") for b in live} - {None, ""}))
    return [(b, names.get(b.get("contentDetails", {}).get("boundStreamId"), "")) for b in live]


def main(argv):
    secret = find_client_secret()
    if not secret:
        sys.exit(f"Put client_secret.json (Google Cloud, OAuth client of type Desktop app) in {HERE} first.")
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key and os.path.exists(KEY_FILE):
        with open(KEY_FILE, encoding="utf-8") as f:
            key = f.read().strip()
    state = State()
    yt = YouTube(Google(secret), state)
    try:
        me_id, me_title = yt.me()
    except (ApiError, SignInError, OSError) as e:
        sys.exit(f"Couldn't sign in to YouTube: {e}")
    log(f"Signed in as {me_title}. Quota used today: {state.units()} of {DAILY_UNITS} units.")

    if argv[:1] == ["--check"] or argv[:1] == ["--say"]:
        found = find_streams(yt)
        if not found:
            log("No live streams right now.")
        for b, key_name in found:
            p = pick_profile(key_name, b["snippet"].get("title", ""))
            log(f"[{p['name']}] live: {b['snippet'].get('title', '')} (key: {key_name or '?'})")
            if argv[:1] == ["--say"] and len(argv) > 1:
                chat = Chat(b, p, me_id, state, False)
                chat.say(yt, " ".join(argv[1:]))
        return

    try:
        import grpc
    except ImportError:
        sys.exit("The chat host needs grpcio once. Run:  python3 -m pip install grpcio   then run this again.")
    if os.environ.get("CHAT_HOST_GRPC_INSECURE"):
        channel = grpc.insecure_channel(GRPC_TARGET)
    else:
        channel = grpc.secure_channel(GRPC_TARGET, grpc.ssl_channel_credentials())
    stream_list = channel.unary_stream(GRPC_METHOD, request_serializer=lambda b: b, response_deserializer=lambda b: b)

    host = Host(key)
    log("AI replies are on (" + MODEL + ")." if key else
        "AI replies are off (no anthropic_key.txt): greetings use templates and questions get no answer.")
    log("Ctrl+C stops the chat host. The streams keep running.")
    events, chats, ended = queue.Queue(), {}, set()
    next_check = next_report = 0.0
    idle_said = False
    try:
        while True:
            now = time.time()
            if now >= next_check:
                next_check = now + CHECK_STREAMS_S
                try:
                    found = find_streams(yt)
                    live_ids = {b["snippet"]["liveChatId"] for b, _ in found}
                    for chat_id in [c for c in chats if c not in live_ids]:
                        chat = chats.pop(chat_id)
                        chat.stop()
                        log(f"{chat.tag} stream is no longer live; left its chat.")
                    for b, key_name in found:
                        if b["snippet"]["liveChatId"] in chats or b["snippet"]["liveChatId"] in ended:
                            continue
                        chat = Chat(b, pick_profile(key_name, b["snippet"].get("title", "")), me_id, state, bool(key))
                        chats[chat.id] = chat
                        threading.Thread(target=read_chat, args=(chat, yt.google, state, events, grpc, stream_list),
                                         daemon=True).start()
                        log(f"{chat.tag} joined the chat of: {chat.title} (key: {key_name or '?'})")
                    if not found and not idle_said:
                        log(f"No live streams right now. Checking every {CHECK_STREAMS_S // 60 or 1} min.")
                    idle_said = not found
                except (ApiError, SignInError, OSError) as e:
                    log(f"Couldn't check for live streams: {e}")
            if now >= next_report:
                if next_report:
                    for c in chats.values():
                        conns = sum(1 for t in list(c.connects) if now - t < 3600)
                        posts = sum(1 for t in list(c.posts) if now - t < 3600)
                        log(f"{c.tag} last hour: {posts} posts, {conns} chat connections")
                    log(f"Quota used today: {state.units()} of {DAILY_UNITS} units.")
                next_report = now + 3600
            try:
                chat, items = events.get(timeout=1)
                while True:
                    if items is None:
                        chat.alive = False
                    else:
                        for m in items:
                            chat.take(m)
                    chat, items = events.get_nowait()
            except queue.Empty:
                pass
            for chat_id, chat in list(chats.items()):
                if not chat.alive:
                    log(f"{chat.tag} stream ended; left its chat.")
                    chats.pop(chat_id).stop()
                    ended.add(chat_id)
                    continue
                try:
                    chat.tick(yt, host)
                except (SignInError, OSError, ApiError) as e:
                    log(f"{chat.tag} error: {e}")
    except KeyboardInterrupt:
        for chat in chats.values():
            chat.stop()
        log("Chat host stopped.")


if __name__ == "__main__":
    main(sys.argv[1:])
