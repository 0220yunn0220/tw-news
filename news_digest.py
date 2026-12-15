# -*- coding: utf-8 -*-
"""
台灣金融經濟新聞每日摘要
抓取工商時報、經濟日報、中央社的 RSS，依關鍵字分類篩選後寄 Email。

用法：
  python news_digest.py            # 抓新聞並寄信
  python news_digest.py --dry-run  # 只產生 HTML 預覽檔，不寄信
"""
import argparse
import datetime as dt
import difflib
import html
import os
import re
import smtplib
import ssl
import sys
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, parsedate_to_datetime
from urllib.parse import parse_qs, quote, urlparse
from zoneinfo import ZoneInfo

import feedparser

import config

TZ = ZoneInfo("Asia/Taipei")
UA = "Mozilla/5.0 (compatible; TWFinanceNewsDigest/1.0)"
feedparser.USER_AGENT = UA


# ── 抓取 ───────────────────────────────────────────────
def parse_time(entry):
    """解析發布時間；沒有時區的視為台北時間（工商時報 RSS 不帶時區）。"""
    raw = entry.get("published") or entry.get("updated") or ""
    if raw:
        try:
            t = parsedate_to_datetime(raw)  # RFC 822
        except (TypeError, ValueError):
            try:
                t = dt.datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
            except ValueError:
                t = None
        if t is not None:
            if t.tzinfo is None:
                t = t.replace(tzinfo=TZ)
            return t.astimezone(TZ)
    st = entry.get("published_parsed") or entry.get("updated_parsed")
    if st:
        return dt.datetime(*st[:6], tzinfo=dt.timezone.utc).astimezone(TZ)
    return None


def clean_text(s, limit=None):
    s = re.sub(r"<[^>]+>", "", s or "")
    s = html.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    if limit and len(s) > limit:
        s = s[:limit].rstrip() + "…"
    return s


def clean_title(t):
    """去掉 Google 新聞標題尾巴的媒體名與版面名，
    例如「…- 金融 - 工商時報」「…| 產業熱點 | 產業」「… - 财经 - 即时财经 - Sin Chew Daily」。"""
    t = re.sub(r"\s+-\s+[^-]+$", "", t)                 # 「 - 工商時報」
    t = re.sub(r"(\s*\|\s*[^|]{1,8})+$", "", t)          # 「 | 產業熱點 | 產業」
    while True:                                         # 「- 金融」「 - 即时财经」可能有好幾段
        new = re.sub(r"\s*-\s*[^-\s]{1,6}$", "", t)
        if new == t or len(new) < 8:
            break
        t = new
    return t.strip()


try:
    from opencc import OpenCC
    _s2tw = OpenCC("s2twp")
except ImportError:  # 沒裝 opencc 就不轉換
    _s2tw = None


def to_traditional(t):
    return _s2tw.convert(t) if _s2tw else t


def fetch_feed(url, retries=1):
    for attempt in range(retries + 1):
        f = feedparser.parse(url, agent=UA)
        if f.entries or not f.get("bozo"):
            return f.entries
        if attempt < retries:
            time.sleep(2)
    raise RuntimeError(f.get("bozo_exception"))


def source_filter(title, summary, opts):
    """依來源選項（require / require_place / exclude）篩選，回傳 None = 不收，否則回傳命中數。"""
    text = (title if opts.get("title_only") else title + " " + summary).lower()
    require = [w.lower() for w in opts.get("require", [])]
    place = [w.lower() for w in opts.get("require_place", [])]
    if require and not any(w in text for w in require):
        return None
    if place and not any(w in text for w in place):
        return None
    if any(w.lower() in title.lower() for w in opts.get("exclude", [])):
        return None
    return sum(1 for w in require if w in title.lower())


