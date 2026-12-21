import os, json, re, time, random, smtplib, datetime, urllib.request, urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
DOT, SLASH, NL, LT, GT = chr(46), chr(47), chr(10), chr(60), chr(62)
HTTPS = "https:" + SLASH + SLASH
def host(rev):
    return HTTPS + rev[::-1]
TG_HOST = host("gro.margelet.ipa")
WIKI_HOST = host("gro.aidemikiw.snommoc")
BEEHIIV_URL = host("moc.viiheeb.3da8c-rettelswen-sgnik") + SLASH + "subscribe"
TOOLS_VAULT_URL = host("oi.buhtig.gorp-222gniknarak") + SLASH + "smart-tools-vault" + SLASH
TG_CHANNEL_URL = host("em.t") + SLASH + "smartdesk_tools"
FALLBACK_IMG = host("moc.hsalpsnu.segami") + SLASH + "photo-1499750310107-5fef28a66643?w=900"
BANNED = ["delve", "elevate", "game-changer", "game changer", "unlock", "tapestry", "testament"]
def load_json(path, default):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: pass
    return default
def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f: json.dump(data, f, indent=2, ensure_ascii=False)
def clean_text(t):
    out = str(t)
    for w in BANNED: out = re.sub(r"\b" + re.escape(w) + r"\b", "improve", out, flags=re.I)
    return out.strip()
def http_json(url, payload=None, headers=None):
    hdrs = {"User-Agent": "EuroUKSmartDeskBot/2.0"}
    if payload is not None: hdrs["Content-Type"] = "application/json"
    if headers: hdrs.update(headers)
    req = urllib.request.Request(url, data=(json.dumps(payload).encode("utf-8") if payload is not None else None), headers=hdrs)
    with urllib.request.urlopen(req, timeout=45) as resp: return json.loads(resp.read().decode("utf-8"))
def extract_json(text):
    clean = NL.join(ln for ln in text.strip().splitlines() if not ln.strip().startswith("```")).strip()
    s, e = clean.find("{"), clean.rfind("}")
    return json.loads(clean[s:e+1] if s != -1 and e != -1 else clean)
