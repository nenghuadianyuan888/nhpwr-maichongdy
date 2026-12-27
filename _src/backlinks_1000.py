# -*- coding: utf-8 -*-
"""脉冲电源官网外链批量发布器：把已确认免登录的内容平台补到 1000 个已发布页面。

平台（均为已实测可发布、正文含官网链接）：
  - txt.sbs  (HTML, JSON 返回 id)
  - text.is  (Markdown, Django CSRF)
  - rentry.org (Markdown, Django CSRF)
  - txtvv.top (法语 HTML, PHP 表单)

用法：
  python3 _src/backlinks_1000.py --max-new 40
  python3 _src/backlinks_1000.py --max-new 2000     # 达到 1000 published 后自动停止
"""
import argparse
import datetime
import html
import json
import os
import random
import re
import threading
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE_PATH = os.path.join(HERE, "logs", "backlinks_state.json")
RUN_LOG = os.path.join(HERE, "logs", "backlinks_1000_run.log")
TZ = datetime.timezone(datetime.timedelta(hours=8))
SITE = "https://maichongdy.nhpwr.com/"
DOMAIN = "maichongdy.nhpwr.com"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
HEADERS = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"}

APPS_EN = [
    ("Electroplating and Surface Finishing", "/en/applications/plating-surface/"),
    ("Pulse Plating", "/en/applications/plating-surface/"),
    ("Hard Anodizing", "/en/applications/plating-surface/"),
    ("Micro-Arc Oxidation", "/en/applications/plating-surface/"),
    ("Electropolishing", "/en/applications/plating-surface/"),
    ("Plasma Surface Treatment", "/en/applications/plasma-coating/"),
    ("Plasma Cleaning", "/en/applications/plasma-coating/"),
    ("Plasma Etching", "/en/applications/plasma-coating/"),
    ("Magnetron Sputtering", "/en/applications/plasma-coating/"),
    ("Ion Plating", "/en/applications/plasma-coating/"),
    ("Vacuum Coating", "/en/applications/plasma-coating/"),
    ("Electrochemical Machining", "/en/applications/ecm-edm/"),
    ("Electrical Discharge Machining", "/en/applications/ecm-edm/"),
    ("Wire EDM", "/en/applications/ecm-edm/"),
    ("Industrial Wastewater Treatment", "/en/applications/water-environment/"),
    ("Electrocoagulation", "/en/applications/water-environment/"),
    ("Electrochemical Oxidation", "/en/applications/water-environment/"),
    ("Ozone Generation", "/en/applications/water-environment/"),
    ("Electrostatic Precipitator", "/en/applications/water-environment/"),
    ("Battery Formation", "/en/applications/energy-battery/"),
    ("Battery Testing", "/en/applications/energy-battery/"),
    ("Pulsed Magnetic Fields", "/en/applications/laser-research/"),
    ("Laser Drivers", "/en/applications/laser-research/"),
    ("Research Power Supplies", "/en/applications/laser-research/"),
    ("High-Voltage Testing", "/en/products/high-voltage/"),
    ("Nanosecond Pulse Processing", "/en/products/nanosecond/"),
    ("Bipolar Pulse Processing", "/en/products/bipolar/"),
    ("Programmable Pulse Processing", "/en/products/programmable/"),
    ("Modular Pulse Systems", "/en/products/modular/"),
    ("Solid-State Pulse Systems", "/en/products/solid-state/"),
]
ANGLES_EN = [
    "Load-Based Selection", "Voltage and Current Ratings", "Pulse Width and Duty Cycle",
    "Frequency and Rise Time", "Cooling Method Selection", "Arc Protection and Fault Handling",
    "Remote Control and Interface", "Bipolar and Reversal Waveforms", "Modular Cabinet Design",
    "Losses and Efficiency", "Cable and Load Matching", "Parallel and Series Operation",
    "Reliability and Maintenance", "Process Parameter Windows", "System Integration",
    "Output Polarity and Grounding", "Protection Coordination", "Pulse Energy Control",
    "Thermal Design", "Commissioning Checklist",
]
SPECS = [
    ("5 kV / 20 kHz", "5 kV", "20 kHz", "50 A"),
    ("50 kW / 10 kHz", "50 kW", "10 kHz", "200 A"),
    ("100 kV / 1 kHz", "100 kV", "1 kHz", "20 A"),
    ("10 kW / 100 kHz", "10 kW", "100 kHz", "100 A"),
    ("1 MW / 500 Hz", "1 MW", "500 Hz", "2000 A"),
    ("20 kW / 50 kHz", "20 kW", "50 kHz", "150 A"),
    ("30 kV / 5 kHz", "30 kV", "5 kHz", "80 A"),
    ("200 kW / 2 kHz", "200 kW", "2 kHz", "500 A"),
]
P1_EN = [
    "{app} systems use pulse power to control energy delivery at the load. This note focuses on {angle} for a typical {spec} process window and explains which data engineers should collect before requesting a configuration.",
    "When specifying a pulse power supply for {app}, {angle} often decides whether the process is repeatable. A {spec} rating is only meaningful when voltage, current, pulse width, frequency and load impedance are defined together.",
    "The power supply, output cable and load should be treated as one system in {app}. This article covers {angle} and shows how a {spec} operating point affects waveform quality and protection settings.",
    "For {app}, engineers should begin with the load rather than a generic power rating. The points below address {angle} and the practical checks for a {spec} pulse power supply.",
    "Pulse waveforms in {app} are shaped by the source, cable and electrode or coil together. The following checklist covers {angle} at a representative {spec} operating point.",
]
P2_EN = [
    "Define the required peak voltage, average and peak current, pulse width, repetition rate, duty cycle and waveform before comparing models. For {app}, also confirm output polarity, grounding, cooling method, ambient conditions and available control signals.",
    "A useful review checklist includes load impedance, cable capacitance, duty cycle, thermal margin, arc handling and remote interface requirements. Record these values for {app} so the {spec} configuration can be verified against the real load.",
    "Selection should consider voltage and current margins, frequency range, rise time, efficiency and maintenance access. In {app}, the final check is whether the supply can hold the required pulse shape at the end of the cable and at the electrode or coil.",
    "Start with process data: voltage window, current demand, pulse timing, frequency, cooling and protection limits. Then confirm how the supply will be integrated into the {app} equipment and what records are needed for commissioning and service.",
    "Before shipment, agree on the acceptance test: no-load voltage, rated current, pulse shape at the load, protection trip points and interface signals. These checks reduce surprises during installation and production ramp-up in {app}.",
]
ANCHORS_EN = [
    "Nenghua Pulse Power Supply", "Nenghua pulse power supplies",
    "pulse power supply selection notes", "Nenghua high-voltage pulse power supplies",
]

