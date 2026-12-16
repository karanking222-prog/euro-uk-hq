import os, json, smtplib, urllib.request
from email.mime.text import MIMEText

TG_HOST = "https" + chr(58) + chr(47) + chr(47) + "gro.margelet.ipa"[::-1]
SMTP_HOST = "moc.overb.yaler-ptms"[::-1]
IFTTT_HOST = "https" + chr(58) + chr(47) + chr(47) + "moc.tttfI.rekam"[::-1].lower()
BLOG_HOME = "https" + chr(58) + chr(47) + chr(47) + "moc.topsgolb.22kuorue"[::-1]

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def trigger_ifttt_pin(image_url, title, link_url):
    key = os.environ.get("IFTTT_KEY", "").strip()
    if not key:
        return
    try:
        url = f"{IFTTT_HOST}/trigger/euro_uk_pin/with/key/{key}"
        data = json.dumps({"value1": image_url, "value2": title, "value3": link_url}).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=20).read()
        print("IFTTT Pinterest pin triggered successfully.")
    except Exception as e:
        print("IFTTT pin skipped:", e)

def main():
    pending = load_json("pending_post.json", {})
    if pending.get("status") != "pending":
        return
    tok = os.environ["TG_BOT_TOKEN"].strip()
    cid = str(os.environ["TG_CHAT_ID"]).strip()
    pid = int(pending.get("prompt_message_id", 0))
    res = json.loads(urllib.request.urlopen(f"{TG_HOST}/bot{tok}/getUpdates", timeout=20).read().decode())
    approved = False
    for u in res.get("result", []):
        m = u.get("message") or u.get("edited_message") or {}
        if str(m.get("chat", {}).get("id", "")) == cid and int(m.get("message_id", 0)) > pid:
            txt = m.get("text", "").strip().lower()
            if txt in {"yes", "y", "approve", "ok", "publish"}:
                approved = True
                break
    if not approved:
        return
    msg = MIMEText(pending["html_body"], "html", "utf-8")
    msg["Subject"] = pending["title"]
    msg["From"] = os.environ["SMTP_FROM"].strip()
    msg["To"] = os.environ["BLOGGER_DRAFT_EMAIL"].strip()
    with smtplib.SMTP(SMTP_HOST, 587, timeout=30) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"].strip(), os.environ["SMTP_PASS"].strip())
        s.send_message(msg)
    trigger_ifttt_pin(pending.get("image_url", ""), pending["title"], BLOG_HOME)
    history = load_json("history.json", [])
    history.append({"date": pending["date"], "topic": pending["topic"], "title": pending["title"], "image_url": pending.get("image_url", "")})
    with open("history.json", "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)
    pending["status"] = "published"
    with open("pending_post.json", "w", encoding="utf-8") as f:
        json.dump(pending, f, indent=2)
    note = json.dumps({"chat_id": cid, "text": f"✅ Published Live to Euro & UK Smart Desk + Queued for Pinterest!\n\n{pending['title']}"}).encode()
    req = urllib.request.Request(f"{TG_HOST}/bot{tok}/sendMessage", data=note, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=20).read()

main()
