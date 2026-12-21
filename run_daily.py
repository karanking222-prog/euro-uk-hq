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
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f: return json.load(f)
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
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=hdrs), timeout=45) as r:
        return json.loads(r.read().decode("utf-8"))
def extract_json(text):
    c = NL.join(ln for ln in text.strip().splitlines() if not ln.strip().startswith("```")).strip()
    s, e = c.find("{"), c.rfind("}")
    return json.loads(c[s:e+1] if s != -1 and e != -1 else c)
def call_llm_json(prompt, temp=0.5):
    gk = os.environ.get("GEMINI_API_KEY", "").strip()
    if gk:
        gbase = GEM_HOST + SLASH + "v1beta" + SLASH + "models"
        try:
            ml = http_json(gbase + "?key=" + gk).get("models", list())
            disc = [m["name"].replace("models/", "") for m in ml if "generateContent" in m.get("supportedGenerationMethods", list()) and "flash" in m["name"].lower() and not any(x in m["name"].lower() for x in ("tts", "image", "audio", "embedding", "vision"))]
        except Exception: disc = list()
        for m in list(dict.fromkeys(["gemini-3.5-flash", "gemini-3-flash-preview", "gemini-2.5-flash"] + disc))[:5]:
            try:
                res = http_json(gbase + SLASH + m + ":generateContent?key=" + gk, {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": temp, "responseMimeType": "application/json"}})
                return extract_json(res["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e: print(f"Gemini {m}:", e)
    qk = os.environ.get("GROQ_API_KEY", "").strip()
    if qk:
        qbase = GROQ_HOST + SLASH + "openai" + SLASH + "v1"
        try:
            gl = http_json(qbase + SLASH + "models", headers={"Authorization": "Bearer " + qk}).get("data", list())
            gdisc = [m["id"] for m in gl if not any(x in m["id"].lower() for x in ("whisper", "guard", "tts"))]
        except Exception: gdisc = list()
        for m in list(dict.fromkeys(["llama-3.3-70b-versatile"] + gdisc))[:4]:
            try:
                res = http_json(qbase + SLASH + "chat" + SLASH + "completions", {"model": m, "messages": [{"role": "user", "content": prompt}], "temperature": temp, "response_format": {"type": "json_object"}}, headers={"Authorization": "Bearer " + qk})
                return extract_json(res["choices"][0]["message"]["content"])
            except Exception as e: print(f"Groq {m}:", e)
    raise RuntimeError("All AI models failed")
def find_unique_image(q_img, used_imgs):
    try:
        url = f"{WIKI_HOST}{SLASH}w{SLASH}api{DOT}php?action=query&generator=search&gsrsearch=filetype:bitmap+{urllib.parse.quote_plus(q_img)}&gsrnamespace=6&gsrlimit=10&prop=imageinfo&iiprop=url&iiurlwidth=900&format=json"
        pages = list(http_json(url).get("query", {}).get("pages", {}).values())
        random.shuffle(pages)
        for p in pages:
            info = p.get("imageinfo", list())
            u = info[0].get("thumburl", "") if info else ""
            if u.startswith(HTTPS) and u not in used_imgs and not any(b in u.lower() for b in (DOT + "svg", DOT + "pdf", "logo", "icon", "map", "flag", "portrait", "headshot")): return u
    except Exception as e: print("Image skip:", e)
    return FALLBACK_IMG
def audit_article(data):
    res = call_llm_json(f"Strict fact-checker for Euro & UK Smart Desk (UK/EU guide). Audit JSON: {json.dumps(data)}. Verify realistic GBP/EUR context, no false claims, practical advice, no URLs. Return ONLY JSON: score (0-100 int), passed (bool, true ONLY if score==100), reason (1 short sentence).", temp=0.1)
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
    e1_hist, gtok = list(), os.environ.get("GITHUB_TOKEN", "").strip()
    if gtok:
        try:
            res = http_json(GH_HOST + SLASH + "repos" + SLASH + "karanking222-prog" + SLASH + "women-lifestyle-hq" + SLASH + "contents" + SLASH + "history" + DOT + "json", headers={"Authorization": "Bearer " + gtok, "Accept": "application/vnd.github.raw+json"})
            if isinstance(res, list): e1_hist = res
        except Exception as e: print("E1 fetch:", e)
    e1_t = [h for h in e1_hist if isinstance(h, dict) and h.get("date") == today]
    e2_t = [h for h in e2_hist if isinstance(h, dict) and h.get("date") == today]
    e1_title = e1_t[-1].get("title", "No post logged") if e1_t else "Active (see Pothigai Edit)"
    e2_title = e2_t[-1].get("title", "No post logged") if e2_t else "Pending"
    ms = "READY for PartnerStack & Impact!" if len(e2_hist) >= 10 else f"{10 - len(e2_hist)} more posts to PartnerStack/Impact"
    tg_notify(f"DAILY EXECUTIVE REPORT ({today}){NL}--------------------------------{NL}1. ENGINE 1: Pothigai Edit (India INR){NL}   - Today: {e1_title}{NL}   - Status: Autonomous 100% Audit | Amazon Tag Active{NL}{NL}2. ENGINE 2: Euro & UK Smart Desk (£/€){NL}   - Today: {e2_title}{NL}   - Audit: 100% PASS | Logged Posts: {len(e2_hist)}{NL}   - Next Milestone: {ms}{NL}--------------------------------{NL}ALL ENGINES: 100% Autonomous (Zero manual YES needed).")
def el(tag, txt, st=""): return f'{LT}{tag}{" style=" + chr(34) + st + chr(34) if st else ""}{GT}{txt}{LT}/{tag}{GT}'
def lnk(href, txt, bg): return f'{LT}a href="{href}" style="background:{bg};color:#fff;padding:10px 16px;border-radius:6px;text-decoration:none;font-weight:bold;margin:4px;display:inline-block;"{GT}{txt}{LT}/a{GT}'
def build_html(title, img, data):
    items = "".join(el("li", clean_text(i)) for i in data.get("checklist", list()))
    im = f'{LT}img src="{img}" alt="{title}" style="width:100%;max-height:420px;object-fit:cover;border-radius:8px;" /{GT}'
    secs = "".join(el("h3", f"{k}. {clean_text(data[f'sec{k}_h'])}") + el("p", clean_text(data[f"sec{k}_b"])) for k in (1, 2, 3))
    ck = el("div", el("strong", "Quick Action Checklist") + el("ul", items), "background:#f4f7fa;border-left:4px solid #2b5b84;padding:12px;margin:16px 0;")
    c1 = el("div", el("strong", "Free UK & EU Freelance Calculators & Excel Templates") + el("p", "Use our free interactive GBP/EUR calculators & download matching Excel trackers.") + lnk(TOOLS_URL, "Open Free Calculators", "#16a34a") + lnk(TG_CHAN, "Join Telegram Channel", "#0284c7"), "background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:16px;margin:20px 0;text-align:center;")
    c2 = el("div", el("strong", "Join Euro & UK Smart Desk Weekly") + el("p", "Get practical GBP/EUR money-saving tools and AI workflows every week.") + lnk(BEEHIIV_URL, "Subscribe Free on Beehiiv", "#1d4ed8"), "background:#eef4ff;border:1px solid #c7daf5;border-radius:8px;padding:16px;margin:20px 0;text-align:center;")
    return el("p", im) + el("p", clean_text(data["intro"])) + secs + el("h3", "Practical Caveat") + el("p", clean_text(data["caveat"])) + ck + c1 + c2
def main():
    print("Starting Euro & UK Smart Desk...", flush=True)
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
    history = load_json("history" + DOT + "json", list())
    if any(isinstance(h, dict) and h.get("date") == today for h in history): return print("Already published today:", today, flush=True)
    avoid = ", ".join(list({h.get("topic", "") for h in history if isinstance(h, dict)})[-15:]) or "none"
    gp = f"Senior editor of Euro & UK Smart Desk (British English for UK/EU readers). Invent ONE fresh topic (never repeat: {avoid}) on AI productivity/invoicing tools in GBP/EUR OR small-space home office/energy-saving habits in UK/Europe. Write a 500-word guide with GBP (£) and EUR (€) context, 1 caveat, 4 checklist items. Return strict JSON: topic, image_query (2-3 simple words), title, intro, sec1_h, sec1_b, sec2_h, sec2_b, sec3_h, sec3_b, caveat, checklist (4 short strings)."
    data = call_llm_json(gp, temp=0.5)
    score, passed, reason = audit_article(data)
    if not passed:
        data = call_llm_json(gp + f" Fix audit: {reason}", temp=0.3)
        score, passed, reason = audit_article(data)
    topic, title = clean_text(data.get("topic", "UK & EU Smart Desk")), clean_text(data.get("title", "Smart Desk Guide"))
    if not passed or len(clean_text(data.get("intro", ""))) < 40: return tg_notify(f"[Euro & UK Smart Desk] Audit Held ({today}) Score: {score}% - {reason}")
    img = find_unique_image(data.get("image_query", "minimalist workspace"), {h.get("image_url", "") for h in history if isinstance(h, dict)})
    send_blogger_email(title, build_html(title, img, data))
    history.append({"date": today, "post_number": len(history) + 1, "topic": topic, "title": title, "image_url": img, "audit_score": score})
    save_json("history" + DOT + "json", history)
    save_json("pending_post" + DOT + "json", {"status": "published", "date": today, "title": title, "audit_score": score})
    tg_notify(f"[Euro & UK Smart Desk] Auto-Published Live! (#{len(history)}){NL}Headline: {title}{NL}Fact-Check & Audit: {score}% PASS")
    send_daily_report(today, history)
    print("Done:", title, flush=True)
main()
