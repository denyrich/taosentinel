#!/usr/bin/env python3
"""Render 4 HackQuest project images (1280x720) from REAL TaoSentinel CLI output."""
import subprocess, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.expanduser("~/workspace/bittensor-devtools")
OUT = os.path.join(ROOT, "media")
W, H = 1280, 720
BG = (9, 14, 26); PANEL = (16, 24, 42); EDGE = (38, 54, 86)
TEXT = (226, 235, 248); MUTED = (148, 168, 196); TEAL = (45, 212, 191)
GREEN = (74, 222, 128); AMBER = (251, 191, 36); RED = (248, 113, 113); BLUE = (96, 165, 250)
FD = "/usr/share/fonts/truetype/dejavu/"
def font(name, size): return ImageFont.truetype(FD + name, size)
SANS_B = lambda s: font("DejaVuSans-Bold.ttf", s)
SANS = lambda s: font("DejaVuSans.ttf", s)
MONO = lambda s: font("DejaVuSansMono.ttf", s)
MONO_B = lambda s: font("DejaVuSansMono-Bold.ttf", s)

def run(*args):
    r = subprocess.run(["python3", "-m", "taosentinel", *args], cwd=ROOT,
                       capture_output=True, text=True)
    return r.stdout.rstrip("\n")

analyze = run("analyze"); alerts = run("alerts")
diff = run("diff", "data/sample_snapshot_prev.json", "data/sample_snapshot.json")

def canvas(kicker):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 6], fill=TEAL)
    d.text((56, 34), kicker, font=MONO_B(19), fill=TEAL)
    d.text((W - 56, 34), "github.com/denyrich/taosentinel", font=MONO(17), fill=MUTED, anchor="ra")
    return img, d

def terminal(d, x, y, w, h, cmd):
    d.rounded_rectangle([x, y, x + w, y + h], 14, fill=PANEL, outline=EDGE, width=2)
    for i, c in enumerate([RED, AMBER, GREEN]):
        d.ellipse([x + 22 + i * 30, y + 18, x + 38 + i * 30, y + 34], fill=c)
    d.text((x + 122, y + 14), "$ " + cmd, font=MONO_B(19), fill=TEXT)
    d.line([x, y + 52, x + w, y + 52], fill=EDGE, width=2)
    return y + 70

def mono_lines(d, x, y, lines, size=21, lh=31, color_fn=None):
    for ln in lines:
        col = color_fn(ln) if color_fn else TEXT
        d.text((x, y), ln, font=MONO(size), fill=col)
        y += lh
    return y

def footer(d, note):
    d.text((56, H - 44), note, font=SANS(17), fill=MUTED)

def sev_color(ln):
    if "[CRITICAL]" in ln: return RED
    if "[WARN" in ln: return AMBER
    if "[INFO" in ln: return BLUE
    return TEXT

# ---- 1) Title + health table ----
img, d = canvas("TAOSENTINEL · BITTENSOR DEVTOOLS")
d.text((56, 66), "TaoSentinel", font=SANS_B(58), fill=TEXT)
d.text((56, 136), "Dashboards show numbers. TaoSentinel tells you when something is wrong.",
       font=SANS(23), fill=MUTED)
y = terminal(d, 56, 188, W - 112, 452, "python3 -m taosentinel analyze")
rows = analyze.split("\n")
mono_lines(d, 84, y, rows[:1], 20, 29, lambda _: TEAL)
mono_lines(d, 84, y + 31, rows[1:], 20, 29)
footer(d, "Explainable health score 0–100 (A–F) · zero dependencies · no wallet, no API key   ·   Sample snapshot data (illustrative)")
img.save(f"{OUT}/01.png")

# ---- 2) Alerts ----
img, d = canvas("TAOSENTINEL · ANOMALY ALERTS")
d.text((56, 66), "Severity-ranked alerts, critical first", font=SANS_B(42), fill=TEXT)
d.text((56, 122), "Deregistration risk · EMA divergence · thin liquidity · validator concentration & exodus",
       font=SANS(22), fill=MUTED)
y = terminal(d, 56, 172, W - 112, 392, "python3 -m taosentinel alerts")
lines = [ln for ln in alerts.split("\n")]
y2 = y + 8
for ln in lines:
    if not ln.strip():
        y2 += 16; continue
    d.text((84, y2), ln, font=MONO(18), fill=sev_color(ln)); y2 += 40
