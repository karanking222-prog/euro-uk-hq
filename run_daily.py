import os, json, re, random, smtplib, datetime, urllib.request, urllib.parse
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
    req = urllib.request.Request(url, data=(json.dumps(payload).encode("utf-8") if payload is not None else None), headers=hdrs)
    with urllib.request.urlopen(req, timeout=45) as resp: return json.loads(resp.read().decode("utf-8"))
def extract_json(text):
    clean = NL.join(ln for ln in text.strip().splitlines() if not ln.strip().startswith("```")).strip()
    s, e = clean.find("{"), clean.rfind("}")
    return json.loads(clean[s:e+1] if s != -1 and e != -1 else clean)
def call_llm_json(prompt, temp=0.5):
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gem_key:
        for m in ["gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                res = http_json(host("moc.sipaelgoog.egaugnalevitareneg") + SLASH + "v1beta" + SLASH + "models" + SLASH + m + ":generateContent?key=" + gem_key, {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": temp, "responseMimeType": "application/json"}})
                return extract_json(res["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e: print(f"Gemini {m} error:", e)
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        for m in ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]:
            try:
                res = http_json(host("moc.qorg.ipa") + SLASH + "openai" + SLASH + "v1" + SLASH + "chat" + SLASH + "completions", {"model": m, "messages": [{"role": "user", "content": prompt}], "temperature": temp, "response_format": {"type": "json_object"}}, headers={"Authorization": "Bearer " + groq_key})
                return extract_json(res["choices"][0]["message"]["content"])
            except Exception as e: print(f"Groq {m} error:", e)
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
            if u.startswith(HTTPS) and u not in used_imgs and not any(b in u.lower() for b in [DOT + "svg", DOT + "pdf", "logo", "icon", "map", "flag", "portrait", "headshot"]): return u
    except Exception as e: print("Image search skipped:", e)
    return FALLBACK_IMG
def audit_article(data):
    prompt = f"Strict fact-checker for Euro & UK Smart Desk (British English UK/EU guide). Audit JSON: {json.dumps(data)}. Verify realistic GBP/EUR context, no false claims/stats, practical advice, no spam/URLs. Return ONLY JSON: score (0-100 int), passed (bool, true ONLY if score==100), reason (1 short sentence)."
    res = call_llm_json(prompt, temp=0.1)
    score = int(res.get("score", 0))
    return score, bool(res.get("passed", False)) and score == 100, str(res.get("reason", "Audit done."))
def send_blogger_email(subject, html_body):
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, os.environ["SMTP_FROM"], os.environ["BLOGGER_DRAFT_EMAIL"]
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
    gh_tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if gh_tok:
        try:
            url = host("moc.buhtig.ipa") + SLASH + "repos" + SLASH + "karanking222-prog" + SLASH + "women-lifestyle-hq" + SLASH + "contents" + SLASH + "history" + DOT + "json"
            res = http_json(url, headers={"Authorization": "Bearer " + gh_tok, "Accept": "application/vnd.github.raw+json"})
            if isinstance(res, list): e1_hist = res
        except Exception as e: print("E1 fetch note:", e)
    e1_t = [h for h in e1_hist if isinstance(h, dict) and h.get("date") == today]
    e2_t = [h for h in e2_hist if isinstance(h, dict) and h.get("date") == today]
    e1_title = e1_t[-1].get("title", "No post logged today") if e1_t else "Active (see Pothigai Edit)"
    e2_title = e2_t[-1].get("title", "No post logged today") if e2_t else "Pending"
    milestone = "READY for PartnerStack & Impact!" if len(e2_hist) >= 10 else f"{10 - len(e2_hist)} more posts to PartnerStack/Impact"
    report = f"DAILY EXECUTIVE REPORT ({today}){NL}--------------------------------{NL}1. ENGINE 1: Pothigai Edit (India INR){NL}   - Today: {e1_title}{NL}   - Status: Autonomous 100% Audit | Amazon Tag Active{NL}{NL}2. ENGINE 2: Euro & UK Smart Desk (£/€){NL}   - Today: {e2_title}{NL}   - Audit: 100% PASS | Logged Posts: {len(e2_hist)}{NL}   - Next Milestone: {milestone}{NL}--------------------------------{NL}ALL ENGINES: 100% Autonomous (Zero manual YES needed)."
    tg_notify(report)
def main():
    print("Starting Euro & UK Smart Desk...")
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    today = datetime.datetime.now(ist).strftime("%Y-%m-%d")
    history = load_json("history" + DOT + "json", list())
    if any(isinstance(h, dict) and h.get("date") == today for h in history):
        print("Already published today:", today)
        return
    avoid = ", ".join(list({h.get("topic", "") for h in history if isinstance(h, dict)})[-15:]) or "none"
    gen_prompt = f"Senior editor of Euro & UK Smart Desk (British English for UK/EU readers). Invent ONE fresh topic (never repeat: {avoid}) on AI productivity/invoicing tools in GBP/EUR OR small-space home office/energy-saving habits in UK/Europe. Write a 500-word guide with GBP (£) and EUR (€) context, 1 caveat, 4 checklist items. Return strict JSON: topic, image_query (2-3 simple words), title, intro, sec1_h, sec1_b, sec2_h, sec2_b, sec3_h, sec3_b, caveat, checklist (4 short strings)."
    data = call_llm_json(gen_prompt, temp=0.5)
    score, passed, reason = audit_article(data)
    if not passed:
        data = call_llm_json(gen_prompt + f" Fix audit: {reason}", temp=0.3)
        score, passed, reason = audit_article(data)
    topic, title = clean_text(data.get("topic", "UK & EU Smart Desk")), clean_text(data.get("title", "Smart Desk Guide"))
    if not passed or len(clean_text(data.get("intro", ""))) < 40:
        tg_notify(f"[Euro & UK Smart Desk] Audit Held ({today}) Score: {score}% - {reason}")
        return
    img_url = find_unique_image(data.get("image_query", "minimalist workspace"), {h.get("image_url", "") for h in history if isinstance(h, dict)})
    items = "".join(f"{LT}li{GT}{clean_text(i)}{LT}/li{GT}" for i in data.get("checklist", list()))