APPS_FR = [
    ("l’électroplastie et le traitement de surface", "/en/applications/plating-surface/"),
    ("l’électrodéposition pulsée", "/en/applications/plating-surface/"),
    ("l’anodisation dure", "/en/applications/plating-surface/"),
    ("l’oxydation micro-arc", "/en/applications/plating-surface/"),
    ("le polissage électrolytique", "/en/applications/plating-surface/"),
    ("le traitement de surface par plasma", "/en/applications/plasma-coating/"),
    ("le nettoyage plasma", "/en/applications/plasma-coating/"),
    ("la gravure plasma", "/en/applications/plasma-coating/"),
    ("la pulvérisation magnétron", "/en/applications/plasma-coating/"),
    ("le placage ionique", "/en/applications/plasma-coating/"),
    ("le revêtement sous vide", "/en/applications/plasma-coating/"),
    ("l’usinage électrochimique", "/en/applications/ecm-edm/"),
    ("l’usinage par électroérosion", "/en/applications/ecm-edm/"),
    ("le fil EDM", "/en/applications/ecm-edm/"),
    ("le traitement des eaux industrielles", "/en/applications/water-environment/"),
    ("l’électrocoagulation", "/en/applications/water-environment/"),
    ("l’oxydation électrochimique", "/en/applications/water-environment/"),
    ("la génération d’ozone", "/en/applications/water-environment/"),
    ("le préfiltre électrostatique", "/en/applications/water-environment/"),
    ("la formation de batteries", "/en/applications/energy-battery/"),
    ("le test de batteries", "/en/applications/energy-battery/"),
    ("les champs magnétiques pulsés", "/en/applications/laser-research/"),
    ("les alimentations laser", "/en/applications/laser-research/"),
    ("les alimentations de recherche", "/en/applications/laser-research/"),
    ("les essais haute tension", "/en/products/high-voltage/"),
    ("le traitement par impulsions nanoseconde", "/en/products/nanosecond/"),
    ("le traitement par impulsions bipolaires", "/en/products/bipolar/"),
    ("le traitement par impulsions programmables", "/en/products/programmable/"),
    ("les systèmes d’impulsions modulaires", "/en/products/modular/"),
    ("les systèmes à impulsions à semi-conducteurs", "/en/products/solid-state/"),
]
ANGLES_FR = [
    "le choix fondé sur la charge", "la tension et le courant", "la largeur d’impulsion et le rapport cyclique",
    "la fréquence et le temps de montée", "le refroidissement", "la protection contre les arcs",
    "la commande et l’interface", "les formes d’onde bipolaires", "la conception modulaire",
    "le rendement et les pertes", "l’adaptation câble-charge", "la mise en parallèle et en série",
    "la fiabilité et la maintenance", "les fenêtres de paramètres", "l’intégration système",
    "la polarité et la mise à la terre",
]
P1_FR = [
    "Les équipements de {app} utilisent des impulsions pour maîtriser l’énergie délivrée à la charge. Cette note traite de {angle} pour un point de fonctionnement typique de {spec} et présente les données à relever avant de demander une configuration.",
    "Pour {app}, {angle} détermine souvent la répétabilité du procédé. Une valeur de {spec} n’a de sens que si la tension, le courant, la largeur d’impulsion, la fréquence et l’impédance de charge sont définis ensemble.",
    "L’alimentation, le câble de sortie et la charge doivent être étudiés comme un seul système dans {app}. Cet article aborde {angle} et montre comment un point de fonctionnement de {spec} influence la qualité de l’onde et les réglages de protection.",
    "Dans {app}, il faut partir de la charge plutôt que d’une puissance nominale générique. Les points ci-dessous concernent {angle} et les vérifications pratiques d’une alimentation à impulsions de {spec}.",
]
P2_FR = [
    "Définissez la tension crête, le courant moyen et crête, la largeur d’impulsion, la fréquence, le rapport cyclique et la forme d’onde avant de comparer les modèles. Pour {app}, précisez aussi la polarité, la mise à la terre, le refroidissement et les signaux de commande.",
    "La liste de contrôle comprend l’impédance de charge, la capacité du câble, le rapport cyclique, la marge thermique, la protection contre les arcs et l’interface de commande. Ces valeurs permettent de vérifier la configuration {spec} sur la charge réelle.",
    "Le choix doit tenir compte des marges de tension et de courant, de la plage de fréquence, du temps de montée, du rendement et de l’accès à la maintenance. Dans {app}, vérifiez aussi que l’onde est conservée en bout de câble et sur l’électrode ou la bobine.",
    "Partez des données du procédé : plage de tension, courant demandé, cadence, fréquence, refroidissement et limites de protection. Vérifiez ensuite l’intégration de l’alimentation dans l’équipement {app} et les essais de réception nécessaires.",
]
ANCHORS_FR = [
    "Nenghua Pulse Power Supply", "alimentations à impulsions Nenghua",
    "notes de sélection des alimentations à impulsions", "alimentations haute tension Nenghua",
]


