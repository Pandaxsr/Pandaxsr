"""Panda / yesil temali GitHub profil README uretici.

Calistir:  python scripts/build.py
Cikti:     assets/*.svg (acik + koyu tema) ve README.md

Istege bagli: GITHUB_TOKEN ortam degiskeni API limitini yukseltir.
Istege bagli: fonts/JetBrainsMono-Bold.woff2 varsa SVG'lere gomulur.
"""
import base64
import hashlib
import datetime as dt
import html
import json
import os
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

# ---------------------------------------------------------------- ayarlar
CONFIG = {
    "user": "Pandaxsr",
    "display": "PANDAXSR",
    "role": "Discord Bot Developer",
    "stack_line": "JavaScript / Node.js / discord.js v14",
    "log": [  # (mesaj, sag etiket)
        ("Ben Pandaxsr. Kısaca Panda diyebilirsin.", "(HEAD -> panda)"),
        ("NoteMyTree projemi geliştiriyorum.", "notemytree.com"),
        ("MicBoard projemi geliştiriyorum.", "micboard.org"),
        ("Discord toplulukları için botlar yazıyorum.", "discord.js"),
        ("FiveM sunucuları için Discord botları geliştirdim.", "FiveM"),
        ("Bambu yerim, kod yazarım, tekrar ederim.", "bamboo.js"),
    ],
    # (etiket, kisaltma, renk)
    "stack": [
        ("JavaScript", "JS", "#f7df1e"),
        ("TypeScript", "TS", "#3178c6"),
        ("Node.js", "NO", "#5fa04e"),
        ("discord.js", "DJ", "#5865f2"),
        ("Express", "EX", "#9aa4ad"),
        ("MongoDB", "MG", "#47a248"),
        ("HTML5", "H5", "#e34f26"),
        ("CSS3", "C3", "#663399"),
        ("Git", "GT", "#f05032"),
    ],
    # (repo, aciklama, etiketler, dil - GitHub dili bos ise bu yazilir)
    # ornek: ("Repo-Adi", "Kisa aciklama.", "Etiket / Etiket", "JavaScript")
    "repos": [],
    # (etiket, url, ikon)
    "nav": [
        ("GitHub", "https://github.com/Pandaxsr", "gh"),
        ("Projeler", "https://github.com/Pandaxsr?tab=repositories", "repo"),
        ("Yıldızlar", "https://github.com/Pandaxsr?tab=stars", "star"),
        ("Takipçiler", "https://github.com/Pandaxsr?tab=followers", "users"),
    ],
}

THEMES = {
    "dark": dict(bg="#0d1117", line="#21262d", dim="#1b222a", dim2="#232c35", text="#e6edf3",
                 muted="#8b949e", g1="#0e4429", g2="#006d32", g3="#26a641", g4="#39d353",
                 accent="#3fb950", panda_w="#e6edf3", panda_b="#050709", panda_bg="#161c23",
                 shades="#000000", gold="#e3b341", gold_d="#9e6a03"),
    "light": dict(bg="#ffffff", line="#d8dee4", dim="#eef1f4", dim2="#e3e8ec", text="#1f2328",
                  muted="#59636e", g1="#aceebb", g2="#4ac26b", g3="#2da44e", g4="#116329",
                  accent="#1a7f37", panda_w="#ffffff", panda_b="#1f2328", panda_bg="#d7ecdc",
                  shades="#0d1117", gold="#d4a72c", gold_d="#9a6700"),
}

# Beyaz arka plan istenmedi: GitHub acik modda da koyu kartlar gosterilir.
# Acik tema icin eski "light" paletini geri koymak istersen bu satiri sil.
THEMES["light"] = THEMES["dark"]

W = 1280
TS = 1.2  # yazi boyutu carpani
PAD = 36

# ---------------------------------------------------------------- veri
def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "profile-readme-builder"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    cache = ROOT / ".cache" / (hashlib.sha1(url.encode()).hexdigest() + ".json")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode())
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(json.dumps(data), encoding="utf8")
        return data
    except Exception as e:  # ag hatasinda onbellege dus
        print("uyari:", url, e)
        return json.loads(cache.read_text(encoding="utf8")) if cache.exists() else None