def collect(since):
    """回傳 (新聞清單, 錯誤訊息, 摘要補充池)。摘要補充池＝Bing 結果，不限時間，只拿來補摘要。"""
    items, errors, donors = [], [], []

    for source, section, url, *rest in config.FEEDS:
        opts = rest[0] if rest else {}
        try:
            for e in fetch_feed(url):
                t = parse_time(e)
                if t is None or t < since:
                    continue
                title = clean_text(e.get("title"))
                summary = clean_text(e.get("summary"), 160)
                score = source_filter(title, summary, opts) if opts else 0
                if score is None:
                    continue
                items.append({
                    "source": source, "section": section, "time": t,
                    "title": title, "link": e.get("link", ""),
                    "summary": summary if opts else clean_text(e.get("summary"), 120),
                    "force_category": opts.get("category"), "score": score,
                })
        except Exception as ex:  # 單一來源失敗不影響其他來源
            errors.append(f"{source}/{section}: {ex}")

    # Google 新聞補抓（只收指定網站）
    for srch in config.GOOGLE_NEWS_SEARCHES:
        sites = srch["sites"]
        site_q = " OR ".join(f"site:{s}" for s in sites)
        url = ("https://news.google.com/rss/search?q="
               + quote(f"({srch['query']}) ({site_q}) when:1d")
               + "&" + srch.get("edition", config.ZH_TW))
        try:
            for e in fetch_feed(url):
                t = parse_time(e)
                if t is None or t < since:
                    continue
                src_url = (e.get("source") or {}).get("href", "")
                source = next((name for dom, name in sites.items() if dom in src_url), None)
                if not source:
                    continue
                title = clean_title(clean_text(e.get("title")))
                score = source_filter(title, "", srch)
                if score is None:
                    continue
                items.append({
                    "source": source, "section": "Google新聞", "time": t,
                    "title": to_traditional(title) if srch.get("simplified") else title, "link": e.get("link", ""), "summary": "",
                    "force_category": srch.get("category"),
                    "score": score,
                })
        except Exception as ex:
            errors.append(f"Google新聞（{'、'.join(sites.values())}）: {ex}")

    # Bing 新聞補抓（Google 新聞沒有摘要，Bing 有）
    for srch in config.BING_NEWS_SEARCHES:
        for kw in srch["keywords"]:
            for dom, source in srch["sites"].items():
                url = ("https://www.bing.com/news/search?q=" + quote(f"{kw} site:{dom}")
                       + "&format=rss&setlang=zh-TW&cc=TW")
                try:
                    for e in fetch_feed(url):
                        t = parse_time(e)
                        link = e.get("link", "")
                        real = parse_qs(urlparse(link).query).get("url")
                        link = real[0] if real else link
                        if dom not in link or t is None:
                            continue
                        title = clean_text(e.get("title"))
                        summary = clean_text(e.get("summary"), 120)
                        score = source_filter(title, summary, srch)
                        if score is None:
                            continue
                        if srch.get("simplified"):
                            title, summary = to_traditional(title), to_traditional(summary)
                        it = {
                            "source": source, "section": "Bing新聞", "time": t,
                            "title": title, "link": link, "summary": summary,
                            "force_category": srch.get("category"), "score": score,
                            "simplified": bool(srch.get("simplified")),
                        }
                        donors.append(it)
                        if t >= since:
                            items.append(it)
                except Exception as ex:  # Bing 偶爾回傳錯誤，只記在執行紀錄，不放進信裡
                    print(f"Bing新聞（{kw} {source}）抓取失敗: {ex}", file=sys.stderr)

    return items, errors, donors


def fill_summaries(items, donors):
    """沒有摘要的新聞（多半來自 Google 新聞），用標題相同的 Bing 結果補上摘要與原文連結。"""
    pool = {norm_title(d["title"]): d for d in donors if d["summary"]}
    for it in items:
        if it["summary"]:
            continue
        n = norm_title(it["title"])
        d = pool.get(n) or next((v for k, v in pool.items()
                                 if difflib.SequenceMatcher(None, n, k).ratio() > 0.85), None)
        if d:
            it["summary"], it["link"] = d["summary"], d["link"]


# ── 去重 ───────────────────────────────────────────────
def norm_title(t):
    return re.sub(r"[\s\W_]+", "", t)