d.text((56, 592), "Exit code 1 on critical alerts — cron/CI can gate on it. Webhook payloads for Slack / Discord / Telegram.",
       font=SANS(21), fill=TEXT)
footer(d, "Real CLI output on the bundled sample snapshot (illustrative values, schema-compatible with indexer exports)")
img.save(f"{OUT}/02.png")

# ---- 3) Snapshot diff ----
img, d = canvas("TAOSENTINEL · SNAPSHOT DIFFING")
d.text((56, 66), "Diff any two snapshots. Get paged on change.", font=SANS_B(42), fill=TEXT)
d.text((56, 122), "PRICE_DROP · EMISSION_DROP · VALIDATOR_EXODUS · NEW_SUBNET · REMOVED_SUBNET",
       font=MONO_B(21), fill=TEAL)
y = terminal(d, 56, 172, W - 112, 300, "python3 -m taosentinel diff prev.json now.json")
y2 = y + 10
for ln in diff.split("\n"):
    if not ln.strip():
        y2 += 16; continue
    d.text((84, y2), ln, font=MONO(20), fill=sev_color(ln)); y2 += 38
bullets = ["Cron it hourly — the monitoring primitive explorers don't give you.",
           "Each change ships a Slack/Discord-compatible webhook payload (--webhook-payload).",
           "Drop in a real taostats/indexer export via --snapshot; no paid API required."]
yy = 508
for b in bullets:
    d.ellipse([60, yy + 9, 72, yy + 21], fill=TEAL)
    d.text((90, yy), b, font=SANS(22), fill=TEXT); yy += 42
footer(d, "Real CLI output diffing the two bundled sample snapshots (illustrative values)")
img.save(f"{OUT}/03.png")

# ---- 4) Architecture ----
img, d = canvas("TAOSENTINEL · HOW IT WORKS")
d.text((56, 66), "Zero-dependency, read-only by design", font=SANS_B(42), fill=TEXT)
d.text((56, 122), "Python 3 standard library only — no pip install, no wallet, no signing, no API key.",
       font=SANS(22), fill=MUTED)

def box(x, y, w, h, title, body, accent):
    d.rounded_rectangle([x, y, x + w, y + h], 14, fill=PANEL, outline=EDGE, width=2)
    d.rectangle([x, y, x + 8, y + h], fill=accent)
    d.text((x + 26, y + 18), title, font=SANS_B(23), fill=TEXT)
    yy = y + 56
    for ln in body:
        d.text((x + 26, yy), ln, font=SANS(19), fill=MUTED); yy += 28

def arrow(x1, y1, x2, y2):
    d.line([x1, y1, x2, y2], fill=TEAL, width=3)
    d.polygon([(x2, y2), (x2 - 12, y2 - 7), (x2 - 12, y2 + 7)], fill=TEAL)

box(56, 186, 350, 208, "Data in (read-only)",
    ["CoinGecko public API", "  live TAO price, no key", "Finney JSON-RPC — head, lock", "  cost, prune target (fallback)", "Snapshot JSON exports"], BLUE)
box(465, 186, 350, 208, "Core engine (tested)",
    ["6-component health score", "  0–100, grade A–F", "Anomaly alerts + DEREG_RISK", "Snapshot diffing", "15 unit tests (unittest)"], TEAL)
box(874, 186, 350, 208, "Alerts out",
    ["Table / JSON / CSV output", "Webhook payload → Slack,", "  Discord, Telegram", "HTML report", "CI exit code 1 on critical"], GREEN)
arrow(412, 284, 459, 284); arrow(821, 284, 868, 284)

box(56, 424, 568, 150, "Score components (explainable)",
    ["Emission share 25 · Pool liquidity 25 · Validators 15", "Price-vs-EMA stability 15 · Miner saturation 10", "Validator-stake decentralisation (HHI) 10"], AMBER)
box(656, 424, 568, 150, "Safety",
    ["No wallet, no keys, no transactions, no paid APIs.", "Sample data is labelled illustrative everywhere.", "Not financial advice."], RED)
footer(d, "Open-source (MIT) · Track 2: Developer Tools & Infrastructure · built during the hackathon window")
img.save(f"{OUT}/04.png")
print("done")