def fetch_contributions(user):
    req = urllib.request.Request(f"https://github.com/users/{user}/contributions",
                                 headers={"User-Agent": "profile-readme-builder"})
    with urllib.request.urlopen(req, timeout=30) as r:
        page = r.read().decode()
    cells = re.findall(r'data-date="(\d{4}-\d\d-\d\d)" id="(contribution-day-component-\d+-\d+)" data-level="(\d)"', page)
    tips = dict(re.findall(r'<tool-tip[^>]*for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]*)</tool-tip>', page))
    days = []
    for date, cid, level in cells:
        m = re.match(r"(\d+) contribution", tips.get(cid, ""))
        days.append((dt.date.fromisoformat(date), int(level), int(m.group(1)) if m else 0))
    days.sort()
    return days


def scrape_repos(user):
    """API limiti dolunca profil sayfasindan repo listesini okur (sayfa basina 30)."""
    repos, page = [], 1
    while True:
        req = urllib.request.Request(f"https://github.com/{user}?tab=repositories&page={page}",
                                     headers={"User-Agent": "profile-readme-builder"})
        with urllib.request.urlopen(req, timeout=30) as r:
            doc = r.read().decode()
        blocks = doc.split('itemprop="name codeRepository"')[1:]
        for blk in blocks:
            name = re.search(r">\s*([^<\s]+)\s*</a>", blk).group(1)
            lang = re.search(r'itemprop="programmingLanguage">([^<]+)<', blk)
            star = re.search(r'/stargazers"[^>]*>\s*<svg.*?</svg>\s*([\d,]+)\s*</a>', blk, re.S)
            repos.append({"name": name, "fork": "Forked from" in blk,
                          "language": lang.group(1) if lang else None,
                          "stargazers_count": int(star.group(1).replace(",", "")) if star else 0,
                          "languages_url": None})
        if len(blocks) < 30:
            return repos
        page += 1


def gather():
    u = CONFIG["user"]
    repos = api(f"https://api.github.com/users/{u}/repos?per_page=100")
    scraped = not repos
    if scraped:
        print("bilgi: repo listesi profil sayfasindan okunuyor")
        repos = scrape_repos(u)
    own = [r for r in repos if not r["fork"] and r["name"].lower() != u.lower()]
    langs = {}
    for r in own:
        data = api(r["languages_url"]) if r["languages_url"] else None
        if not data and r["language"]:  # bayt verisi yoksa ana dili say
            data = {r["language"]: 1}
        for k, v in (data or {}).items():
            langs[k] = langs.get(k, 0) + v
    count = lambda q: (api(f"https://api.github.com/search/{q}") or {}).get("total_count", 0)
    stats = {
        "Commits": count(f"commits?q=author:{u}"),
        "PRs": count(f"issues?q=author:{u}+type:pr"),
        "Issues": count(f"issues?q=author:{u}+type:issue"),
        "Stars": sum(r["stargazers_count"] for r in own),
        "Repos": len(own),
    }
    # Profil sayfasi yildiz sayisini her zaman gostermiyor: son dogru degeri sakla/kullan
    last = ROOT / ".cache" / "last_stats.json"
    if scraped and last.exists():
        prev = json.loads(last.read_text(encoding="utf8"))
        stats["Stars"] = max(stats["Stars"], prev.get("Stars", 0))
    if stats["Stars"] or not scraped:
        last.parent.mkdir(exist_ok=True)
        last.write_text(json.dumps(stats), encoding="utf8")
    repo_lang = {r["name"]: r["language"] for r in repos}
    try:
        days = fetch_contributions(u)
    except Exception as e:
        print("uyari: katkilar alinamadi", e)
        days = []
    return stats, langs, repo_lang, days


# ---------------------------------------------------------------- svg yardimcilari
def esc(s):
    return html.escape(str(s), quote=True)


