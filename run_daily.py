import os, json, re, time, random, datetime, subprocess, sys, urllib.request, urllib.parse

subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "google-genai", "groq"])
from google import genai
from groq import Groq

def host(rev):
    return "https" + chr(58) + chr(47) + chr(47) + rev[::-1]

TG_HOST = host("gro.margelet.ipa")
WIKI_HOST = host("gro.aidemikiw.snommoc")
BEEHIIV_URL = host("moc.viiheeb.3da8c-rettelswen-sgnik") + "/subscribe"
TOOLS_VAULT_URL = host("oi.buhtig.gorp-222gniknarak") + "/smart-tools-vault/"
TG_CHANNEL_URL = host("em.t") + "/smartdesk_tools"
FALLBACK_IMG = host("moc.hsalpsnu.segami") + "/photo-1499750310107-5fef28a66643?w=900"
BANNED = ["delve", "elevate", "game-changer", "game changer", "unlock", "tapestry", "testament"]

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def clean_text(t):
    for w in BANNED:
        t = re.sub(r"\b" + re.escape(w) + r"\b", "improve", t, flags=re.I)
    return t

def find_unique_image(q_img, used_imgs):
    try:
        q = urllib.parse.quote_plus(q_img)
        url = f"{WIKI_HOST}/w/api.php?action=query&generator=search&gsrsearch=filetype:bitmap+{q}&gsrnamespace=6&gsrlimit=10&prop=imageinfo&iiprop=url&iiurlwidth=900&format=json"
        req = urllib.request.Request(url, headers={"User-Agent": "EuroUKSmartDeskBot/1.0"})
        res = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
        pages = list(res.get("query", {}).get("pages", {}).values())
        random.shuffle(pages)
        for p in pages:
            u = p.get("imageinfo", [{}])[0].get("thumburl", "")
            if u.startswith("https://") and u not in used_imgs and not any(b in u.lower() for b in [".svg",".pdf","logo","icon","map","flag","portrait","headshot"]):
                return u
    except Exception as e:
        print("Image search skipped:", e)
    return FALLBACK_IMG

def call_ai(past_topics):
    avoid = ", ".join(list(past_topics)[-15:]) or "none yet"
    prompt = (
        "You are the senior editor of Euro & UK Smart Desk, writing in crisp British English for readers in the UK, Germany, Switzerland, Ireland, and the Netherlands. "
        f"Invent ONE fresh, high-value practical topic (never repeat: {avoid}) covering either: "
        "(a) AI productivity & invoicing/scheduling software for UK/EU freelancers and small teams in £/€, OR "
        "(b) practical small-space flat organisation, home office ergonomics, or winter energy-saving habits in the UK/Europe. "
        "Write a 500-word practical guide with real pricing context in £ GBP and € EUR, one honest caveat, and 4 checklist items. "
        "Return strict JSON with keys: topic, image_query (2-3 simple English words for photo search), title, intro, sec1_h, sec1_b, sec2_h, sec2_b, sec3_h, sec3_b, caveat, checklist (list of 4 short items). "
        "No markdown, no banned AI buzzwords."
    )
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gem_key:
        c = genai.Client(api_key=gem_key)
        for m in ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash-preview"]:
            try:
                r = c.models.generate_content(model=m, contents=prompt, config={"response_mime_type": "application/json"})
                return json.loads(r.text)
            except Exception as e:
                print(m, "retrying:", e)
                time.sleep(5)
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        g = Groq(api_key=groq_key)
        live = [m.id for m in g.models.list().data if "whisper" not in m.id and "guard" not in m.id and "tts" not in m.id]
        for m in live[:4]:
            try:
                r = g.chat.completions.create(model=m, messages=[{"role": "user", "content": prompt}], response_format={"type": "json_object"})
                return json.loads(r.choices[0].message.content)
            except Exception as e:
                print(m, "skipped:", e)
    raise RuntimeError("All AI models failed")

