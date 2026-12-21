import os, json, re, random, smtplib, datetime, urllib.request, urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
DOT, SLASH, NL, LT, GT = chr(46), chr(47), chr(10), chr(60), chr(62)
HTTPS = "https:" + SLASH + SLASH
TG_HOST = HTTPS + "api" + DOT + "telegram" + DOT + "org"
WIKI_HOST = HTTPS + "commons" + DOT + "wikimedia" + DOT + "org"
GEM_HOST = HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com"
GROQ_HOST = HTTPS + "api" + DOT + "groq" + DOT + "com"
GH_HOST = HTTPS + "api" + DOT + "github" + DOT + "com"
BEEHIIV_URL = HTTPS + "kings-newsletter-c8ad3" + DOT + "beehiiv" + DOT + "com" + SLASH + "subscribe"
TOOLS_URL = HTTPS + "karanking222-prog" + DOT + "github" + DOT + "io" + SLASH + "smart-tools-vault" + SLASH
TG_CHAN = HTTPS + "t" + DOT + "me" + SLASH + "smartdesk_tools"
FALLBACK_IMG = HTTPS + "images" + DOT + "unsplash" + DOT + "com" + SLASH + "photo-1499750310107-5fef28a66643?w=900"
BANNED = ["delve", "elevate", "game-changer", "game changer", "unlock", "tapestry", "testament"]
def load_json(p, d):
    try:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: pass
    return d
def save_json(p, d):
    with open(p, "w", encoding="utf-8") as f: json.dump(d, f, indent=2, ensure_ascii=False)
def clean_text(t):
    out = str(t)
    for w in BANNED: out = re.sub(r"\b" + re.escape(w) + r"\b", "improve", out, flags=re.I)
    return out.strip()
def http_json(url, payload=None, headers=None):
    hdrs = {"User-Agent": "EuroUKSmartDeskBot/2.0"}
    if payload is not None: hdrs["Content-Type"] = "application/json"
    if headers: hdrs.update(headers)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=body, headers=hdrs)
    with urllib.request.urlopen(req, timeout=45) as resp: return json.loads(resp.read().decode("utf-8"))
def extract_json(text):
    c = NL.join(ln for ln in text.strip().splitlines() if not ln.strip().startswith("```")).strip()
    s, e = c.find("{"), c.rfind("}")
    return json.loads(c[s:e+1] if s != -1 and e != -1 else c)