def font_face():
    f = ROOT / "fonts" / "JetBrainsMono-Bold.woff2"
    if f.exists():
        b = base64.b64encode(f.read_bytes()).decode()
        return f"@font-face{{font-family:JB;font-weight:700;src:url(data:font/woff2;base64,{b}) format('woff2')}}"
    return ""


def style(t):
    return f"""<style>{font_face()}
text{{font-family:JB,'JetBrains Mono',Consolas,'DejaVu Sans Mono','Courier New',monospace;font-weight:700;fill:{t['text']}}}
.m{{fill:{t['muted']}}}.a{{fill:{t['accent']}}}
.in{{transform-box:fill-box;transform-origin:center;animation:pop .7s cubic-bezier(.2,.9,.3,1.3) both}}
@keyframes pop{{0%{{opacity:0;transform:translateY(8px) scale(.6)}}100%{{opacity:1;transform:none}}}}
.fd{{animation:fd .9s ease-out both}}@keyframes fd{{0%{{opacity:0}}100%{{opacity:1}}}}
.grow{{transform-box:fill-box;transform-origin:bottom;animation:grow .9s cubic-bezier(.2,.9,.3,1) both}}
@keyframes grow{{0%{{transform:scaleY(0)}}100%{{transform:none}}}}
.shine{{animation:shine 3.2s infinite}}@keyframes shine{{0%,70%,100%{{opacity:1}}78%{{opacity:.15}}86%{{opacity:1}}}}
.glint{{animation:glint 2.4s ease-in-out infinite}}@keyframes glint{{0%,100%{{opacity:1}}50%{{opacity:.7}}}}
.pick{{transform-box:fill-box;transform-origin:left bottom;animation:pick 2.8s ease-in-out infinite}}
@keyframes pick{{0%,100%{{transform:rotate(0)}}50%{{transform:rotate(-7deg)}}}}
.cur{{animation:cur 1.1s steps(1) infinite}}@keyframes cur{{50%{{opacity:0}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"""


def svg(w, h, title, t, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f"<title>{esc(title)}</title>{style(t)}<rect width='{w}' height='{h}' fill='{t['bg']}'/>{body}</svg>")


def txt(x, y, s, size=20, cls="", anchor="start", extra=""):
    size = round(size * TS, 1)
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}"{c}{extra}>{esc(s)}</text>'


def cell(x, y, s, fill, rx=None):
    rx = s * 0.22 if rx is None else rx
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{s:.2f}" height="{s:.2f}" rx="{rx:.2f}" fill="{fill}"/>'


def heading(y, label, right, t, x0=PAD, x1=W - PAD):
    icon = "".join(cell(x0 + dx * 7, y - 18 + dy * 7, 5.5, t["accent"] if (dx + dy) % 2 == 0 else t["g2"], 1)
                   for dx in range(2) for dy in range(2))
    return icon + txt(x0 + 22, y, label, 24) + txt(x1, y, right, 15, "m", "end", ' letter-spacing="1.5"')


def hline(y, t, x0=PAD, x1=W - PAD):
    return f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="1.5" fill="{t["line"]}"/>'


