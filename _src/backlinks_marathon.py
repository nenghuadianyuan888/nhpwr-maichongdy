# -*- coding: utf-8 -*-
"""脉冲电源站夜间外链马拉松（运行在 GitHub Actions 服务器）。

用途：
  - 在指定结束时间前，按队列逐个尝试新的免登录外链渠道（内容平台 / 目录站 / 可提交表单探测）。
  - 每完成一步立刻把状态写入 _src/logs/backlinks_state.json 和 _src/logs/backlinks_marathon.json，
    并可由 --git-sync 立即提交回 main（即使后续中断也不丢结果）。
  - 已处于 published/submitted/awaiting_email 的站点不重复提交；成功文案与报错均记录。

用法：
  python3 _src/backlinks_marathon.py --dry-run
  python3 _src/backlinks_marathon.py --end "2026-12-27T06:45:00+08:00" --git-sync
  python3 _src/backlinks_marathon.py --only telegraph
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE_PATH = os.path.join(HERE, "logs", "backlinks_state.json")
LOG_PATH = os.path.join(HERE, "logs", "backlinks_marathon.json")
TZ = datetime.timezone(datetime.timedelta(hours=8))

SITE_URL = "https://maichongdy.nhpwr.com/"
RSS_URL = "https://maichongdy.nhpwr.com/rss.xml"
EMAIL = "18766446695@163.com"
TITLE = "Nenghua Pulse Power Supply"
SHORT_DESC = (
    "Nenghua designs and manufactures high-voltage, high-power, high-frequency, nanosecond, "
    "bipolar and programmable pulse power supplies for plating, plasma, water treatment, battery and laser applications."
)
LONG_DESC = SHORT_DESC + (
    " The product range covers 1 kW to 1 MW, 1 kV to 150 kV, air-cooled and water-cooled units, "
    "pulse generators and turnkey cabinets. The website provides load-based selection guidance, "
    "parameter windows, application notes and bilingual technical articles, and accepts load data for quotation."
)
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": UA,
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# 前 4 个为优先尝试；其余为待探测的通用目录站（页面若无验证码且字段可映射，会自动提交）。
QUEUE = [
    {"key": "telegraph", "name": "Telegraph", "kind": "telegraph", "target": "https://telegra.ph/"},
    {"key": "telegraph_bipolar", "name": "Telegraph (Bipolar article)", "kind": "telegraph-bipolar", "target": "https://telegra.ph/"},
    {"key": "graph", "name": "Graph.org (Programmable article)", "kind": "graph", "target": "https://graph.org/"},
    {"key": "telegraph_plasma", "name": "Telegraph (Plasma article)", "kind": "telegraph-plasma", "target": "https://telegra.ph/"},
    {"key": "graph_water", "name": "Graph.org (Water treatment article)", "kind": "graph-water", "target": "https://graph.org/"},
    {"key": "writeas", "name": "Write.as", "kind": "writeas", "target": "https://write.as/"},
    {"key": "go-findyou", "name": "Go-FindYou.de", "kind": "generic", "target": "https://www.go-findyou.de/eintrag-einreichen"},
    {"key": "informationcrawler", "name": "InformationCrawler", "kind": "generic", "target": "https://www.informationcrawler.com/submit.php"},
    {"key": "linksstart", "name": "Linksstart.nl", "kind": "generic", "target": "https://www.linksstart.nl/nieuwe_link.php"},
    # 以下为待探测目录（来自 Hyklinks / BlogHints 候选池，按顺序逐个探测；验证码/登录/付费会自动跳过）
    {"key": "probe_freeseolink", "name": "FreeSeoLink.org", "kind": "generic", "target": "https://www.freeseolink.org/submit.php"},
    {"key": "probe_lemon", "name": "Lemon Directory", "kind": "generic", "target": "http://www.lemon-directory.com/submit.php"},
    {"key": "probe_redlinker", "name": "Red Linker", "kind": "generic", "target": "http://www.redlinker.com/submit.php"},
    {"key": "probe_alivelinks", "name": "Alive Links", "kind": "generic", "target": "http://www.alivelinks.org/submit.php"},
    {"key": "probe_kizex", "name": "Kizex", "kind": "generic", "target": "https://www.kizex.com/submit.php"},
    {"key": "probe_poordirectory", "name": "Poor Directory", "kind": "generic", "target": "https://www.poordirectory.com/submit.php"},
    {"key": "probe_bluesparkle", "name": "Blue Sparkle Directory", "kind": "generic", "target": "https://www.bluesparkledirectory.com/submit.php"},
    {"key": "probe_royaldirectory", "name": "Royal Directory", "kind": "generic", "target": "https://www.royaldirectory.biz/submit.php"},
    {"key": "probe_sublimelink", "name": "Sublime Link", "kind": "generic", "target": "http://www.sublimelink.org/submit.php"},
    {"key": "probe_bluebook", "name": "BlueBook Directory", "kind": "generic", "target": "https://www.bluebook-directory.com/submit.php"},
    {"key": "probe_sitepromotion", "name": "SitePromotionDirectory", "kind": "generic", "target": "https://www.sitepromotiondirectory.com/submit.php"},
    {"key": "probe_greylinker", "name": "Grey Linker", "kind": "generic", "target": "http://www.greylinker.com/submit.php"},
    {"key": "probe_caida", "name": "Caida", "kind": "generic", "target": "https://caida.eu/submit.php"},
    {"key": "probe_targetlink", "name": "Target Link", "kind": "generic", "target": "http://www.targetlink.biz/submit.php"},
    {"key": "probe_uniquelisting", "name": "Unique Listing", "kind": "generic", "target": "https://www.uniquelisting.com/submit.php"},
    {"key": "probe_blackgreen", "name": "Black Green Directory", "kind": "generic", "target": "https://www.blackgreendirectory.com/submit.php"},
    {"key": "probe_directory9", "name": "Directory 9", "kind": "generic", "target": "https://www.directory9.biz/submit.php"},
    {"key": "probe_ultimatedir", "name": "Ultimate Dir", "kind": "generic", "target": "https://www.ultimatedir.com/submit.php"},
    {"key": "probe_prolink", "name": "Pro Link Directory", "kind": "generic", "target": "https://www.prolinkdirectory.com/submit.php"},
    {"key": "probe_trafficdirectory", "name": "Traffic Directory", "kind": "generic", "target": "https://www.trafficdirectory.org/submit.php"},
    {"key": "probe_familydir", "name": "Family Dir", "kind": "generic", "target": "https://www.familydir.com/submit.php"},
    {"key": "probe_yellowlinker", "name": "Yellow Linker", "kind": "generic", "target": "http://www.yellowlinker.com/submit.php"},
    {"key": "probe_redditdirectory", "name": "Reddit Directory", "kind": "generic", "target": "https://www.reddit-directory.com/submit.php"},
    {"key": "probe_activewebdir", "name": "Active Web Dir", "kind": "generic", "target": "https://www.activewebdir.com/submit.html"},
    {"key": "probe_ilink", "name": "iLink Directory", "kind": "generic", "target": "https://www.ilinkdirectory.com/submit.html"},
    {"key": "probe_qualitylinks", "name": "Quality Links Dir", "kind": "generic", "target": "https://www.qualitylinksdir.com/submit.html"},
    {"key": "probe_elitedir", "name": "Elite Dir", "kind": "generic", "target": "https://www.elitedir.com/submit-a-listing.html"},
    {"key": "probe_ayroo", "name": "Ayroo", "kind": "generic", "target": "https://www.ayroo.com/submit-a-listing/"},
    {"key": "probe_acedir", "name": "Ace Dir", "kind": "generic", "target": "https://www.acedir.com/submit-a-listing/"},
    {"key": "probe_primeLinks", "name": "Prime Links Directory", "kind": "generic", "target": "https://www.primelinksdirectory.com/submit-a-link.html"},
    {"key": "probe_apexdir", "name": "Apex Dir", "kind": "generic", "target": "https://www.apexdir.com/submit.html"},
]


def now_iso():
    return datetime.datetime.now(TZ).isoformat(timespec="seconds")


def load_state(path):
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                s = json.load(f)
            if isinstance(s, dict) and isinstance(s.get("targets"), dict):
                return s
        except Exception:
            pass
    return {"updated_at": None, "last_run": None, "targets": {}}


def save_state(path, state):
    state["updated_at"] = now_iso()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def visible_text(resp):
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def short(s, n=260):
    return re.sub(r"\s+", " ", str(s or "")).strip()[:n]


def git_sync(msg):
    """把状态与日志提交回 main；失败只打印，不中断夜间任务。"""
    rels = ["_src/logs/backlinks_state.json", "_src/logs/backlinks_marathon.json"]
    try:
        subprocess.run(["git", "add"] + rels, cwd=ROOT, check=True, capture_output=True, text=True)
        st = subprocess.run(["git", "status", "--porcelain", "--"] + rels, cwd=ROOT, capture_output=True, text=True)
        if not st.stdout.strip():
            return True
        subprocess.run(["git", "commit", "-m", msg], cwd=ROOT, check=True, capture_output=True, text=True)
        subprocess.run(["git", "pull", "--rebase", "origin", "main"], cwd=ROOT, check=False, capture_output=True, text=True)
        p = subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=ROOT, capture_output=True, text=True)
        if p.returncode != 0:
            print("[marathon] git push failed:", short(p.stderr or p.stdout, 200), flush=True)
            return False
        return True
    except Exception as e:
        print("[marathon] git_sync error:", short(e, 200), flush=True)
        return False


# ---------------------------------------------------------------------------
# 内容平台：Telegraph / Write.as
# ---------------------------------------------------------------------------

def attempt_telegraph(timeout=30, title=None, content=None, domain="telegra.ph"):
    api_base = "https://api.%s" % domain
    site_base = "https://%s" % domain
    s = requests.Session()
    s.headers.update(HEADERS)
    try:
        r = s.post(
            api_base + "/createAccount",
            data={"short_name": "NenghuaPulse", "author_name": "Nenghua Pulse Power", "author_url": SITE_URL},
            timeout=timeout,
        )
    except Exception as e:
        return {"status": "failed", "detail": "Telegraph API 请求失败: %s" % short(e, 180)}
    if r.status_code != 200:
        return {"status": "failed", "http": r.status_code, "detail": "Telegraph createAccount HTTP %s: %s" % (r.status_code, short(r.text, 140))}
    try:
        res = r.json().get("result") or {}
    except Exception:
        return {"status": "failed", "http": r.status_code, "detail": "Telegraph createAccount 非 JSON 响应"}
    token = res.get("access_token")
    if not token:
        return {"status": "failed", "detail": "Telegraph 未返回 access_token: %s" % short(r.text, 160)}
    title = title or "Pulse Power Supply Selection Notes"
    if content is None:
        content = [
            {"tag": "p", "children": [
                "Pulse power supplies are widely used in electroplating, plasma processing, water treatment, battery formation, pulsed magnetic fields, laser systems and research equipment. ",
                "Selection should start from the load: peak voltage, average and peak current, pulse frequency, pulse width, duty cycle, waveform, polarity and cooling method."
            ]},
            {"tag": "p", "children": [
                "Jinan Nenghua Electromechanical Equipment Co., Ltd. designs and manufactures high-voltage, high-power, high-frequency, nanosecond, bipolar and programmable pulse power supplies from 1 kW to 1 MW and 1 kV to 150 kV. ",
                "The website provides load-based selection guidance, parameter windows, application notes and bilingual technical articles for engineers."
            ]},
            {"tag": "p", "children": [
                "Official website: ",
                {"tag": "a", "attrs": {"href": SITE_URL, "target": "_blank"}, "children": ["Nenghua Pulse Power Supply"]}
            ]},
        ]
    try:
        r2 = s.post(
            api_base + "/createPage",
            data={"access_token": token, "title": title, "author_name": "Nenghua Pulse Power",
                  "author_url": SITE_URL, "content": json.dumps(content, ensure_ascii=False), "return_content": "false"},
            timeout=timeout,
        )
    except Exception as e:
        return {"status": "failed", "detail": "Telegraph createPage 请求失败: %s" % short(e, 180)}
    if r2.status_code != 200:
        return {"status": "failed", "http": r2.status_code, "detail": "Telegraph createPage HTTP %s: %s" % (r2.status_code, short(r2.text, 140))}
    try:
        data = r2.json().get("result") or {}
    except Exception:
        data = {}
    url = data.get("url") or ""
    if url.startswith("/"):
        url = site_base + url
    if not url:
        return {"status": "failed", "detail": "Telegraph createPage 未返回 URL: %s" % short(r2.text, 160)}
    try:
        rv = s.get(url, timeout=20)
        if rv.status_code == 200 and "maichongdy.nhpwr.com" in rv.text:
            return {"status": "published", "url": url, "http": rv.status_code, "detail": "%s 文章已上线，正文含官网链接" % domain}
    except Exception:
        pass
    return {"status": "submitted", "url": url, "detail": "%s API 返回页面 URL，待核验" % domain}


def attempt_telegraph_bipolar(timeout=30):
    """Telegraph 第二篇：双极性与电镀脉冲电源选型（不同标题/正文，避免重复内容）。"""
    content = [
        {"tag": "p", "children": [
            "Bipolar pulse power supplies alternate between positive and negative current pulses. ",
            "In electroplating and surface finishing, bipolar waveforms help improve coating uniformity, reduce dendrite growth on complex parts, and control the grain structure of decorative and functional layers."
        ]},
        {"tag": "p", "children": [
            "Before selecting a bipolar pulse power supply, define the positive and negative peak voltage, average and peak current, pulse width, frequency, duty cycle, current reversal ratio, waveform and cooling method. ",
            "Output cable length, load impedance and process tank chemistry also affect the actual waveform at the workpiece."
        ]},
        {"tag": "p", "children": [
            "Jinan Nenghua Electromechanical Equipment Co., Ltd. designs and manufactures high-voltage, high-power, high-frequency, nanosecond, bipolar and programmable pulse power supplies from 1 kW to 1 MW and 1 kV to 150 kV. ",
            "Selection notes and application articles are published at ",
            {"tag": "a", "attrs": {"href": SITE_URL, "target": "_blank"}, "children": ["Nenghua Pulse Power Supply"]},
            "."
        ]},
    ]
    return attempt_telegraph(timeout=timeout, title="Bipolar Pulse Power Supplies for Electroplating and Surface Treatment", content=content)


def attempt_graph(timeout=30):
    """Graph.org（Telegraph 镜像，同 API）：可编程脉冲电源在电池化成与水处理中的应用。"""
    content = [
        {"tag": "p", "children": [
            "Programmable pulse power supplies let process engineers adjust voltage, current, pulse width, frequency and duty cycle from a recipe. ",
            "In battery formation and water treatment, this flexibility helps match the waveform to each process stage and reproduce production recipes consistently."
        ]},
        {"tag": "p", "children": [
            "For battery formation, define the charging current, voltage limit, pulse pattern, cycle time and channel count. ",
            "For water treatment and electrochemical processes, specify peak voltage, average current, polarity, protection class and cooling method."
        ]},
        {"tag": "p", "children": [
            "Jinan Nenghua Electromechanical Equipment Co., Ltd. manufactures high-voltage, high-power, high-frequency, nanosecond, bipolar and programmable pulse power supplies from 1 kW to 1 MW and 1 kV to 150 kV. ",
            "Selection guidance and application notes: ",
            {"tag": "a", "attrs": {"href": SITE_URL, "target": "_blank"}, "children": ["Nenghua Pulse Power Supply"]},
            "."
        ]},
    ]
    return attempt_telegraph(timeout=timeout, title="Programmable Pulse Power Supplies for Battery Formation and Water Treatment", content=content, domain="graph.org")


def attempt_telegraph_plasma(timeout=30):
    """Telegraph 第三篇：高频等离子与表面处理脉冲电源。"""
    content = [
        {"tag": "p", "children": [
            "High-frequency pulse power supplies are used in plasma surface treatment, sputtering, coating, etching and thin-film processing. ",
            "At higher frequencies, pulse rise time, parasitic inductance and cable routing become important because they shape the voltage spike and the energy delivered to the plasma load."
        ]},
        {"tag": "p", "children": [
            "Define the working frequency range, pulse width, duty cycle, output voltage and current, average power and load impedance before selecting a supply. ",
            "For plasma processes, engineers also specify arc handling, polarity, cooling, interface signals and protection against reflected energy."
        ]},
        {"tag": "p", "children": [
            "Jinan Nenghua Electromechanical Equipment Co., Ltd. designs high-voltage, high-power, high-frequency, nanosecond, bipolar and programmable pulse power supplies from 1 kW to 1 MW and 1 kV to 150 kV. ",
            "Application notes and selection guidance: ",
            {"tag": "a", "attrs": {"href": SITE_URL, "target": "_blank"}, "children": ["Nenghua Pulse Power Supply"]},
            "."
        ]},
    ]
    return attempt_telegraph(timeout=timeout, title="High-Frequency Pulse Power Supplies for Plasma and Surface Treatment", content=content, domain="telegra.ph")


def attempt_graph_water(timeout=30):
    """Graph.org 第二篇：水处理脉冲电源选型。"""
    content = [
        {"tag": "p", "children": [
            "Pulse power supplies are used in water treatment for electrochemical oxidation, descaling, disinfection and membrane cleaning. ",
            "The waveform can influence electrode life, energy consumption and reaction selectivity, so the power supply should be selected for the actual water chemistry and cell design."
        ]},
        {"tag": "p", "children": [
            "Key parameters include peak voltage, average and peak current, pulse frequency, pulse width, duty cycle, polarity, output cables and cooling. ",
            "Electrode configuration, conductivity and flow rate also affect the load seen by the supply."
        ]},
        {"tag": "p", "children": [
            "Jinan Nenghua Electromechanical Equipment Co., Ltd. manufactures high-voltage, high-power, high-frequency, nanosecond, bipolar and programmable pulse power supplies from 1 kW to 1 MW and 1 kV to 150 kV. ",
            "Selection notes: ",
            {"tag": "a", "attrs": {"href": SITE_URL, "target": "_blank"}, "children": ["Nenghua Pulse Power Supply"]},
            "."
        ]},
    ]
    return attempt_telegraph(timeout=timeout, title="Water Treatment Pulse Power Supply Selection Notes", content=content, domain="graph.org")


def attempt_writeas(timeout=30):
    body = (
        "# Pulse Power Supply Selection Notes\n\n"
        "Pulse power supplies are used in electroplating, plasma, water treatment, battery formation, "
        "pulsed magnetic fields, lasers and research. Selection starts from peak voltage, average and peak "
        "current, pulse frequency, pulse width, duty cycle, waveform and cooling.\n\n"
        "Nenghua designs and manufactures high-voltage, high-power, high-frequency, nanosecond, bipolar and "
        "programmable pulse power supplies from 1 kW to 1 MW and 1 kV to 150 kV.\n\n"
        "Official website: [Nenghua Pulse Power Supply](%s)\n" % SITE_URL
    )
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({"Content-Type": "application/json", "Accept": "application/json"})
    try:
        r = s.post("https://write.as/api/posts", data=json.dumps({"body": body}), timeout=timeout)
    except Exception as e:
        return {"status": "failed", "detail": "Write.as 请求失败: %s" % short(e, 180)}
    if r.status_code not in (200, 201):
        return {"status": "failed", "http": r.status_code, "detail": "Write.as HTTP %s: %s" % (r.status_code, short(r.text, 140))}
    try:
        data = (r.json().get("data") or {})
    except Exception:
        data = {}
    url = data.get("url") or ""
    if not url and data.get("id"):
        url = "https://write.as/%s" % data.get("id")
    if not url:
        return {"status": "failed", "http": r.status_code, "detail": "Write.as 未返回文章 URL: %s" % short(r.text, 160)}
    try:
        rv = s.get(url, headers={k: v for k, v in HEADERS.items()}, timeout=20)
        if rv.status_code == 200 and "maichongdy.nhpwr.com" in rv.text:
            return {"status": "published", "url": url, "http": rv.status_code, "detail": "Write.as 匿名文章已上线，正文含官网链接"}
    except Exception:
        pass
    return {"status": "submitted", "url": url, "detail": "Write.as API 返回文章 URL，待核验"}


# ---------------------------------------------------------------------------
# 通用 HTTP 表单探测 / 提交（仅对无验证码、无密码字段的简单免登录目录）
# ---------------------------------------------------------------------------

URL_RE = re.compile(r"(^|_|\[)(url|website|site|site_url|siteurl|website_url|websiteurl|web|link|links|linkurl|homepage)(_|\]|$)", re.I)
TITLE_RE = re.compile(r"(^|_|\[)(title|sitename|site_title|site_name|name|name_of_site|company|business|firm|naam|titel|nom)(_|\]|$)", re.I)
DESC_RE = re.compile(r"(desc|description|omschrijving|about|message|beschreibung|opis|tagline|summary|details)", re.I)
EMAIL_RE = re.compile(r"(email|e-mail|mail)", re.I)
CAPTCHA_RE = re.compile(r"captcha|turnstile|recaptcha|hcaptcha|are you human|not a robot", re.I)
ERROR_RE = re.compile(
    r"an error has occured|an error has occurred|error occurred|error has occurred|invalid (url|website|email|link)|"
    r"please (enter|fill|provide)|required field|missing required|captcha|security check failed|too many requests|"
    r"already (listed|submitted|exists)|submission failed|access denied|forbidden|not allowed|"
    r"错误|验证码|失败", re.I)
SUCCESS_RE = re.compile(
    r"thank you|thanks|success|submitted|submission received|pending|awaiting|under review|in the queue|"
    r"received|approved|added successfully|listing added|will be reviewed|review within|erfolgreich|überprüfung|"
    r"schválen|schvalen|thanks,|successfully", re.I)
BAD_OPTION_RE = re.compile(r"featured|paid|premium|express|ultimate|sponsor|\\$|€|£", re.I)
GOOD_OPTION_RE = re.compile(
    r"industrial|electrical|electronics|electric|energy|engineering|manufactur|technology|business|"
    r"computers?|science|general|other|misc|zakelijk|energie|industrial goods", re.I)


def attr_key(e):
    return (e.get("name") or e.get("id") or e.get("placeholder") or "").strip()


def decode_resp(r):
    try:
        return r.content.decode("utf-8")
    except Exception:
        try:
            return r.content.decode(r.apparent_encoding or "latin-1", errors="replace")
        except Exception:
            return r.text


def select_choice(select_el):
    opts = select_el.find_all("option")
    if not opts:
        return None
    valid = [(o.get("value"), o.get_text(" ", strip=True)) for o in opts if (o.get("value") is not None and o.get("value") != "")]
    # 先按关键词找非付费选项
    for v, t in valid:
        if GOOD_OPTION_RE.search(t) and not BAD_OPTION_RE.search(t):
            return v
    for v, t in valid:
        if not BAD_OPTION_RE.search(t) and not re.search(r"select|choose|category|rubriek|kategorie|\[top\]", t, re.I):
            return v
    return valid[0][0] if valid else None


def try_generic(entry, timeout=25):
    url = entry["target"]
    s = requests.Session()
    s.headers.update(HEADERS)
    try:
        r = s.get(url, timeout=timeout, allow_redirects=True)
    except Exception as e:
        return {"status": "failed", "detail": "GET 失败: %s" % short(e, 180)}
    if r.status_code != 200 or not r.text:
        return {"status": "failed", "http": r.status_code, "detail": "GET HTTP %s / 空响应" % r.status_code}
    html_text = decode_resp(r)
    if CAPTCHA_RE.search(html_text):
        return {"status": "skipped", "detail": "页面含验证码/Cloudflare 防护，跳过"}
    soup = BeautifulSoup(html_text, "html.parser")
    forms = soup.find_all("form")
    best = None
    for f in forms:
        fields = [e for e in f.find_all(["input", "textarea", "select"]) if e.get("name")]
        if not fields:
            continue
        if any((e.get("type") or "").lower() == "password" for e in fields):
            continue
        names = [e.get("name") for e in fields]
        has_url = any(e.get("type") == "url" or URL_RE.search(e.get("name") or "") for e in fields)
        if not has_url:
            continue
        best = f
        break
    if best is None:
        return {"status": "skipped", "detail": "未发现含 URL 字段的免登录表单"}
    form_text = str(best)
    if CAPTCHA_RE.search(form_text) or "g-recaptcha" in form_text or "cf-turnstile" in form_text or "h-captcha" in form_text:
        return {"status": "skipped", "detail": "表单含验证码，跳过"}
    method = (best.get("method") or "post").lower()
    action = best.get("action") or r.url
    action = urllib.parse.urljoin(r.url, action)
    enctype = (best.get("enctype") or "").lower()
    data = {}
    errors = []
    cat_selects = []
    for e in best.find_all(["input", "textarea", "select"]):
        nm = e.get("name")
        if not nm:
            continue
        typ = (e.get("type") or "text").lower()
        if typ in ("submit", "button", "image", "reset", "file"):
            continue
        if typ == "hidden":
            data[nm] = e.get("value") or ""
            continue
        if typ == "checkbox":
            label = nm + " " + (e.get("id") or "")
            if re.search(r"terms|agree|rules|privacy|gdpr|confirm|consent|accept", label, re.I):
                data[nm] = e.get("value") or "on"
            continue
        if typ == "radio":
            # 仅处理同一 name 一次
            if nm in data:
                continue
            group = best.find_all("input", {"name": nm, "type": "radio"})
            picks = []
            for g in group:
                gid = g.get("id") or ""
                lab = soup.find("label", {"for": gid}) if gid else None
                txt = " ".join(filter(None, [lab.get_text(" ", strip=True) if lab else "", g.get("value") or ""]))
                picks.append((g, txt))
            good = [g for g, t in picks if re.search(r"free|regular|basic|standard|free listing", t, re.I) and not BAD_OPTION_RE.search(t)]
            if good:
                data[nm] = good[0].get("value") or "on"
            elif entry.get("allow_any_radio"):
                data[nm] = picks[0][0].get("value") if picks else ""
            continue
        if e.name == "select":
            if re.search(r"cat", nm, re.I):
                cat_selects.append(e)
            continue
        key = attr_key(e) or nm
        val = None
        if typ == "url" or URL_RE.search(nm):
            val = SITE_URL
        elif typ == "email" or EMAIL_RE.search(nm):
            val = EMAIL
        elif e.name == "textarea" or DESC_RE.search(nm):
            val = SHORT_DESC if len(SHORT_DESC) < 200 else LONG_DESC
        elif TITLE_RE.search(nm):
            val = TITLE
        if val is not None:
            data[nm] = val
    # 填充分类下拉（按页面顺序逐个选择；优先非付费行业类）
    for sel in cat_selects:
        v = select_choice(sel)
        if v is not None:
            data[sel.get("name")] = v
    # 如果含 LINK_TYPE 但没选到免费项，放弃
    if any(e.get("name") == "LINK_TYPE" for e in best.find_all("input")) and "LINK_TYPE" not in data:
        return {"status": "skipped", "detail": "仅见付费/特殊链接类型，未匹配免费档"}
    if not any(v == SITE_URL for v in data.values()):
        return {"status": "skipped", "detail": "未能映射 URL 字段"}
    if not any(v == TITLE for v in data.values()):
        return {"status": "skipped", "detail": "未能映射标题字段"}
    # 旧式 PHP 提交补全
    names = {e.get("name") for e in best.find_all(["input", "textarea", "select"]) if e.get("name")}
    if "formSubmitted" in names:
        data.setdefault("formSubmitted", "1")
    if "continue" in names:
        data.setdefault("continue", "Continue...")
    if "AGREERULES" in names:
        data.setdefault("AGREERULES", "on")
    if "OWNER_NEWSLETTER_ALLOW" in names:
        data.pop("OWNER_NEWSLETTER_ALLOW", None)

    headers = {"Referer": r.url, "Origin": "https://%s" % urllib.parse.urlparse(action).netloc}
    try:
        if "multipart/form-data" in enctype or "multipart" in form_text.lower():
            r2 = s.post(action, data=data, files={"__dummy__": ("", "")}, headers=headers, timeout=timeout, allow_redirects=True)
        else:
            r2 = s.post(action, data=data, headers=headers, timeout=timeout, allow_redirects=True)
    except Exception as e:
        return {"status": "failed", "detail": "POST 失败: %s" % short(e, 180)}
    text = visible_text(r2)
    low = text.lower()
    if ERROR_RE.search(text):
        return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": "提交后返回报错: %s" % short(text, 220)}
    if SUCCESS_RE.search(text) or r2.status_code in (301, 302, 303):
        return {"status": "submitted", "http": r2.status_code, "url": r2.url, "detail": "自动填表提交成功: %s" % short(text, 220)}
    return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": "未识别到成功提示: %s" % short(text, 220)}


def dispatch(entry):
    kind = entry.get("kind")
    if kind == "telegraph":
        return attempt_telegraph()
    if kind == "telegraph-bipolar":
        return attempt_telegraph_bipolar()
    if kind == "graph":
        return attempt_graph()
    if kind == "telegraph-plasma":
        return attempt_telegraph_plasma()
    if kind == "graph-water":
        return attempt_graph_water()
    if kind == "writeas":
        return attempt_writeas()
    return try_generic(entry)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--end", default="2026-12-27T06:45:00+08:00", help="北京时间结束时间（ISO8601）")
    ap.add_argument("--only", default="", help="只尝试指定 key，不等待")
    ap.add_argument("--batch", action="store_true", help="一次性跑完当前待办队列（不按夜间时段等待）")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--git-sync", action="store_true")
    ap.add_argument("--state", default=STATE_PATH)
    a = ap.parse_args()

    state = load_state(a.state)
    targets = state.setdefault("targets", {})
    night = state.setdefault("night_marathon", {})
    night.setdefault("started_at", now_iso())
    night["ends_at"] = a.end
    night.setdefault("queue_total", len(QUEUE))
    attempts = night.setdefault("attempts", [])
    done = {x.get("key") for x in attempts if x.get("status") in ("published", "submitted", "awaiting_email", "skipped", "failed")}
    # 状态里已成功的站不重复；failed 也视为尝试过，但若用户在 --only 指定则允许重试
    for q in QUEUE:
        t = targets.get(q["key"], {})
        if t.get("status") in ("published", "submitted", "awaiting_email"):
            done.add(q["key"])

    todo = [q for q in QUEUE if q["key"] not in done]
    if a.only:
        todo = [q for q in QUEUE if q["key"] == a.only]

    if a.dry_run:
        print(json.dumps({
            "dry_run": True, "now": now_iso(), "end": a.end,
            "total_queue": len(QUEUE), "todo": len(todo),
            "first_todo": [q["key"] for q in todo[:8]],
            "state": {k: v.get("status") for k, v in targets.items()},
        }, ensure_ascii=False, indent=2))
        return 0

    end = datetime.datetime.fromisoformat(a.end)
    if end.tzinfo is None:
        end = end.replace(tzinfo=TZ)
    now = datetime.datetime.now(TZ)

    if a.only:
        q = todo[0] if todo else None
        if not q:
            print("no such/undone key:", a.only)
            return 2
        res = dispatch(q)
        rec = {"at": now_iso(), "key": q["key"], "name": q["name"], "target": q["target"], **res}
        attempts.append(rec)
        targets[q["key"]] = {k: v for k, v in rec.items() if k not in ("at", "key")}
        targets[q["key"]]["at"] = rec["at"]
        save_state(a.state, state)
        print(json.dumps(rec, ensure_ascii=False)[:600])
        return 0

    if not a.batch and now >= end:
        print("[marathon] window already ended at", a.end, "now", now_iso())
        return 0

    print("[marathon] start %s end %s todo=%d batch=%s" % (now_iso(), a.end, len(todo), a.batch), flush=True)
    idx = 0
    while idx < len(todo):
        now = datetime.datetime.now(TZ)
        if not a.batch and now >= end:
            break
        q = todo[idx]
        idx += 1
        print("[marathon] (%d/%d) try %s %s" % (idx, len(todo), q["key"], q["name"]), flush=True)
        try:
            res = dispatch(q)
        except Exception as e:
            res = {"status": "failed", "detail": "exception: %s" % short(e, 200)}
        rec = {"at": now_iso(), "key": q["key"], "name": q["name"], "target": q["target"], **res}
        attempts.append(rec)
        old = targets.get(q["key"], {})
        # 不覆盖已有的 published/submitted
        if old.get("status") not in ("published", "submitted", "awaiting_email"):
            targets[q["key"]] = {k: v for k, v in rec.items() if k not in ("at", "key")}
            targets[q["key"]]["at"] = rec["at"]
            targets[q["key"]]["name"] = q["name"]
        night["attempts"] = attempts
        night["last_attempt_at"] = rec["at"]
        save_state(a.state, state)
        try:
            with open(LOG_PATH, "w", encoding="utf-8") as f:
                json.dump({"updated_at": now_iso(), "ends_at": a.end, "attempts": attempts}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("[marathon] log write error", short(e, 120), flush=True)
        print("[marathon] result", json.dumps(rec, ensure_ascii=False)[:500], flush=True)
        if a.batch:
            if a.git_sync and (idx % 5 == 0 or idx >= len(todo)):
                git_sync("night-backlinks: batch progress %d/%d" % (idx, len(todo)))
            continue
        if a.git_sync:
            git_sync("night-backlinks: %s %s" % (q["key"], rec.get("status")))
        now2 = datetime.datetime.now(TZ)
        if idx >= len(todo) or now2 >= end:
            break
        # 距离下一次尝试的等待时间，按剩余队列与剩余时间均摊
        rem = len(todo) - idx
        wait = (end - now2).total_seconds() / max(1, rem)
        wait = max(30, min(900, wait))
        target_t = now2 + datetime.timedelta(seconds=wait)
        print("[marathon] sleep %.0fs" % wait, flush=True)
        while datetime.datetime.now(TZ) < target_t and datetime.datetime.now(TZ) < end:
            time.sleep(min(30, max(1, (target_t - datetime.datetime.now(TZ)).total_seconds())))

    night["finished_at"] = now_iso()
    night["summary"] = {
        "attempted": len(attempts),
        "published": sum(1 for x in attempts if x.get("status") == "published"),
        "submitted": sum(1 for x in attempts if x.get("status") == "submitted"),
        "skipped": sum(1 for x in attempts if x.get("status") == "skipped"),
        "failed": sum(1 for x in attempts if x.get("status") == "failed"),
    }
    save_state(a.state, state)
    try:
        with open(LOG_PATH, "w", encoding="utf-8") as f:
            json.dump({"updated_at": now_iso(), "ends_at": a.end, "summary": night["summary"], "attempts": attempts}, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    if a.git_sync:
        git_sync("night-backlinks: finished %s" % night["summary"])
    print("[marathon] finished", json.dumps(night["summary"], ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