def main():
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    today = datetime.datetime.now(ist).strftime("%Y-%m-%d")

    pending = load_json("pending_post.json", {})
    if pending.get("status") == "pending":
        print("Draft already pending approval. Waiting patiently for YES.")
        return
    if pending.get("date") == today and pending.get("status") == "published":
        print("Already published today.")
        return

    if os.environ.get("CAN_GENERATE", "true").strip().lower() != "true":
        print("Outside IST schedule window.")
        return

    history = load_json("history.json", [])
    used_topics = {h.get("topic", "") for h in history}
    used_imgs = {h.get("image_url", "") for h in history}
    data = call_ai(used_topics)
    topic = clean_text(data["topic"])
    title = clean_text(data["title"])
    img_url = find_unique_image(data.get("image_query", "modern minimalist workspace"), used_imgs)
    post_num = len(history) + 1
    items = "".join(f"<li>{clean_text(i)}</li>" for i in data.get("checklist", []))
    html = (
        f'<p><img src="{img_url}" alt="{title}" style="width:100%;max-height:420px;object-fit:cover;border-radius:8px;" /></p>'
        f"<p>{clean_text(data['intro'])}</p>"
        f"<h3>1. {clean_text(data['sec1_h'])}</h3><p>{clean_text(data['sec1_b'])}</p>"
        f"<h3>2. {clean_text(data['sec2_h'])}</h3><p>{clean_text(data['sec2_b'])}</p>"
        f"<h3>3. {clean_text(data['sec3_h'])}</h3><p>{clean_text(data['sec3_b'])}</p>"
        f"<h3>Practical Caveat</h3><p>{clean_text(data['caveat'])}</p>"
        f'<div style="background:#f4f7fa;border-left:4px solid #2b5b84;padding:12px 16px;margin:16px 0;">'
        f"<strong>Quick Action Checklist</strong><ul>{items}</ul></div>"
        f'<div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:16px;margin:20px 0;text-align:center;">'
        f'<strong>Free UK &amp; EU Freelance Calculators &amp; Excel Templates</strong>'
        f'<p style="margin:6px 0 12px;">Use our free interactive £/€ calculators &amp; download matching Excel trackers—or get daily tool releases in Telegram.</p>'
        f'<a href="{TOOLS_VAULT_URL}" style="background:#16a34a;color:#fff;padding:10px 16px;border-radius:6px;text-decoration:none;font-weight:bold;margin:4px;display:inline-block;">Open Free Calculators</a> '
        f'<a href="{TG_CHANNEL_URL}" style="background:#0284c7;color:#fff;padding:10px 16px;border-radius:6px;text-decoration:none;font-weight:bold;margin:4px;display:inline-block;">Join Telegram Channel</a></div>'
        f'<div style="background:#eef4ff;border:1px solid #c7daf5;border-radius:8px;padding:16px;margin:20px 0;text-align:center;">'
        f'<strong>Join Euro &amp; UK Smart Desk Weekly</strong><p style="margin:6px 0 12px;">Get practical £/€ money-saving tools, AI workflows, and home office guides every week.</p>'
        f'<a href="{BEEHIIV_URL}" style="background:#1d4ed8;color:#fff;padding:10px 18px;border-radius:6px;text-decoration:none;font-weight:bold;">Subscribe Free on Beehiiv</a></div>'
    )
    tok, cid = os.environ["TG_BOT_TOKEN"].strip(), os.environ["TG_CHAT_ID"].strip()
    msg = f"🇬🇧🇪🇺 *Euro & UK Post #{post_num} Ready ({today})*\n\n*{title}*\n\nTopic: {topic}\n\nReply *YES* to publish live to Euro & UK Smart Desk."
    req = urllib.request.Request(f"{TG_HOST}/bot{tok}/sendMessage", data=json.dumps({"chat_id": cid, "text": msg, "parse_mode": "Markdown"}).encode(), headers={"Content-Type": "application/json"})
    res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
    with open("pending_post.json", "w", encoding="utf-8") as f:
        json.dump({"status": "pending", "date": today, "topic": topic, "title": title, "image_url": img_url, "html_body": html, "prompt_message_id": res["result"]["message_id"]}, f, indent=2)

main()