# ---------------------------------------------------------------- panda piksel sanati
PANDA = """
................................
....BBBB..............BBBB......
...BBBBBB..CCCCCCCCC..BBBBBB....
...BBBBBBCCCCCLLLCCCCCBBBBBB....
...BBBBBCCCCCCLCLCCCCCCBBBBB....
....BBBCCCCCCCLLLCCCCCCCBBB.....
.....BCCCCCCCCLCCCCCCCCCCB......
DDDDDDDDDDDDDDDDDDDDDDDDDDD.....
.....WWWWWWWWWWWWWWWWWWWWWW.....
....WWWWWWWWWWWWWWWWWWWWWWWW....
...WWKKKKKKKKKWWWWKKKKKKKKKWW...
...WKKKKKKKKKKKKKKKKKKKKKKKKW...
...WKKRRKKKKKKKWWKKRRKKKKKKKW...
...WKKKRKKKKKKKWWKKKRKKKKKKKW...
...WWKKKKKKKKKWWWWKKKKKKKKKWW...
...WWWBBKKKKBBWWWWBBKKKKBBWWW...
...WWWWBBBBBBWWWWWWBBBBBBWWWW...
....WWWWWWWWWWBBBBWWWWWWWWWW....
....WWWWWWWWWWWBBWWWWWWWWWWW....
.....WWWWWWWWWWBBWWWWWWWWWW.....
.....WWWWWWWBWWWWWWWWWWWWWW.....
.....WWWWWWWWBBBBBBBWWWWWWW.....
......WWWWWWWWWWWWWWWWWWWW......
.......WWWWWWWWWWWWWWWWWW.......
.........WWWWWWWWWWWWWW.........
....HHHHHYHHHHHHHHHHHHYHHHHH....
...HHHHhhhYhhhhhhhhhhYhhhHHHH...
..HHHHhhhhhYhhhhhhhhYhhhhhHHHH..
..HHHhhhhhhhYYhhhhYYhhhhhhhHHH..
.HHHHhhhhhhhhhYYYYhhhhhhhhhHHHH.
.HHHhhhhhhhhhyYYYYyhhhhhhhhhHHH.
.HHHhhhhhhhhhhyYYyhhhhhhhhhhHHH.
"""
# kurdan bambu: (sutun, satir) -> agizin sag kosesinden disari
TOOTHPICK = [(20, 21), (21, 21), (22, 20), (23, 20), (24, 19), (25, 19), (26, 18), (27, 18), (28, 17)]


def panda(x0, y0, pitch, t):
    rows = PANDA.strip("\n").split("\n")
    cols = max(len(r) for r in rows)
    grid = [list(r.ljust(cols, ".")) for r in rows]
    for i, (c, r) in enumerate(TOOTHPICK):
        grid[r][c] = "G" if i % 3 == 2 else "T"
    s = pitch * 0.86
    colors = {"W": t["panda_w"], "B": t["panda_b"], "K": t["shades"], "R": t["g4"],
              "C": t["g3"], "D": t["g1"], "L": t["g4"], "H": t["g1"], "h": t["g2"],
              "Y": t["gold"], "y": t["gold_d"], "T": t["g4"], "G": t["g3"]}
    base, shine, chain, pick = [], [], [], []
    for j, r in enumerate(grid):
        for i, ch in enumerate(r):
            x, y = x0 + i * pitch, y0 + j * pitch
            base.append(cell(x, y, s, t["panda_bg"]))
            if ch not in colors:
                continue
            c = cell(x, y, s, colors[ch])
            if ch == "R":
                shine.append(c)
            elif ch in "Yy":
                chain.append(c)
            elif ch in "TG":
                pick.append(c)
            else:
                base.append(f'<g class="in" style="animation-delay:{0.05 + j * 0.02:.3f}s">{c}</g>')
    return ("".join(base) + f'<g class="shine">{"".join(shine)}</g>'
            + f'<g class="glint">{"".join(chain)}</g>'
            + f'<g class="pick">{"".join(pick)}</g>'), cols * pitch, len(rows) * pitch


# ---------------------------------------------------------------- nokta matris yazi
FONT = {
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "X": ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
}


def dotname(word, x0, y0, pitch, t):
    out = []
    cols = len(word) * 6 - 1
    for row in range(7):
        for c in range(cols):
            li, lc = divmod(c, 6)
            on = lc < 5 and FONT[word[li]][row][lc] == "1"
            x, y = x0 + c * pitch, y0 + row * pitch
            if on:
                d = 0.25 + c * 0.018 + row * 0.01
                out.append(f'<g class="in" style="animation-delay:{d:.3f}s">{cell(x, y, pitch * 0.84, t["accent"])}</g>')
            else:
                out.append(cell(x, y, pitch * 0.84, t["dim"]))
    return "".join(out)