def call_llm_json(prompt, temp=0.5):
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gem_key:
        try:
            mdata = http_json(host("moc.sipaelgoog.egaugnalevitareneg") + SLASH + "v1beta" + SLASH + "models?key=" + gem_key)
            skip = ("tts", "image", "audio", "embedding", "vision", "lite")
            models = [m["name"].replace("models/", "") for m in mdata.get("models", list()) if "generateContent" in m.get("supportedGenerationMethods", list()) and "flash" in m["name"].lower() and not any(x in m["name"].lower() for x in skip)]
            models = list(dict.fromkeys(["gemini-2.5-flash", "gemini-2.0-flash"] + models))
            for m in models[:4]:
                try:
                    res = http_json(host("moc.sipaelgoog.egaugnalevitareneg") + SLASH + "v1beta" + SLASH + "models" + SLASH + m + ":generateContent?key=" + gem_key, {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": temp, "responseMimeType": "application/json"}})
                    return extract_json(res["candidates"][0]["content"]["parts"][0]["text"])
                except Exception as e: print(f"Gemini {m} error:", e)
        except Exception as e: print("Gemini list error:", e)
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        try:
            mres = http_json(host("moc.qorg.ipa") + SLASH + "openai" + SLASH + "v1" + SLASH + "models", headers={"Authorization": "Bearer " + groq_key})
            discovered = [m["id"] for m in mres.get("data", list()) if "llama" in m["id"].lower() and "guard" not in m["id"].lower() and "whisper" not in m["id"].lower()]
            models = list(dict.fromkeys(["llama-3.3-70b-versatile", "llama-3.1-8b-instant"] + discovered))
            for m in models[:4]:
                try:
                    res = http_json(host("moc.qorg.ipa") + SLASH + "openai" + SLASH + "v1" + SLASH + "chat" + SLASH + "completions", {"model": m, "messages": [{"role": "user", "content": prompt}], "temperature": temp, "response_format": {"type": "json_object"}}, headers={"Authorization": "Bearer " + groq_key})
                    return extract_json(res["choices"][0]["message"]["content"])
                except Exception as e: print(f"Groq {m} error:", e)
        except Exception as e: print("Groq list error:", e)
    raise RuntimeError("All AI models failed")
def find_unique_image(q_img, used_imgs):
    try:
        q = urllib.parse.quote_plus(q_img)
        url = f"{WIKI_HOST}{SLASH}w{SLASH}api{DOT}php?action=query&generator=search&gsrsearch=filetype:bitmap+{q}&gsrnamespace=6&gsrlimit=10&prop=imageinfo&iiprop=url&iiurlwidth=900&format=json"
        res = http_json(url)
        pages = list(res.get("query", {}).get("pages", {}).values())
        random.shuffle(pages)
        for p in pages:
            info = p.get("imageinfo", list())
            u = info[0].get("thumburl", "") if info else ""
            if u.startswith(HTTPS) and u not in used_imgs and not any(b in u.lower() for b in [DOT + "svg", DOT + "pdf", "logo", "icon", "map", "flag", "portrait", "headshot"]):
                return u
    except Exception as e: print("Image search skipped:", e)
    return FALLBACK_IMG
def audit_article(data):
    prompt = f"You are a strict fact-checker and editorial auditor for Euro & UK Smart Desk (British English practical guide for UK & EU readers). Audit this JSON article: {json.dumps(data)}. Verify: 1) Realistic GBP and EUR pricing context with no fabricated statistics or false claims, 2) Clear practical advice and honest caveat, 3) No raw URLs or spam. Return ONLY JSON with keys: score (integer 0 to 100), passed (boolean, true ONLY if score == 100), reason (one short sentence)."
    res = call_llm_json(prompt, temp=0.1)
    score = int(res.get("score", 0))
    passed = bool(res.get("passed", False)) and score == 100
    return score, passed, str(res.get("reason", "Audit completed."))
def send_blogger_email(subject, html_body):
    host_smtp = "smtp-relay" + DOT + "brevo" + DOT + "com"
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = os.environ["SMTP_FROM"]
    msg["To"] = os.environ["BLOGGER_DRAFT_EMAIL"]
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    with smtplib.SMTP(host_smtp, 587, timeout=30) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        s.sendmail(os.environ["SMTP_FROM"], [os.environ["BLOGGER_DRAFT_EMAIL"]], msg.as_string())
def tg_notify(text):
    tok, cid = os.environ.get("TG_BOT_TOKEN", "").strip(), os.environ.get("TG_CHAT_ID", "").strip()
    if tok and cid:
        http_json(f"{TG_HOST}{SLASH}bot{tok}{SLASH}sendMessage", {"chat_id": cid, "text": text})
def fetch_engine1_history():
    gh_tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if not gh_tok: return list()
    try:
        url = host("moc.buhtig.ipa") + SLASH + "repos" + SLASH + "karanking222-prog" + SLASH + "women-lifestyle-hq" + SLASH + "contents" + SLASH + "history" + DOT + "json"
        res = http_json(url, headers={"Authorization": "Bearer " + gh_tok, "Accept": "application/vnd.github.raw+json"})
        return res if isinstance(res, list) else list()
    except Exception as e:
        print("Engine 1 fetch note:", e)
        return list()
def send_daily_executive_report(today, e2_history):
    e1_history = fetch_engine1_history()
    e1_today = [h for h in e1_history if isinstance(h, dict) and h.get("date") == today]
    e2_today = [h for h in e2_history if isinstance(h, dict) and h.get("date") == today]
    e1_title = e1_today[-1].get("title", "No post logged today") if e1_today else "Pending / Not run today"
    e2_title = e2_today[-1].get("title", "No post logged today") if e2_today else "Pending / Not run today"
    e1_total = len(e1_history)
    e2_total = len(e2_history)
    e2_milestone = "READY for PartnerStack & Impact!" if e2_total >= 10 else f"{10 - e2_total} more posts to PartnerStack/Impact threshold"
    report = f"DAILY EXECUTIVE REPORT ({today}){NL}--------------------------------{NL}1. ENGINE 1: Pothigai Edit (India INR){NL}   - Today: {e1_title}{NL}   - Audit: {'100% PASS' if e1_today else 'N/A'} | Logged Posts: {e1_total}{NL}   - Monetization: Amazon India Tag Active | Cuelinks Pending{NL}{NL}2. ENGINE 2: Euro & UK Smart Desk (£/€){NL}   - Today: {e2_title}{NL}   - Audit: {'100% PASS' if e2_today else 'N/A'} | Logged Posts: {e2_total}{NL}   - Monetization: Beehiiv Live | {e2_milestone}{NL}--------------------------------{NL}STATUS: Both engines running 100% autonomous (Zero manual approval)."
    tg_notify(report)
def main():
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    today = datetime.datetime.now(ist).strftime("%Y-%m-%d")
    history = load_json("history" + DOT + "json", list())
    if any(isinstance(h, dict) and h.get("date") == today for h in history):
        print("Already published today:", today)
        return
    used_topics = {h.get("topic", "") for h in history if isinstance(h, dict)}
    used_imgs = {h.get("image_url", "") for h in history if isinstance(h, dict)}
    avoid = ", ".join(list(used_topics)[-15:]) or "none yet"
    gen_prompt = f"You are the senior editor of Euro & UK Smart Desk, writing in crisp British English for readers in the UK, Germany, Switzerland, Ireland, and the Netherlands. Invent ONE fresh, high-value practical topic (never repeat: {avoid}) covering either: (a) AI productivity and invoicing/scheduling software for UK/EU freelancers and small teams in GBP/EUR, OR (b) practical small-space flat organisation, home office ergonomics, or winter energy-saving habits in the UK/Europe. Write a 500-word practical guide with real pricing context in GBP (£) and EUR (€), one honest caveat, and 4 checklist items. Return strict JSON with keys: topic, image_query (2-3 simple English words for photo search), title, intro, sec1_h, sec1_b, sec2_h, sec2_b, sec3_h, sec3_b, caveat, checklist (list of 4 short items). No markdown, no banned AI buzzwords."
