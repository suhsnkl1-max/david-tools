#!/usr/bin/env python3
"""Schedule posts on Instagram and TikTok through Zernio's free plan (two accounts).

Standard library only. The key lives on this computer only, in ~/.config/zernio/key (chmod 600); it is read here,
never printed, never logged. API: https://zernio.com/api/v1, "Authorization: Bearer sk_...".

  zernio.py setkey                           ask for the key (hidden typing) and save it
  zernio.py accounts                         the connected accounts
  zernio.py schedule --platforms ig,tt --date 2026-12-01 --time 19:00 --caption-file cap.txt FILE [FILE ...]
                     [--title "..."] [--dry]  one video, or up to 20 images for a carousel
  zernio.py status POST_ID
  zernio.py cancel POST_ID
  zernio.py move POST_ID --date ... --time ...

Every answer is one JSON line on stdout. A refusal is {"error": "<Hebrew line>"} with exit code 1.
"""
import argparse, json, os, sys, termios, time, uuid, urllib.request, urllib.error
from datetime import datetime

BASE = "https://zernio.com/api/v1"
KEY_FILE = os.environ.get("ZERNIO_KEY_FILE") or os.path.expanduser("~/.config/zernio/key")
FREE = ("instagram", "tiktok")
CODE = {"ig": "instagram", "tt": "tiktok"}
CTYPE = {".mp4": "video/mp4", ".mov": "video/quicktime", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
         ".png": "image/png", ".webp": "image/webp"}


class Refusal(Exception):
    pass


class BadKey(Refusal):
    """Zernio does not know this key"""


def tz():
    """this computer's own zone, read on every call so it follows the Mac when the owner travels"""
    try:
        return os.path.realpath("/etc/localtime").split("/zoneinfo/", 1)[1]
    except IndexError:
        return "Asia/Jerusalem"


def key():
    try:
        k = open(KEY_FILE, encoding="utf-8").read().strip()
    except OSError:
        raise Refusal("זרניו עוד לא מחובר: אין מפתח במחשב")
    if not k.startswith("sk_"):
        raise Refusal("המפתח של זרניו לא נראה תקין (הוא צריך להתחיל ב-sk_)")
    return k


def call(method, path, body=None, headers=None, timeout=60):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + key(), "Content-Type": "application/json",
                                          **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        try:
            d = json.loads(e.read() or b"{}")
        except ValueError:
            d = {}
        if e.code == 401:
            raise BadKey("זרניו לא מכיר את המפתח. צריך ליצור מפתח חדש בדשבורד ולשמור אותו שוב") from None
        raise Refusal(f"זרניו החזיר {e.code}: {d.get('error') or d.get('message') or e.reason}") from None
    except urllib.error.URLError as e:
        raise Refusal(f"אין חיבור לזרניו: {e.reason}") from None


def accounts():
    _, d = call("GET", "/accounts")
    acc = [a for a in d.get("accounts", []) if a.get("isActive", True) and a.get("enabled", True)]
    extra = [a.get("platform") for a in acc if a.get("platform") not in FREE]
    if extra or len(acc) > 2:
        raise Refusal("בזרניו מחוברים יותר מאינסטגרם וטיקטוק. חשבון שלישי עולה כסף: "
                      "צריך לנתק אותו בדשבורד של זרניו, ורק אז מתזמנים.")
    out = {}
    for a in acc:
        if a.get("needsReconnection"):
            raise Refusal(f"צריך לחבר מחדש את {a.get('platform')} בזרניו")
        out[a["platform"]] = {"id": a["_id"], "username": a.get("username") or a.get("displayName") or ""}
    return out