# ---------------------------------------------------------------- teknoloji piksel ikonlari (10x10)
TECH_ICONS = {
    "JavaScript": ("#f7df1e", "#111111", [
        "##########", "##########", "##########", "####w#www#", "####w#w###",
        "####w#www#", "#w##w###w#", "#wwww#www#", "##########", "##########"]),
    "TypeScript": ("#3178c6", "#ffffff", [
        "##########", "##########", "##########", "#www##www#", "##w###w###",
        "##w###www#", "##w#####w#", "##w###www#", "##########", "##########"]),
    "Node.js": ("#5fa04e", "#9fe870", [
        "....##....", "..##..##..", ".#......#.", "#..w.ww..#", "#..ww..w.#",
        "#..w...w.#", "#..w...w.#", ".#......#.", "..##..##..", "....##...."]),
    "discord.js": ("#5865f2", "#ffffff", [
        "..........", "..##..##..", ".########.", "##########", "##ww##ww##",
        "##ww##ww##", "##########", "###w##w###", ".##.ww.##.", "..#....#.."]),
    "Express": ("TEXT", "TEXT", [
        "..........", "..........", "..........", ".###.#...#", "#...#.#.#.",
        "#####..#..", "#.....#.#.", ".###.#...#", "..........", ".........."]),
    "MongoDB": ("#47a248", "#c9e7b5", [
        ".....#....", "....###...", "...#####..", "...##w##..", "..###w###.",
        "..###w###.", "...##w##..", "....#w#...", ".....w....", ".....w...."]),
    "HTML5": ("#e34f26", "#ffffff", [
        "##########", "##########", "##wwwwww##", "##w#######", "##wwwwww##",
        "#######w##", ".#wwwwww#.", ".########.", "..######..", "....##...."]),
    "CSS3": ("#8250df", "#ffffff", [
        "##########", "##########", "##wwwwww##", "#######w##", "###wwwww##",
        "#######w##", ".#wwwwww#.", ".########.", "..######..", "....##...."]),
    "Git": ("#f05032", "#ffffff", [
        "....##....", "...####...", "..#w#####.", ".###w####.", "####ww####",
        "####w#w###", ".###w##w#.", "..##w###..", "...####...", "....##...."]),
}


def tech_icon(label, x0, y0, p, t):
    main, acc, rows = TECH_ICONS.get(label, ("#888888", "#ffffff", ["#" * 10] * 10))
    main = t["text"] if main == "TEXT" else main
    acc = t["text"] if acc == "TEXT" else acc
    out = []
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            fill = {"#": main, "w": acc}.get(ch, t["dim"])
            out.append(cell(x0 + i * p, y0 + j * p, p * 0.84, fill, 1.2))
    return "".join(out)