def dedupe(items):
    """同連結或標題高度相似視為同一則；優先保留有摘要、非 Google 新聞、較新的那則。"""
    items = sorted(items, key=lambda x: (not x["summary"], x["section"] == "Google新聞",
                                         -x["time"].timestamp()))
    kept, seen_links = [], set()
    for it in items:
        if it["link"] in seen_links:
            continue
        n = norm_title(it["title"])
        dup = next((k for k in kept
                    if difflib.SequenceMatcher(None, n, k["_n"]).ratio() > 0.8), None)
        if dup:
            if it["source"] not in dup["also"] and it["source"] != dup["source"]:
                dup["also"].append(it["source"])
            continue
        seen_links.add(it["link"])
        it["_n"], it["also"] = n, []
        kept.append(it)
    return kept


# ── 分類 ───────────────────────────────────────────────
def classify(items):
    buckets = {c["name"]: [] for c in config.CATEGORIES}
    for it in items:
        title = it["title"]
        if any(w in title for w in config.GLOBAL_EXCLUDE):
            continue
        forced = it.get("force_category")
        if forced in buckets:  # 指定分類的來源（如星洲日報、Bangkok Post）直接歸入
            it["score"] = it.get("score", 0) * 3 + len(it["also"]) * 2
            buckets[forced].append(it)
            continue
        text = title + " " + it["summary"]
        for c in config.CATEGORIES:
            if any(w in text for w in c.get("exclude", [])):
                continue
            title_hits = sum(1 for w in c["keywords"] if w in title)
            body_hits = sum(1 for w in c["keywords"] if w in it["summary"])
            for w, ctx in c.get("keywords_if", {}).items():
                if w in title and any(x in text for x in ctx):
                    title_hits += 1
            if title_hits == 0 and (body_hits < 2 or c.get("title_must_match")):
                continue  # 標題沒中，內文至少要中 2 個才算
            if (any(w in title for w in c.get("exclude_title", []))
                    or any(re.search(r, title) for r in c.get("exclude_title_regex", []))):
                break  # 屬於這個分類但是不要的內容（贊助活動、股票盤勢等），整則不收，也不轉到其他分類
            if c.get("require_any") and not any(w in text for w in c["require_any"]):
                continue
            if c.get("require_title_any") and not any(w in title for w in c["require_title_any"]):
                continue
            score = title_hits * 3 + body_hits
            score += 2 * sum(1 for w in c.get("boost", []) if w in title)
            if it["section"] in c.get("bonus_sections", []):
                score += 2
            score += len(it["also"]) * 2  # 多家媒體報導 = 較重要
            it["score"] = score
            buckets[c["name"]].append(it)
            break
    for name in buckets:
        buckets[name].sort(key=lambda x: (-x["score"], -x["time"].timestamp()))
        limit = config.MAX_BY_CATEGORY.get(name, config.MAX_PER_CATEGORY)
        buckets[name] = buckets[name][:limit]
    return buckets