def upload(path):
    ext = os.path.splitext(path)[1].lower()
    ctype = CTYPE.get(ext)
    if not ctype:
        raise Refusal(f"זרניו לא מקבל קבצים מסוג {ext}")
    _, d = call("POST", "/media/presign", {"filename": os.path.basename(path), "contentType": ctype,
                                          "size": os.path.getsize(path)})
    with open(path, "rb") as f:
        req = urllib.request.Request(d["uploadUrl"], method="PUT", data=f.read(), headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            if r.status not in (200, 201, 204):
                raise Refusal(f"ההעלאה לזרניו נכשלה ({r.status})")
    except urllib.error.HTTPError as e:
        raise Refusal(f"ההעלאה לזרניו נכשלה ({e.code})") from None
    return {"url": d["publicUrl"], "type": "video" if ctype.startswith("video") else "image"}


def body_for(p, account_id, media, caption, title, date, time_, dry):
    body = {"content": caption, "mediaItems": media, "scheduledFor": f"{date}T{time_}:00", "timezone": tz(),
            "platforms": [{"platform": CODE[p], "accountId": account_id}]}
    video = any(m["type"] == "video" for m in media)
    if p == "ig":
        body["platforms"][0]["platformSpecificData"] = {"shareToFeed": True}
    else:
        tt = {"privacy_level": "PUBLIC_TO_EVERYONE", "allow_comment": True,
              "content_preview_confirmed": True, "express_consent_given": True}
        if video:
            tt.update(allow_duet=True, allow_stitch=True, video_made_with_ai=False)
        else:  # photo mode: a 90-character title, the caption goes to the description
            tt.update(media_type="photo", photo_cover_index=0, auto_add_music=True, description=caption[:4000])
            first = caption.strip().splitlines()[0] if caption.strip() else ""
            body["content"] = (title or first)[:90]
        body["tiktokSettings"] = tt
    if dry:
        body["dryRun"] = True
    return body


def when(date, time_):
    """a real date and time on this computer's clock, not in the past"""
    try:
        t = datetime.strptime(f"{date} {time_}", "%Y-%m-%d %H:%M")
    except ValueError:
        raise Refusal("תאריך ושעה צריכים להיות בצורה 2026-12-01 ו-19:00")
    if t <= datetime.now():
        raise Refusal("השעה הזו כבר עברה לפי השעון של המחשב")
    return t.strftime("%Y-%m-%d"), t.strftime("%H:%M")


def schedule(a):
    a.date, a.time = when(a.date, a.time)
    plats = [p.strip() for p in a.platforms.split(",") if p.strip()]
    if not plats or any(p not in CODE for p in plats):
        raise Refusal("פלטפורמות: ig, tt או שתיהן")
    files = [os.path.abspath(f) for f in a.files]
    for f in files:
        if not os.path.isfile(f):
            raise Refusal(f"לא מצאתי את הקובץ {f}")
    videos = [f for f in files if CTYPE.get(os.path.splitext(f)[1].lower(), "").startswith("video")]
    if videos and len(files) > 1:
        raise Refusal("פוסט אחד הוא סרטון אחד, או עד 20 תמונות לקרוסלה. לא שניהם יחד")
    if len(files) > 20:
        raise Refusal("עד 20 תמונות בקרוסלה")
    caption = open(a.caption_file, encoding="utf-8").read().strip() if a.caption_file else ""
    acc = accounts()
    missing = [CODE[p] for p in plats if CODE[p] not in acc]
    if missing:
        raise Refusal(f"בזרניו לא מחובר: {', '.join(missing)}")
    media = [upload(f) for f in files]
    out = []
    for p in plats:
        if a.dry and p == "ig":  # Zernio checks a dry run on TikTok only
            out.append({"platform": "instagram", "dry": "not supported by Zernio"})
            continue
        idem = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{'|'.join(files)}|{p}|{a.date}|{a.time}|{int(time.time()) // 600}"))
        status, d = call("POST", "/posts", body_for(p, acc[CODE[p]]["id"], media, caption, a.title, a.date, a.time,
                                                    a.dry), {"Idempotency-Key": idem})
        if a.dry:
            out.append({"platform": CODE[p], "dry": True, "ok": status < 300})
            continue
        pid = (d.get("post") or {}).get("_id")
        if status == 207 or not pid:
            res = (d.get("platformResults") or [{}])[0]
            out.append({"platform": CODE[p], "error": f"זרניו לא תזמן: {res.get('error') or d.get('message') or status}"})
            continue
        _, g = call("GET", f"/posts/{pid}")
        st = (g.get("post") or {}).get("status")
        out.append({"platform": CODE[p], "post_id": pid, "status": st, "account": acc[CODE[p]]["username"],
                    "at": f"{a.date} {a.time}", "zone": tz()})
    return {"results": out}


def save_key(k):
    os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
    fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(k + "\n")
    os.chmod(KEY_FILE, 0o600)


def setkey():
    """typing stays invisible from the first moment to the last, the check with Zernio included, so a paste never shows"""
    if not sys.stdin.isatty():
        raise Refusal("את המפתח מדביקים בחלון של הטרמינל, לא דרך Claude")
    fd = sys.stdin.fileno()
    before = termios.tcgetattr(fd)
    quiet = termios.tcgetattr(fd)
    quiet[3] &= ~termios.ECHO
    termios.tcsetattr(fd, termios.TCSANOW, quiet)
    try:
        _ask_key()
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, before)


def _ask_key():
    """ask for the key up to three times; a key Zernio refuses is never left behind, and an older key is put back"""
    try:
        old = open(KEY_FILE, encoding="utf-8").read().strip()
    except OSError:
        old = ""
    say = lambda t: print(t, file=sys.stderr)
    for _ in range(3):
        say("\nמדביקים את המפתח מזרניו ולוחצים Enter. לא רואים אותו כשמדביקים, וזה רגיל.")
        k = sys.stdin.readline().strip()
        if not k.startswith("sk_"):
            say("זה לא נראה כמו מפתח של זרניו, הוא צריך להתחיל ב-sk_. מנסים שוב.")
            continue
        save_key(k)
        try:
            acc = accounts()
        except BadKey as e:
            if old:
                save_key(old)
            else:
                os.remove(KEY_FILE)
            say(str(e))
            continue
        except Refusal as e:
            say("נשמר, אבל: " + str(e))
            return None
        say("נשמר. מחובר: " + (", ".join(acc) or "עוד לא מחובר אף חשבון"))
        return None
    raise Refusal("המפתח לא נשמר. כותבים ל-Claude שזה לא עבד")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setkey")
    sub.add_parser("accounts")
    s = sub.add_parser("schedule")
    s.add_argument("--platforms", required=True)
    s.add_argument("--date", required=True)
    s.add_argument("--time", required=True)
    s.add_argument("--caption-file")
    s.add_argument("--title", default="")
    s.add_argument("--dry", action="store_true")
    s.add_argument("files", nargs="+")
    for name in ("status", "cancel"):
        sub.add_parser(name).add_argument("post_id")
    m = sub.add_parser("move")
    m.add_argument("post_id")
    m.add_argument("--date", required=True)
    m.add_argument("--time", required=True)
    a = ap.parse_args()
    try:
        if a.cmd == "setkey":
            setkey()
            return
        elif a.cmd == "accounts":
            r = {"accounts": accounts(), "zone": tz()}
        elif a.cmd == "schedule":
            r = schedule(a)
        elif a.cmd == "status":
            _, g = call("GET", f"/posts/{a.post_id}")
            post = g.get("post") or {}
            pl = (post.get("platforms") or [{}])[0]
            r = {"status": post.get("status"), "url": pl.get("platformPostUrl") or "",
                 "error": pl.get("errorMessage") or "", "at_utc": post.get("scheduledFor") or ""}
        elif a.cmd == "cancel":
            call("DELETE", f"/posts/{a.post_id}")
            r = {"cancelled": a.post_id}
        else:
            a.date, a.time = when(a.date, a.time)
            call("PUT", f"/posts/{a.post_id}", {"scheduledFor": f"{a.date}T{a.time}:00", "timezone": tz()})
            _, g = call("GET", f"/posts/{a.post_id}")
            post = g.get("post") or {}
            if post.get("status") != "scheduled":
                raise Refusal(f"אחרי ההזזה זרניו מדווח שהפוסט במצב {post.get('status')}")
            r = {"moved": a.post_id, "at": f"{a.date} {a.time}", "zone": tz()}
    except Refusal as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        sys.exit(1)
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