# ---------------------------------------------------------------- overview
def overview(t, stats, langs, days):
    b = []
    p = 9.5
    art, aw, ah = panda(PAD, PAD, p, t)
    b.append(art)
    rx = PAD + aw + 30
    b.append(txt(rx, PAD + 20, "@" + CONFIG["user"].lower(), 20, "a"))
    b.append(txt(W - PAD, PAD + 22, " ".join(CONFIG["display"]), 16, "m", "end", ' letter-spacing="2"'))
    pitch = (W - PAD - rx) / (len(CONFIG["display"]) * 6 - 1)
    b.append(dotname(CONFIG["display"], rx, PAD + 44, pitch, t))
    ny = PAD + 44 + 7 * pitch
    b.append(f'<g class="fd" style="animation-delay:.8s">{txt(rx, ny + 34, CONFIG["role"], 30)}'
             f'{txt(rx, ny + 66, CONFIG["stack_line"], 18, "m")}</g>')
    y = max(PAD + ah, ny + 80) + 24
    b.append(hline(y, t))

    # git log
    y += 52
    b.append(heading(y, "git log --graph", "HAKKIMDA", t))
    ly = y + 46
    gx = PAD + 10
    n = len(CONFIG["log"])
    b.append(f'<rect class="grow" x="{gx - 1.5}" y="{ly - 6}" width="3" height="{(n - 1) * 40}" fill="{t["g2"]}"/>')
    for i, (msg, tag) in enumerate(CONFIG["log"]):
        yy = ly + i * 40
        h = hashlib.sha1(msg.encode()).hexdigest()[:7]
        d = 0.3 + i * 0.12
        b.append(f'<g class="fd" style="animation-delay:{d:.2f}s">'
                 + cell(gx - 7, yy - 13, 14, t["accent"], 3)
                 + txt(gx + 26, yy, h, 18, "a") + txt(gx + 130, yy, msg, 20)
                 + txt(W - PAD, yy, tag, 16, "a" if i == 0 else "m", "end") + "</g>")
    y = ly + (n - 1) * 40 + 30
    b.append(hline(y, t))

    # tech stack
    y += 52
    b.append(heading(y, "Tech stack", "KULLANDIKLARIM", t))
    items = CONFIG["stack"]
    slot = (W - 2 * PAD) / len(items)
    for i, (label, ab, col) in enumerate(items):
        cx = PAD + slot * i + slot / 2
        d = 0.2 + i * 0.07
        tile = tech_icon(label, cx - 34, y + 22, 6.8, t)
        b.append(f'<g class="in" style="animation-delay:{d:.2f}s">{tile}'
                 + txt(cx, y + 116, label, 15, "m", "middle") + "</g>")
    y += 140
    b.append(hline(y, t))

    # stats + languages
    y += 52
    mid = W // 2
    b.append(heading(y, "GitHub stats", "HERKESE AÇIK", t, PAD, mid - 30))
    b.append(heading(y, "Diller", "BAYT", t, mid + 30, W - PAD))
    by = y + 40
    rows, pp = 12, 11.5
    mx = max(1, max(stats.values()))
    keys = list(stats)
    slot = (mid - 30 - PAD) / len(keys)
    for i, k in enumerate(keys):
        v = stats[k]
        lit = 0 if v == 0 else max(1, round(v / mx * rows))
        x0 = PAD + slot * i + (slot - 6 * pp) / 2
        col = []
        for r in range(rows):
            for c in range(6):
                on = rows - r <= lit
                fill = (t["g4"] if rows - r == lit else t["g3"]) if on else t["dim"]
                col.append(cell(x0 + c * pp, by + 30 + r * pp, pp * 0.82, fill, 1.5))
        b.append(f'<g class="grow" style="animation-delay:{0.2 + i * 0.1:.2f}s">{"".join(col)}</g>')
        top = by + 30 + (rows - lit) * pp
        b.append(txt(x0 + 3 * pp, top - 10, v, 22, anchor="middle"))
        b.append(txt(x0 + 3 * pp, by + 30 + rows * pp + 26, k, 15, "m", "middle"))

    total = sum(langs.values()) or 1
    ranked = sorted(langs.items(), key=lambda kv: -kv[1])[:5] or [("Henüz veri yok", 1)]
    total = sum(v for _, v in ranked) or 1
    pal = [t["g4"], t["g3"], t["g2"], t["g1"], t["muted"]]
    cells, shares = [], []
    acc = 0
    for i, (k, v) in enumerate(ranked):
        n_ = round(v / total * 144)
        shares.append((k, v / total * 100, pal[i]))
        cells += [pal[i]] * n_
    cells = (cells + [pal[len(ranked) - 1]] * 144)[:144]
    wx = mid + 30
    for idx, fill in enumerate(cells):
        c, r = divmod(idx, 12)
        b.append(f'<g class="in" style="animation-delay:{0.2 + idx * 0.006:.3f}s">{cell(wx + c * pp, by + 30 + r * pp, pp * 0.82, fill, 1.5)}</g>')
    lx = wx + 12 * pp + 40
    for i, (k, pct, col) in enumerate(shares):
        yy = by + 56 + i * 30
        b.append(cell(lx, yy - 12, 12, col, 2) + txt(lx + 24, yy, k, 17) + txt(W - PAD, yy, f"{pct:.1f}%", 16, "m", "end"))
    y = by + 30 + rows * pp + 50
    b.append(hline(y, t))

    # katki serisi
    y += 52
    if days:
        rng = f"{days[0][0]:%b %d, %Y}  /  {days[-1][0]:%b %d, %Y}"
    else:
        rng = "veri yok"
    b.append(heading(y, "Katkı serisi", rng.upper(), t))
    hy = y + 60
    hp = 13.6
    lv = [t["dim"], t["g1"], t["g2"], t["g3"], t["g4"]]
    first = days[0][0] if days else dt.date.today()
    offs = (first.weekday() + 1) % 7  # pazar basli
    last_month = None
    for i, (d, level, _) in enumerate(days):
        k = i + offs
        wk, wd = divmod(k, 7)
        x = PAD + wk * hp
        b.append(cell(x, hy + wd * hp, hp * 0.8, lv[level], 2))
        if wd == 0 and d.month != last_month and d.day <= 7:
            b.append(txt(x, hy - 10, f"{d:%b}", 13, "m"))
            last_month = d.month
    gy = hy + 7 * hp + 24
    b.append(txt(PAD, gy, "Az", 13, "m"))
    for i, c in enumerate(lv):
        b.append(cell(PAD + 30 + i * 15, gy - 11, 11, c, 2))
    b.append(txt(PAD + 30 + 5 * 15 + 8, gy, "Çok", 13, "m"))

    counts = [c for _, _, c in days]
    total_c = sum(counts)
    longest = cur = 0
    for c in counts:
        cur = cur + 1 if c > 0 else 0
        longest = max(longest, cur)
    current = 0
    tail = counts[:-1] if counts and counts[-1] == 0 else counts  # bugun henuz bitmedi
    for c in reversed(tail):
        if c == 0:
            break
        current += 1
    sx = PAD + 54 * hp + 40
    b.append(f'<rect x="{sx - 20}" y="{hy - 4}" width="1.5" height="{7 * hp + 8}" fill="{t["line"]}"/>')
    for i, (lab, val, accent) in enumerate([("Katkılar", total_c, False), ("Mevcut seri", f"{current}g", False),
                                             ("En uzun seri", f"{longest}g", True)]):
        yy = hy + 22 + i * 34
        b.append(txt(sx, yy, lab, 16, "m") + txt(W - PAD, yy, val, 22, "a" if accent else "", "end"))
    y = gy + 30
    if CONFIG["repos"]:  # proje yoksa baslik da gosterilmez
        b.append(hline(y, t))
        y += 52
        b.append(heading(y, "Seçili projeler", "PROJE / DİL", t))
        h = y + 22
    else:
        h = y
    title = (f"{CONFIG['display']} (@{CONFIG['user']}) · {CONFIG['role']} · "
             + " · ".join(m for m, _ in CONFIG["log"]) + " · Stats: "
             + ", ".join(f"{k} {v}" for k, v in stats.items()) + f" · {total_c} katkı")
    return svg(W, int(h), title, t, "".join(b))