# ── 輸出 HTML ──────────────────────────────────────────
def render_html(buckets, now, errors):
    total = sum(len(v) for v in buckets.values())
    parts = [f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head>
<body style="font-family:'Microsoft JhengHei',Arial,sans-serif;color:#222;max-width:760px;margin:auto">
<h2 style="border-bottom:3px solid #1a5490;padding-bottom:6px">台灣金融經濟新聞摘要｜{now:%Y/%m/%d (%a) %H:%M}</h2>
<p style="color:#666;font-size:13px">來源：{SOURCES_LABEL}｜過去 {config.HOURS_WINDOW} 小時｜共 {total} 則</p>"""]
    picker_url = os.environ.get("PICKER_URL") or config.PICKER_URL
    if picker_url:
        parts.append(
            f'<p><a href="{html.escape(picker_url)}" style="display:inline-block;background:#1a5490;'
            'color:#fff;padding:8px 16px;border-radius:6px;text-decoration:none;font-weight:bold">'
            '📝 挑選新聞，產生 Word 簡報</a></p>')
    for name in config.DISPLAY_ORDER:
        lst = buckets.get(name, [])
        parts.append(f'<h3 style="background:#eef3f9;padding:6px 10px;margin-top:24px">{html.escape(name)}（{len(lst)}）</h3>')
        if not lst:
            parts.append('<p style="color:#999;font-size:13px;margin-left:10px">今日無相關新聞</p>')
            continue
        parts.append('<ul style="padding-left:20px">')
        for it in lst:
            src = it["source"] + ("、" + "、".join(it["also"]) if it["also"] else "")
            summ = (f'<br><span style="color:#555;font-size:13px">{html.escape(it["summary"])}</span>'
                    if it["summary"] else "")
            parts.append(
                f'<li style="margin-bottom:10px"><a href="{html.escape(it["link"])}" '
                f'style="color:#1a5490;font-weight:bold;text-decoration:none">{html.escape(it["title"])}</a>'
                f' <span style="color:#888;font-size:12px">［{html.escape(src)}｜{it["time"]:%m/%d %H:%M}］</span>'
                f'{summ}</li>')
        parts.append("</ul>")
    if errors:
        parts.append('<p style="color:#b00;font-size:12px">⚠ 部分來源抓取失敗：'
                     + html.escape("；".join(errors)) + "</p>")
    parts.append('<p style="color:#999;font-size:12px;border-top:1px solid #ddd;padding-top:8px">'
                 '本信件由程式自動產生，新聞版權屬原媒體所有。</p></body></html>')
    return "\n".join(parts), total


# ── 抓原文重點（給挑選器／Word 用）────────────────────────
BOILERPLATE = ["隱私", "瀏覽器", "請同意", "立刻加入", "版權所有", "訂閱", "延伸閱讀", "browser",
               "偏好來源", "相關新聞", "加入 Google", "加入Google", "追蹤我們", "點我", "看更多"]
# 出現這些字的段落代表內文已結束（網站的推薦、版權宣告等）
STOP_MARKERS = ["相關新聞", "延伸閱讀", "加入Google", "加入 Google", "偏好來源", "熱門", "本網頁已閒置",
                "選擇與事實", "下載中央社", "本網站之文字", "訂戶獨享", "未經授權", "著作權", "版權所有",
                "更多新聞", "推薦閱讀", "感興趣", "猜你喜歡", "瀏覽器不支援", "Sdn Bhd", "Berhad", "Follow我們", "WhatsApp", "版权所有", "相关新闻", "延伸阅读", "热门", "看更多", "訂閱", "※"]
FULL_MAX = 6000  # 全文最長字數（保險上限，一般新聞不會超過）


def _paragraphs(page):
    out = []
    for p in re.findall(r"<p(?:\s[^>]*)?>(.*?)</p>", page, re.S):
        t = clean_text(p)
        if len(t) >= 8:
            out.append(t)
    return out


def _strip_byline(t):
    """去掉開頭的記者署名：「【時報記者XXX／台北報導】」「（中央社記者XXX台北9日電）」「記者XXX／台北報導」"""
    t = t.strip()
    t = re.sub(r"^[【（(][^】）)]{0,40}(記者|報導|電)[^】）)]{0,20}[】）)]\s*", "", t)
    t = re.sub(r"^\S{0,8}\s*(特派)?記者\S{1,12}／\S{1,10}(\d{1,2}日)?(電|報導|即時報導)\s*", "", t)
    return t


def _cut_sentence(t, limit=FULL_MAX):
    """去掉記者署名，超過 limit 字時截到最後一個句號，避免句子斷在一半。"""
    t = _strip_byline(t)
    if len(t) <= limit:
        return t
    cut = t[:limit]
    end = max(cut.rfind("。"), cut.rfind("！"), cut.rfind("？"))
    return cut[:end + 1] if end > 40 else cut.rstrip() + "…"


SOURCE_DOMAINS = {v: k for k, v in config.TW_SITES.items()}
SOURCE_DOMAINS.update({"星洲日報": "sinchew.com.my", "東方日報": "orientaldaily.com.my"})


def resolve_google_link(it):
    """Google 新聞的連結是轉址，抓不到內文；改用標題到 Bing 新聞找同一則的原文網址。"""
    dom = SOURCE_DOMAINS.get(it["source"])
    if not dom:
        return None
    n = norm_title(it["title"])
    url = ("https://www.bing.com/news/search?q=" + quote(f"{it['title']} site:{dom}")
           + "&format=rss&setlang=zh-TW&cc=TW")
    try:
        for e in fetch_feed(url):
            real = parse_qs(urlparse(e.get("link", "")).query).get("url")
            link = real[0] if real else e.get("link", "")
            title = clean_text(e.get("title"))
            if it.get("simplified"):
                title = to_traditional(title)
            if dom in link and difflib.SequenceMatcher(None, n, norm_title(title)).ratio() > 0.8:
                return link
    except Exception:
        pass
    return None


def fetch_full(it):
    """到原文網頁抓整篇內文（從導言一路到文章結尾，段落以換行分隔）；失敗回傳 None。"""
    link = it["link"]
    if "news.google.com" in link:
        link = resolve_google_link(it)
        if not link:
            return None
        it["link"] = link
    try:
        import urllib.request
        req = urllib.request.Request(link, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/124 Safari/537.36"})
        page = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore")
    except Exception:
        return None
    og = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]*)"', page)
    og = clean_text(og.group(1)) if og else ""
    hint = norm_title(og or it["summary"])[:12]
    paras = _paragraphs(page)
    for i, p in enumerate(paras):
        if hint and hint in norm_title(p):
            # 從導言開頭取（去掉前面混入的網站提示文字）
            start = p.find(og[:10]) if og[:10] and og[:10] in p else 0
            body = [_strip_byline(p[start:])]
            for nxt in paras[i + 1:]:
                if any(m in nxt for m in STOP_MARKERS):
                    break
                if any(b in nxt for b in BOILERPLATE):
                    continue
                body.append(nxt)
            # 中央社文末「（編輯：XXX）1141213」
            body[-1] = re.sub(r"\s*（(編輯|編譯)[:：][^）]*）\s*\d*\s*$", "", body[-1])
            return _cut_sentence("\n".join(x for x in body if x))
    if og and not og.endswith(("…", "...")):
        return _cut_sentence(og)
    return None


def add_full_text(buckets):
    """入選的新聞平行抓原文全文，存到 it["full"]；抓不到就用摘要。"""
    from concurrent.futures import ThreadPoolExecutor
    items = [it for lst in buckets.values() for it in lst]
    with ThreadPoolExecutor(max_workers=8) as ex:
        fulls = list(ex.map(fetch_full, items))
    ok = 0
    for it, full in zip(items, fulls):
        if full and it.get("simplified"):
            full = to_traditional(full)
        if full and len(full) >= len(it["summary"].rstrip("….")) * 0.8:
            it["full"] = full
            ok += 1
        else:
            it["full"] = it["summary"]
    print(f"原文全文：{ok}/{len(items)} 則抓到全文")


# ── 新聞挑選器網頁 ─────────────────────────────────────
SOURCES_LABEL = "工商時報、經濟日報、中央社、東方日報、星洲日報"
WEEKDAYS = "一二三四五六日"


def _load_logo():
    """有 assets/logo.png 就放進 Word 首頁（base64 + 寬高）；沒有就不放。"""
    import base64
    import struct
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "logo.png")
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        b = f.read()
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        print("assets/logo.png 不是 PNG 檔，略過 LOGO")
        return None
    w, h = struct.unpack(">II", b[16:24])
    return {"b64": base64.b64encode(b).decode("ascii"), "w": w, "h": h}


def render_picker(buckets, now):
    """產生「新聞挑選器」網頁：勾選新聞後在瀏覽器直接產生 Word 簡報。"""
    import hashlib
    import json
    cats = []
    for name in config.DISPLAY_ORDER:
        items = []
        for it in buckets.get(name, []):
            src = it["source"] + ("、" + "、".join(it["also"]) if it["also"] else "")
            items.append({
                "id": hashlib.md5(it["link"].encode("utf-8")).hexdigest()[:10],
                "title": it["title"], "summary": it.get("full") or it["summary"], "link": it["link"],
                "source": src, "time": f'{it["time"]:%m/%d %H:%M}',
                "date": f'{it["time"]:%Y.%m.%d}',
            })
        cats.append({"name": name, "items": items})
    data = {
        "date_key": f"{now:%Y%m%d}",
        "date_label": f"{now:%Y/%m/%d}（{WEEKDAYS[now.weekday()]}）",
        "date_slash": f"{now:%Y/%m/%d}",
        "sources": SOURCES_LABEL,
        "categories": cats,
        "logo": _load_logo(),
    }
    # 避免新聞內容提前結束 <script> 區塊
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    tpl_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "picker_template.html")
    with open(tpl_path, encoding="utf-8") as f:
        tpl = f.read()
    return tpl.replace("__DATE__", data["date_label"]).replace("__DATA__", payload)


# ── 寄信 ───────────────────────────────────────────────
def send_mail(subject, body_html):
    host = os.environ["SMTP_HOST"]
    port = int(os.environ.get("SMTP_PORT") or "587")
    user = os.environ["SMTP_USER"]
    password = os.environ["SMTP_PASSWORD"]
    sender = os.environ.get("MAIL_FROM") or user
    to = [a.strip() for a in (os.environ.get("MAIL_TO") or ",".join(config.MAIL_TO)).split(",") if a.strip()]
    if not to:
        sys.exit("沒有收件人：請在 GitHub Secrets 設定 MAIL_TO（多人用逗號分隔）")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr(("金融新聞摘要", sender))
    msg["To"] = ", ".join(to)
    msg.attach(MIMEText(body_html, "html", "utf-8"))

    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=ctx, timeout=60) as s:
            s.login(user, password)
            s.sendmail(sender, to, msg.as_string())
    else:
        with smtplib.SMTP(host, port, timeout=60) as s:
            s.starttls(context=ctx)
            s.login(user, password)
            s.sendmail(sender, to, msg.as_string())
    print(f"已寄出給：{', '.join(to)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="只產生 HTML 預覽，不寄信")
    ap.add_argument("--send-only", action="store_true",
                    help="不重抓新聞，直接寄出上一次 --dry-run 產生的信件")
    ap.add_argument("--out", default="output", help="HTML 存檔資料夾")
    ap.add_argument("--site", default="site", help="新聞挑選器網頁輸出資料夾（放上 GitHub Pages）")
    args = ap.parse_args()

    import json
    meta_path = os.path.join(args.out, "latest.json")
    if args.send_only:
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
        with open(meta["path"], encoding="utf-8") as f:
            send_mail(meta["subject"], f.read())
        return

    now = dt.datetime.now(TZ)
    since = now - dt.timedelta(hours=config.HOURS_WINDOW)
    raw, errors, donors = collect(since)
    items = dedupe(raw)
    fill_summaries(items, donors)
    buckets = classify(items)
    add_full_text(buckets)
    body, total = render_html(buckets, now, errors)

    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, f"news_{now:%Y%m%d}.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(body)
    os.makedirs(args.site, exist_ok=True)
    picker = os.path.join(args.site, "index.html")
    with open(picker, "w", encoding="utf-8") as f:
        f.write(render_picker(buckets, now))
    print(f"抓到 {len(raw)} 則，去重後 {len(items)} 則，入選 {total} 則 → {path}；挑選器 → {picker}")
    for name in config.DISPLAY_ORDER:
        print(f"  {name}: {len(buckets.get(name, []))}")
    if errors:
        print("抓取失敗：", *errors, sep="\n  ", file=sys.stderr)

    subject = f"【金融新聞摘要】{now:%Y/%m/%d} 共 {total} 則"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({"subject": subject, "path": path}, f, ensure_ascii=False)
    if not args.dry_run:
        send_mail(subject, body)


if __name__ == "__main__":
    main()