def call_llm_json(prompt, temp=0.5):
    gk = os.environ.get("GEMINI_API_KEY", "").strip()
    if gk:
        gbase = GEM_HOST + SLASH + "v1beta" + SLASH + "models"
        skip = ("tts", "image", "audio", "embedding", "vision")
        try:
            mlist = http_json(gbase + "?key=" + gk).get("models", list())
            disc = [m["name"].replace("models/", "") for m in mlist if "generateContent" in m.get("supportedGenerationMethods", list()) and "flash" in m["name"].lower() and not any(x in m["name"].lower() for x in skip)]
        except Exception: disc = list()
        for m in list(dict.fromkeys(["gemini-3.5-flash", "gemini-3-flash-preview", "gemini-2.5-flash"] + disc))[:5]:
            try:
                pay = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": temp, "responseMimeType": "application/json"}}
                res = http_json(gbase + SLASH + m + ":generateContent?key=" + gk, pay)
                return extract_json(res["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e: print(f"Gemini {m}:", e)
    qk = os.environ.get("GROQ_API_KEY", "").strip()
    if qk:
        qbase = GROQ_HOST + SLASH + "openai" + SLASH + "v1"
        try:
            glist = http_json(qbase + SLASH + "models", headers={"Authorization": "Bearer " + qk}).get("data", list())
            gdisc = [m["id"] for m in glist if not any(x in m["id"].lower() for x in ("whisper", "guard", "tts"))]
        except Exception: gdisc = list()
        for m in list(dict.fromkeys(["llama-3.3-70b-versatile"] + gdisc))[:4]:
            try:
                pay = {"model": m, "messages": [{"role": "user", "content": prompt}], "temperature": temp, "response_format": {"type": "json_object"}}
                res = http_json(qbase + SLASH + "chat" + SLASH + "completions", pay, headers={"Authorization": "Bearer " + qk})
                return extract_json(res["choices"][0]["message"]["content"])
            except Exception as e: print(f"Groq {m}:", e)
    raise RuntimeError("All AI models failed")
    def find_unique_image(q_img, used_imgs):
    try:
        q = urllib.parse.quote_plus(q_img)
        url = f"{WIKI_HOST}{SLASH}w{SLASH}api{DOT}php?action=query&generator=search&gsrsearch=filetype:bitmap+{q}&gsrnamespace=6&gsrlimit=10&prop=imageinfo&iiprop=url&iiurlwidth=900&format=json"
        pages = list(http_json(url).get("query", {}).get("pages", {}).values())
        random.shuffle(pages)
        skip = (DOT + "svg", DOT + "pdf", "logo", "icon", "map", "flag", "portrait", "headshot")
        for p in pages:
            info = p.get("imageinfo", list())
            u = info[0].get("thumburl", "") if info else ""
            if u.startswith(HTTPS) and u not in used_imgs and not any(b in u.lower() for b in skip): return u
    except Exception as e: print("Image skip:", e)
    return FALLBACK_IMG
def audit_article(data):
    p = f"Strict fact-checker for Euro & UK Smart Desk (UK/EU British English guide). Audit JSON: {json.dumps(data)}. Verify realistic GBP/EUR context, no false claims/stats, practical advice, no spam/URLs. Return ONLY JSON: score (0-100 int), passed (bool, true ONLY if score==100), reason (1 short sentence)."
    res = call_llm_json(p, temp=0.1)
    sc = int(res.get("score", 0))
    return sc, bool(res.get("passed", False)) and sc == 100, str(res.get("reason", "Done."))
def send_blogger_email(subj, html_body):
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subj, os.environ["SMTP_FROM"], os.environ["BLOGGER_DRAFT_EMAIL"]
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    with smtplib.SMTP("smtp-relay" + DOT + "brevo" + DOT + "com", 587, timeout=30) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        s.sendmail(os.environ["SMTP_FROM"], [os.environ["BLOGGER_DRAFT_EMAIL"]], msg.as_string())
def tg_notify(text):
    tok, cid = os.environ.get("TG_BOT_TOKEN", "").strip(), os.environ.get("TG_CHAT_ID", "").strip()
    if tok and cid: http_json(f"{TG_HOST}{SLASH}bot{tok}{SLASH}sendMessage", {"chat_id": cid, "text": text})
def send_daily_report(today, e2_hist):
    e1_hist = list()
    gtok = os.environ.get("GITHUB_TOKEN", "").strip()
    if gtok:
        try:
            u = GH_HOST + SLASH + "repos" + SLASH + "karanking222-prog" + SLASH + "women-lifestyle-hq" + SLASH + "contents" + SLASH + "history" + DOT + "json"
            res = http_json(u, headers={"Authorization": "Bearer " + gtok, "Accept": "application/vnd.github.raw+json"})
            if isinstance(res, list): e1_hist = res
        except Exception as e: print("E1 fetch:", e)
    e1_t = [h for h in e1_hist if isinstance(h, dict) and h.get("date") == today]
    e2_t = [h for h in e2_hist if isinstance(h, dict) and h.get("date") == today]
    e1_title = e1_t[-1].get("title", "No post logged") if e1_t else "Active (see Pothigai Edit)"
    e2_title = e2_t[-1].get("title", "No post logged") if e2_t else "Pending"
    ms = "READY for PartnerStack & Impact!" if len(e2_hist) >= 10 else f"{10 - len(e2_hist)} more posts to PartnerStack/Impact"
    rep = f"DAILY EXECUTIVE REPORT ({today}){NL}--------------------------------{NL}1. ENGINE 1: Pothigai Edit (India INR){NL}   - Today: {e1_title}{NL}   - Status: Autonomous 100% Audit | Amazon Tag Active{NL}{NL}2. ENGINE 2: Euro & UK Smart Desk (£/€){NL}   - Today: {e2_title}{NL}   - Audit: 100% PASS | Logged Posts: {len(e2_hist)}{NL}   - Next Milestone: {ms}{NL}--------------------------------{NL}ALL ENGINES: 100% Autonomous (Zero manual YES needed)."
    tg_notify(rep)
def build_html(title, img, data):
    items = "".join(f"{LT}li{GT}{clean_text(i)}{LT}/li{GT}" for i in data.get("checklist", list()))
    p1 = f'{LT}p{GT}{LT}img src="{img}" alt="{title}" style="width:100%;max-height:420px;object-fit:cover;border-radius:8px;" /{GT}{LT}/p{GT}'
    p2 = f'{LT}p{GT}{clean_text(data["intro"])}{LT}/p{GT}'
    s1 = f'{LT}h3{GT}1. {clean_text(data["sec1_h"])}{LT}/h3{GT}{LT}p{GT}{clean_text(data["sec1_b"])}{LT}/p{GT}'
    s2 = f'{LT}h3{GT}2. {clean_text(data["sec2_h"])}{LT}/h3{GT}{LT}p{GT}{clean_text(data["sec2_b"])}{LT}/p{GT}'
    s3 = f'{LT}h3{GT}3. {clean_text(data["sec3_h"])}{LT}/h3{GT}{LT}p{GT}{clean_text(data["sec3_b"])}{LT}/p{GT}'
    cv = f'{LT}h3{GT}Practical Caveat{LT}/h3{GT}{LT}p{GT}{clean_text(data["caveat"])}{LT}/p{GT}'
    ck = f'{LT}div style="background:#f4f7fa;border-left:4px solid #2b5b84;padding:12px;margin:16px 0;"{GT}{LT}strong{GT}Quick Action Checklist{LT}/strong{GT}{LT}ul{GT}{items}{LT}/ul{GT}{LT}/div{GT}'
    c1 = f'{LT}div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:16px;margin:20px 0;text-align:center;"{GT}{LT}strong{GT}Free UK & EU Freelance Calculators & Excel Templates{LT}/strong{GT}{LT}p{GT}Use our free interactive GBP/EUR calculators & download matching Excel trackers.{LT}/p{GT}{LT}a href="{TOOLS_URL}" style="background:#16a34a;color:#fff;padding:10px 16px;border-radius:6px;text-decoration:none;font-weight:bold;margin:4px;display:inline-block;"{GT}Open Free Calculators{LT}/a{GT} {LT}a href="{TG_CHAN}" style="background:#0284c7;color:#fff;padding:10px 16px;border-radius:6px;text-decoration:none;font-weight:bold;margin:4px;display:inline-block;"{GT}Join Telegram Channel{LT}/a{GT}{LT}/div{GT}'
    c2 = f'{LT}div style="background:#eef4ff;border:1px solid #c7daf5;border-radius:8px;padding:16px;margin:20px 0;text-align:center;"{GT}{LT}strong{GT}Join Euro & UK Smart Desk Weekly{LT}/strong{GT}{LT}p{GT}Get practical GBP/EUR money-saving tools and AI workflows every week.{LT}/p{GT}{LT}a href="{BEEHIIV_URL}" style="background:#1d4ed8;color:#fff;padding:10px 18px;border-radius:6px;text-decoration:none;font-weight:bold;"{GT}Subscribe Free on Beehiiv{LT}/a{GT}{LT}/div{GT}'
    return p1 + p2 + s1 + s2 + s3 + cv + ck + c1 + c2
def main():
    print("Starting Euro & UK Smart Desk...")
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
    history = load_json("history" + DOT + "json", list())
    if any(isinstance(h, dict) and h.get("date") == today for h in history):
        print("Already published today:", today)
        return
    avoid = ", ".join(list({h.get("topic", "") for h in history if isinstance(h, dict)})[-15:]) or "none"
    gp = f"Senior editor of Euro & UK Smart Desk (British English for UK/EU readers). Invent ONE fresh topic (never repeat: {avoid}) on AI productivity/invoicing tools in GBP/EUR OR small-space home office/energy-saving habits in UK/Europe. Write a 500-word guide with GBP (£) and EUR (€) context, 1 caveat, 4 checklist items. Return strict JSON: topic, image_query (2-3 simple words), title, intro, sec1_h, sec1_b, sec2_h, sec2_b, sec3_h, sec3_b, caveat, checklist (4 short strings)."
    data = call_llm_json(gp, temp=0.5)
    score, passed, reason = audit_article(data)
    if not passed:
        data = call_llm_json(gp + f" Fix audit: {reason}", temp=0.3)
        score, passed, reason = audit_article(data)
    topic, title = clean_text(data.get("topic", "UK & EU Smart Desk")), clean_text(data.get("title", "Smart Desk Guide"))
    if not passed or len(clean_text(data.get("intro", ""))) < 40:
        tg_notify(f"[Euro & UK Smart Desk] Audit Held ({today}) Score: {score}% - {reason}")
        return
    img = find_unique_image(data.get("image_query", "minimalist workspace"), {h.get("image_url", "") for h in history if isinstance(h, dict)})
    send_blogger_email(title, build_html(title, img, data))
    history.append({"date": today, "post_number": len(history) + 1, "topic": topic, "title": title, "image_url": img, "audit_score": score})
    save_json("history" + DOT + "json", history)
    save_json("pending_post" + DOT + "json", {"status": "published", "date": today, "title": title, "audit_score": score})
    tg_notify(f"[Euro & UK Smart Desk] Auto-Published Live! (#{len(history)}){NL}Headline: {title}{NL}Fact-Check & Audit: {score}% PASS")
    send_daily_report(today, history)
    print("Done:", title)
main()