def repo_card(t, name, desc, tags, lang):
    h = 114
    b = [hline(h - 2, t)]
    icon = "".join(cell(PAD + dx * 7, 34 + dy * 7, 5.5, t["accent"] if dy in (0, 3) or dx in (0, 2) else t["dim"], 1)
                   for dx in range(3) for dy in range(4))
    b.append(icon)
    b.append(f'<g class="fd">{txt(PAD + 40, 52, name, 24)}{txt(PAD + 40, 86, desc, 17, "m")}</g>')
    lang = lang or "—"
    b.append(cell(W - PAD - 270, 36, 13, t["g3"], 7) + txt(W - PAD - 250, 50, lang, 18))
    b.append(txt(W - PAD - 80, 84, tags, 15, "m", "end"))
    ax, ay = W - PAD - 30, 40
    b.append(f'<path d="M{ax} {ay + 26} L{ax + 24} {ay + 2} M{ax + 6} {ay} H{ax + 26} V{ay + 20}" stroke="{t["accent"]}" stroke-width="4" fill="none" stroke-linecap="square"/>')
    return svg(W, h, f"{name} · {desc} {lang} · {tags}", t, "".join(b))


ICONS = {
    "gh": ["01110", "11111", "11011", "11111", "01010"],
    "repo": ["11110", "10010", "10010", "11110", "10100"],
    "star": ["00100", "11111", "01110", "01010", "10001"],
    "users": ["01010", "11111", "01010", "11111", "11011"],
}