def now_iso():
    return datetime.datetime.now(TZ).isoformat(timespec="seconds")


def log(msg):
    line = "[%s] %s" % (now_iso(), msg)
    print(line, flush=True)
    try:
        os.makedirs(os.path.dirname(RUN_LOG), exist_ok=True)
        with open(RUN_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def load_state():
    with open(STATE_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_state(state):
    state["updated_at"] = now_iso()
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE_PATH)


def published_count(state):
    return sum(1 for v in state.get("targets", {}).values() if v.get("status") == "published")


def pick_combo(items_count, angles_count, specs_count, n, multiplier=37):
    total = items_count * angles_count * specs_count
    idx = (n * multiplier + 13) % total
    spec_i = idx // (items_count * angles_count)
    rem = idx % (items_count * angles_count)
    angle_i = rem // items_count
    item_i = rem % items_count
    return item_i, angle_i, spec_i


def make_en(n, template_idx=None):
    app_i, angle_i, spec_i = pick_combo(len(APPS_EN), len(ANGLES_EN), len(SPECS), n, 37)
    app, app_path = APPS_EN[app_i]
    angle = ANGLES_EN[angle_i]
    spec, v, freq, cur = SPECS[spec_i]
    t = template_idx if template_idx is not None else (n % len(P1_EN))
    p1 = P1_EN[t].format(app=app, angle=angle.lower(), spec=spec)
    p2 = P2_EN[(n // 3 + n) % len(P2_EN)].format(app=app, angle=angle.lower(), spec=spec, v=v, freq=freq, cur=cur)
    anchor = ANCHORS_EN[n % len(ANCHORS_EN)]
    deep = "https://maichongdy.nhpwr.com" + app_path
    title = "%s Pulse Power Supply: %s (%s)" % (app, angle, spec)
    if n >= 3600:
        title += " Note %d" % (n + 1)
    company = (
        "Jinan Nenghua Electromechanical Equipment Co., Ltd. designs and manufactures high-voltage, "
        "high-power, high-frequency, nanosecond, bipolar and programmable pulse power supplies from "
        "1 kW to 1 MW and 1 kV to 150 kV. "
    )
    html_body = (
        "<p>%s</p><p>%s</p><p>%s More application notes: "
        "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">%s</a>. "
        "Official website: <a href=\"%s\" target=\"_blank\" rel=\"noopener\">Nenghua Pulse Power Supply</a>.</p>"
        % (html.escape(p1), html.escape(p2), html.escape(company), deep, html.escape(anchor), SITE)
    )
    md_body = "# %s\n\n%s\n\n%s\n\n%s\n\nApplication page: [%s](%s)\n\nOfficial website: [Nenghua Pulse Power Supply](%s)\n" % (
        title, p1, p2, company, anchor, deep, SITE)
    return title, html_body, md_body


def make_fr(n):
    app_i, angle_i, spec_i = pick_combo(len(APPS_FR), len(ANGLES_FR), len(SPECS), n, 31)
    app, app_path = APPS_FR[app_i]
    angle = ANGLES_FR[angle_i]
    spec, v, freq, cur = SPECS[spec_i]
    p1 = P1_FR[n % len(P1_FR)].format(app=app, angle=angle, spec=spec)
    p2 = P2_FR[(n // 2 + n) % len(P2_FR)].format(app=app, angle=angle, spec=spec, v=v, freq=freq, cur=cur)
    anchor = ANCHORS_FR[n % len(ANCHORS_FR)]
    deep = "https://maichongdy.nhpwr.com" + app_path
    title = "Alimentation à impulsions pour %s : %s (%s)" % (app, angle, spec)
    if n >= 4320:
        title += " note %d" % (n + 1)
    company = (
        "Jinan Nenghua Electromechanical Equipment Co., Ltd. fabrique des alimentations à impulsions "
        "haute tension, haute puissance, haute fréquence, nanoseconde, bipolaires et programmables de "
        "1 kW à 1 MW et de 1 kV à 150 kV. "
    )
    html_body = (
        "<p>%s</p><p>%s</p><p>%s Notes techniques : "
        "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">%s</a>. Site officiel : "
        "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">Nenghua Pulse Power Supply</a>.</p>"
        % (html.escape(p1), html.escape(p2), html.escape(company), deep, html.escape(anchor), SITE)
    )
    return title, html_body


def verify(url, timeout=20):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        return r.status_code == 200 and DOMAIN in r.text
    except Exception:
        return False


def publish_txtsbs(session, n):
    title, html_body, _ = make_en(n)
    r = session.post(
        "https://txt.sbs/publish.php",
        data={
            "title": title, "content": html_body, "author": "Nenghua Pulse Power",
            "show_date": "true", "abstract": title[:180], "ajax": "1", "show_serp": "true",
            "name": "", "email": "",
        },
        headers={"User-Agent": UA, "Referer": "https://txt.sbs/", "Origin": "https://txt.sbs"},
        timeout=25,
    )
    if r.status_code != 200:
        raise RuntimeError("txt.sbs HTTP %s %s" % (r.status_code, r.text[:120]))
    data = r.json()
    pid = data.get("id")
    if not pid:
        raise RuntimeError("txt.sbs no id: %s" % r.text[:120])
    url = "https://txt.sbs/" + str(pid)
    if not verify(url):
        raise RuntimeError("txt.sbs verification failed: " + url)
    return title, url


def django_token(session, url):
    r = session.get(url, headers=HEADERS, timeout=20)
    if r.status_code != 200:
        raise RuntimeError("GET %s HTTP %s" % (url, r.status_code))
    soup = BeautifulSoup(r.text, "html.parser")
    el = soup.find("input", {"name": "csrfmiddlewaretoken"})
    if not el or not el.get("value"):
        raise RuntimeError("no csrf token on %s" % url)
    return el["value"]


def publish_textis(session, n):
    title, _, md_body = make_en(n)
    token = django_token(session, "https://text.is/")
    r = session.post(
        "https://text.is/",
        data={"csrfmiddlewaretoken": token, "text": md_body, "edit_code": "", "url": ""},
        headers={"User-Agent": UA, "Referer": "https://text.is/"},
        timeout=25,
        allow_redirects=True,
    )
    if r.status_code != 200 or r.url.rstrip("/") == "https://text.is":
        raise RuntimeError("text.is failed HTTP %s url=%s" % (r.status_code, r.url))
    url = r.url.split("?")[0]
    if not verify(url):
        raise RuntimeError("text.is verification failed: " + url)
    return title, url


def publish_rentry(session, n, token_cache):
    title, _, md_body = make_en(n + 700)
    for attempt in range(2):
        token = token_cache.get("token")
        if not token or attempt:
            token = django_token(session, "https://rentry.org/")
            token_cache["token"] = token
        r = session.post(
            "https://rentry.org/",
            data={"csrfmiddlewaretoken": token, "text": md_body, "metadata": "", "edit_code": "", "url": ""},
            headers={"User-Agent": UA, "Referer": "https://rentry.org/"},
            timeout=25,
            allow_redirects=True,
        )
        if r.status_code == 403:
            token_cache["token"] = None
            continue
        if r.status_code != 200 or r.url.rstrip("/") == "https://rentry.org":
            raise RuntimeError("rentry failed HTTP %s url=%s" % (r.status_code, r.url))
        url = r.url.split("?")[0]
        if not verify(url):
            raise RuntimeError("rentry verification failed: " + url)
        return title, url
    raise RuntimeError("rentry CSRF 403 repeated")


def publish_txtvv(session, n):
    title, html_body = make_fr(n)
    r = session.post(
        "https://txtvv.top/save.php",
        data={"title": title, "author": "Nenghua Pulse Power", "content": html_body},
        headers={"User-Agent": UA, "Referer": "https://txtvv.top/", "Origin": "https://txtvv.top"},
        timeout=25,
        allow_redirects=True,
    )
    if r.status_code != 200:
        raise RuntimeError("txtvv HTTP %s" % r.status_code)
    url = r.url.split("?")[0]
    if "txtvv.top/" not in url or url.rstrip("/") == "https://txtvv.top":
        raise RuntimeError("txtvv bad url: " + r.url)
    if not verify(url):
        raise RuntimeError("txtvv verification failed: " + url)
    return title, url


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=1000)
    ap.add_argument("--max-new", type=int, default=5000)
    ap.add_argument("--daily-quota", type=int, default=0, help="每日限额模式：以当前 published 数为基线再发 N 个后停止")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--delay", type=float, default=0.05)
    ap.add_argument("--platforms", default="txtsbs,textis,rentry,txtvv")
    a = ap.parse_args()

    state = load_state()
    targets = state.setdefault("targets", {})
    bulk = state.setdefault("bulk1000", {})
    seq = bulk.setdefault("seq", {})
    bulk.setdefault("started_at", now_iso())
    platforms = [x.strip() for x in a.platforms.split(",") if x.strip()]
    start_pub = published_count(state)
    if a.daily_quota > 0:
        a.target = start_pub + a.daily_quota
        a.max_new = a.daily_quota
    bulk["target"] = a.target
    if a.dry_run:
        print(json.dumps({
            "dry_run": True, "published": start_pub, "target": a.target,
            "platforms": platforms, "seq": {p: seq.get(p, 0) for p in platforms},
        }, ensure_ascii=False, indent=2))
        return 0
    lock = threading.Lock()
    stop = threading.Event()
    shared = {"in_flight": 0, "disabled": set()}
    log("START published=%d target=%d platforms=%s" % (start_pub, a.target, platforms))

    def worker(p):
        session = requests.Session()
        session.headers.update(HEADERS)
        token_cache = {}
        fails = 0
        while not stop.is_set():
            with lock:
                pub = published_count(state)
                if pub >= a.target or (pub - start_pub) + shared["in_flight"] >= a.max_new:
                    stop.set()
                    return
                if pub + shared["in_flight"] >= a.target:
                    # 有在途请求即将补满目标，等待其结束
                    time.sleep(0.15)
                    continue
                shared["in_flight"] += 1
                n = int(seq.get(p, 0))
            title = url = None
            err = None
            try:
                if p == "txtsbs":
                    title, url = publish_txtsbs(session, n)
                elif p == "textis":
                    title, url = publish_textis(session, n)
                elif p == "rentry":
                    title, url = publish_rentry(session, n, token_cache)
                elif p == "txtvv":
                    title, url = publish_txtvv(session, n)
                else:
                    raise RuntimeError("unknown platform " + p)
            except Exception as e:
                err = str(e)[:220]
            with lock:
                shared["in_flight"] -= 1
                seq[p] = n + 1
                if err is None:
                    if published_count(state) >= a.target:
                        log("SKIP-OVER %s #%d target already reached url=%s" % (p, n + 1, url))
                    else:
                        key = "bulk1000_%s_%05d" % (p, n + 1)
                        targets[key] = {
                            "name": "Bulk1000 %s #%d" % (p, n + 1),
                            "target": {"txtsbs": "https://txt.sbs/", "textis": "https://text.is/",
                                       "rentry": "https://rentry.org/", "txtvv": "https://txtvv.top/"}[p],
                            "status": "published", "url": url, "http": 200,
                            "detail": "批量发布第 %d 篇，标题：%s" % (n + 1, title),
                            "at": now_iso(),
                        }
                        fails = 0
                        bulk["updated_at"] = now_iso()
                        bulk["published_total"] = published_count(state)
                        bulk["disabled"] = sorted(shared["disabled"])
                        save_state(state)
                        log("OK %s #%d total_published=%d url=%s" % (p, n + 1, published_count(state), url))
                        if published_count(state) >= a.target:
                            stop.set()
                else:
                    fails += 1
                    bulk["updated_at"] = now_iso()
                    bulk["published_total"] = published_count(state)
                    save_state(state)
                    log("FAIL %s #%d (%d) %s" % (p, n + 1, fails, err))
                    if fails >= 6:
                        shared["disabled"].add(p)
                        bulk["disabled"] = sorted(shared["disabled"])
                        save_state(state)
                        log("DISABLE %s after %d consecutive failures" % (p, fails))
                        return
            if a.delay and not stop.is_set():
                time.sleep(a.delay)

    threads = []
    for p in platforms:
        t = threading.Thread(target=worker, args=(p,), name="bulk-" + p, daemon=True)
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    with lock:
        bulk["updated_at"] = now_iso()
        bulk["published_total"] = published_count(state)
        bulk["last_added"] = published_count(state) - start_pub
        bulk["disabled"] = sorted(shared["disabled"])
        bulk["finished_at"] = now_iso()
        save_state(state)
        final = published_count(state)
    log("DONE added=%d published=%d target=%d disabled=%s" % (final - start_pub, final, a.target, sorted(shared["disabled"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