def nav_card(t, label, icon):
    w, h = 320, 106
    pat = ICONS[icon]
    tw = len(label) * 0.6 * 22 * TS
    total = 5 * 6 + 14 + tw
    x0 = (w - total) / 2
    b = ["".join(cell(x0 + c * 6, 40 + r * 6, 4.8, t["accent"], 1) for r in range(5) for c in range(5) if pat[r][c] == "1")]
    b.append(txt(x0 + 44, 63, label, 22))
    b.append(hline(h - 2, t, 0, w))
    return svg(w, h, label, t, "".join(b))


def footer(t):
    h = 150
    b = [txt(PAD, 62, "$", 24, "a"), txt(PAD + 30, 62, "git push origin main", 24),
         f'<rect class="cur" x="{PAD + 30 + 20 * 24 * TS * 0.6 + 8}" y="40" width="15" height="28" fill="{t["accent"]}"/>',
         txt(W - PAD, 62, "Everything up-to-date", 20, "a", "end")]
    n = 60
    pitch = (W - 2 * PAD) / n
    for i in range(n):
        b.append(f'<g class="in" style="animation-delay:{0.3 + i * 0.03:.2f}s">{cell(PAD + i * pitch, 96, pitch * 0.72, t["g3"] if i % 7 else t["g4"], 2)}</g>')
    return svg(W, h, "git push origin main · Everything up-to-date", t, "".join(b))


# ---------------------------------------------------------------- readme
def ver(file):
    # GitHub gorselleri onbellekte tutar; icerik degisince adres de degissin
    return hashlib.sha1((ASSETS / file).read_bytes()).hexdigest()[:8]


def pic(name, alt, width="100%"):
    d, l = f"{name}-dark.svg", f"{name}-light.svg"
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/{d}?v={ver(d)}">'
            f'<img src="./assets/{l}?v={ver(l)}" align="middle" width="{width}" alt="{esc(alt)}"></picture>')


def main():
    ASSETS.mkdir(exist_ok=True)
    stats, langs, repo_lang, days = gather()
    for mode, t in THEMES.items():
        (ASSETS / f"overview-{mode}.svg").write_text(overview(t, stats, langs, days), encoding="utf8")
        for i, (name, desc, tags, lang) in enumerate(CONFIG["repos"], 1):
            (ASSETS / f"repo-{i}-{mode}.svg").write_text(repo_card(t, name, desc, tags, repo_lang.get(name) or lang), encoding="utf8")
        for i, (label, _, icon) in enumerate(CONFIG["nav"], 1):
            (ASSETS / f"nav-{i}-{mode}.svg").write_text(nav_card(t, label, icon), encoding="utf8")
        (ASSETS / f"footer-{mode}.svg").write_text(footer(t), encoding="utf8")

    u = CONFIG["user"]
    parts = [pic("overview", f"{CONFIG['display']} (@{u}) · {CONFIG['role']}")]
    for i, (name, desc, *_) in enumerate(CONFIG["repos"], 1):
        parts.append(f'<a href="https://github.com/{u}/{name}">{pic(f"repo-{i}", f"{name} · {desc}")}</a>')
    for i, (label, url, _) in enumerate(CONFIG["nav"], 1):
        parts.append(f'<a href="{url}">{pic(f"nav-{i}", label, "25%")}</a>')
    parts.append(pic("footer", "git push origin main · Everything up-to-date"))
    (ROOT / "README.md").write_text('<table><tr><td align="center">' + "".join(parts) + "</td></tr></table>\n", encoding="utf8")
    print("tamam:", stats, len(days), "gun")


if __name__ == "__main__":
    main()
