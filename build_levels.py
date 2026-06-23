# -*- coding: utf-8 -*-
"""Giải nén ảnh + ghép Master Base với levels_full -> levels-data.js cho trang levels.html."""
import csv, os, re, json, zipfile, random

ROOT = os.path.dirname(os.path.abspath(__file__))
ZIP  = os.path.join(ROOT, "Pictures and Videos Jigsaw Renamed.zip")
MASTER = os.path.join(ROOT, "JIGSAWART_2-6-2026_UPDATE - Level Master Base.csv")
FULL   = os.path.join(ROOT, "levels_full.csv")
PICS   = os.path.join(ROOT, "assets", "pics")

# 1) Giải nén ảnh (flatten tên file)
os.makedirs(PICS, exist_ok=True)
n_imgs = 0
with zipfile.ZipFile(ZIP) as z:
    for info in z.infolist():
        if info.is_dir():
            continue
        name = info.filename
        if "Pictures_Rename_Full/" in name and name.lower().endswith((".jpg", ".png", ".jpeg")):
            base = os.path.basename(name)
            with z.open(info) as src, open(os.path.join(PICS, base), "wb") as dst:
                dst.write(src.read())
            n_imgs += 1
print("Ảnh giải nén:", n_imgs)

def pid_from(name):
    m = re.search(r"P(\d+)", name or "")
    return int(m.group(1)) if m else None

# ----- Tính "độ khó do màu" giống hệt hàm colorSimilarity trong game -----
def rgb2lab(r, g, b):
    r /= 255.0; g /= 255.0; b /= 255.0
    r = ((r+0.055)/1.055)**2.4 if r > 0.04045 else r/12.92
    g = ((g+0.055)/1.055)**2.4 if g > 0.04045 else g/12.92
    b = ((b+0.055)/1.055)**2.4 if b > 0.04045 else b/12.92
    x = (r*0.4124 + g*0.3576 + b*0.1805) / 0.95047
    y = (r*0.2126 + g*0.7152 + b*0.0722)
    z = (r*0.0193 + g*0.1192 + b*0.9505) / 1.08883
    f = lambda t: t**(1/3) if t > 0.008856 else (7.787*t + 16/116)
    x, y, z = f(x), f(y), f(z)
    return (116*y - 16, 500*(x - y), 200*(y - z))

def color_sim(path, cols, rows, S=12):
    from PIL import Image
    im = Image.open(path).convert("RGB").resize((cols*S, rows*S))
    px = im.load()
    labs, texs = [], []
    for r in range(rows):
        for c in range(cols):
            R = G = B = sumL = sumL2 = 0; cnt = 0
            for y in range(r*S, r*S+S):
                for x in range(c*S, c*S+S):
                    pr, pg, pb = px[x, y]
                    R += pr; G += pg; B += pb
                    lum = 0.2126*pr + 0.7152*pg + 0.0722*pb
                    sumL += lum; sumL2 += lum*lum; cnt += 1
            labs.append(rgb2lab(R/cnt, G/cnt, B/cnt))
            texs.append(max(0.0, sumL2/cnt - (sumL/cnt)**2) ** 0.5)
    P = len(labs)
    if P < 2:
        return 0.0
    REF_DE, REF_TEX = 25.0, 45.0
    de = lambda a, b: ((a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2) ** 0.5
    total = 0.0
    for i in range(P):
        mn = min(de(labs[i], labs[j]) for j in range(P) if j != i)
        confuse = max(0.0, min(1.0, 1 - mn/REF_DE))
        texfac  = max(0.0, min(1.0, texs[i]/REF_TEX))
        total += confuse * (1 - 0.4*texfac)
    return round(total / P, 4)

# ----- Chấm độ khó 5 tiêu chí (cùng công thức với game), tính sẵn để bảng & sheet khớp -----
WEIGHTS = {"pieces": 0.40, "color": 0.25, "scatter": 0.15, "unmerged": 0.10, "home": 0.10}
TRIALS = 16
SEC_PER_MOVE = 2.5    # giây ước lượng cho mỗi lượt đi (kéo 1 mảnh/khối)
W_TIME = 0.25         # trọng số "áp lực thời gian" — CỘNG THÊM, không giới hạn trên
DEFAULT_TIME = 120    # giây mặc định nếu level không có time_limit_sec

def parse_clusters(flag):
    if not flag or flag == "0":
        return []
    parts = [int(x) for x in str(flag).split("+") if x.strip().lstrip("-").isdigit()]
    return parts[1:] if len(parts) > 1 else []

def make_board(cols, rows, clusters, rng):
    N = cols*rows; fixed = [False]*N
    for k in clusters:
        if k <= 0 or k > N: continue
        free = [i for i in range(N) if not fixed[i]]
        if len(free) < k: break
        seed = rng.choice(free); block = [seed]; inb = {seed}
        while len(block) < k:
            cands = []
            for c in block:
                r, cc = divmod(c, cols); nb = []
                if r > 0: nb.append(c-cols)
                if r < rows-1: nb.append(c+cols)
                if cc > 0: nb.append(c-1)
                if cc < cols-1: nb.append(c+1)
                cands += [x for x in nb if not fixed[x] and x not in inb]
            if not cands: break
            pick = rng.choice(cands); inb.add(pick); block.append(pick)
        for c in block: fixed[c] = True
    pieces = [0]*N; fs = []; fp = []
    for i in range(N):
        if fixed[i]: pieces[i] = i
        else: fs.append(i); fp.append(i)
    rng.shuffle(fp)
    for idx, s in enumerate(fs): pieces[s] = fp[idx]
    return pieces

def board_factors(pieces, cols, rows):
    N = cols*rows
    R = lambda i: i//cols; C = lambda i: i % cols
    pos = [0]*N
    for slot, idv in enumerate(pieces): pos[idv] = slot
    manh = lambda a, b: abs(R(a)-R(b)) + abs(C(a)-C(b))
    denom = max(1, (cols-1)+(rows-1) - 1)
    ssum = 0.0; scnt = 0; good = 0
    for r in range(rows):
        for c in range(cols):
            idv = r*cols+c; a = pieces[idv]
            if c < cols-1:
                ssum += min(1.0, max(0.0, (manh(pos[idv], pos[idv+1])-1)/denom)); scnt += 1
                b = pieces[idv+1]
                if R(a) == R(b) and C(a)+1 == C(b): good += 1
            if r < rows-1:
                ssum += min(1.0, max(0.0, (manh(pos[idv], pos[idv+cols])-1)/denom)); scnt += 1
                b = pieces[idv+cols]
                if C(a) == C(b) and R(a)+1 == R(b): good += 1
    maxD = max(1, (cols-1)+(rows-1))
    hsum = sum(manh(pos[i], i)/maxD for i in range(N))
    tp = rows*(cols-1) + cols*(rows-1)
    return (ssum/scnt if scnt else 0.0, hsum/N, (1 - good/tp) if tp else 1.0)

def min_swaps(pieces):
    """Số lượt hoán đổi tối thiểu để sắp xong = N - số chu trình của hoán vị."""
    N = len(pieces); seen = [False]*N; cyc = 0
    for i in range(N):
        if not seen[i]:
            cyc += 1; j = i
            while not seen[j]:
                seen[j] = True; j = pieces[j]
    return N - cyc

def time_pressure(est_moves, t):
    return (est_moves * SEC_PER_MOVE) / t if t and t > 0 else 0.0

def final_diff(base, est_moves, t):
    """Độ khó cuối = base(0..1) + W_time × áp lực thời gian, ×100, KHÔNG chặn trần."""
    return round(100 * (base + W_TIME * time_pressure(est_moves, t)))

def difficulty(level):
    cols, rows = level["gw"], level["gh"]; n = (cols+rows)/2
    pieces = min(1.0, max(0.0, 1 - 0.2*(2**(5-n))))
    clusters = parse_clusters(level.get("flag"))
    rng = random.Random(level["level"]*7919 + cols*31 + rows)   # seed ổn định -> tái lập được
    sc = hm = un = est = 0.0
    for _ in range(TRIALS):
        board = make_board(cols, rows, clusters, rng)
        s, h, u = board_factors(board, cols, rows)
        sc += s; hm += h; un += u; est += min_swaps(board)
    sc /= TRIALS; hm /= TRIALS; un /= TRIALS; est /= TRIALS
    color = level.get("colorSim")
    raw = [
        ("pieces",   "Số mảnh (%d)" % (cols*rows),       pieces, WEIGHTS["pieces"]),
        ("color",    "Màu các mảnh giống nhau",          color,  WEIGHTS["color"]),
        ("scatter",  "Mảnh ghép-được ở xa nhau",         sc,     WEIGHTS["scatter"]),
        ("unmerged", "Chưa ghép sẵn khối nào",           un,     WEIGHTS["unmerged"]),
        ("home",     "Mảnh ở xa so với lời giải",        hm,     WEIGHTS["home"]),
    ]
    acc = wsum = 0.0
    for _k, _l, s, w in raw:
        if s is not None: acc += w*s; wsum += w
    base = (acc/wsum) if wsum else 0.0
    parts = [{"key": k, "label": l, "score": (round(s, 4) if s is not None else None), "weight": w}
             for k, l, s, w in raw]
    return base, parts, est

# 2) levels_full: tra theo level_order (màn N <-> level_order N) -> grid/flag/difficulty
full_by_order = {}
with open(FULL, encoding="utf-8-sig", newline="") as f:
    for row in csv.reader(f):
        if not row or row[0] == "level_order" or not row[0].strip().isdigit():
            continue
        try:
            lo = int(row[0])
        except (ValueError, IndexError):
            continue
        pid = int(row[1]) if len(row) > 1 and row[1].strip().isdigit() else None
        gw = int(row[3]) if len(row) > 3 and row[3].strip().isdigit() else None
        gh = int(row[4]) if len(row) > 4 and row[4].strip().isdigit() else None
        diff = row[5] if len(row) > 5 else ""
        tlimit = int(row[6]) if len(row) > 6 and row[6].strip().isdigit() else None
        flag = row[7] if len(row) > 7 else "0"
        full_by_order[lo] = {"puzzleId": pid, "gw": gw, "gh": gh, "rating": diff, "flag": flag, "time": tlimit}

# 3) Master Base -> danh sách level
levels = []
with open(MASTER, encoding="utf-8-sig", newline="") as f:
    r = csv.reader(f)
    header = next(r, None)
    for row in r:
        if not row or not row[0].strip().isdigit():
            continue
        lvl = int(row[0])
        text = row[1] if len(row) > 1 else ""
        image_name = row[4] if len(row) > 4 else ""
        if not image_name or not image_name.lower().endswith((".jpg", ".png", ".jpeg")):
            continue
        pid = pid_from(image_name)
        info = full_by_order.get(lvl, {})       # màn N <-> level_order N
        gw = info.get("gw"); gh = info.get("gh")
        estimated = gw is None
        if gw is None:
            gw = gh = 5  # level_order N không có trong levels_full -> mặc định 5x5
        img_path = os.path.join(PICS, image_name)
        has_img = os.path.exists(img_path)
        color = None
        if has_img:
            try:
                color = color_sim(img_path, gw, gh)
            except Exception as e:
                print("  ! lỗi tính màu", image_name, e)
        lv = {
            "level": lvl,
            "levelOrder": lvl if info else None,
            "puzzleId": pid,
            "image": image_name,
            "hasImage": has_img,
            "gw": gw, "gh": gh,
            "flag": info.get("flag", "0"),
            "rating": info.get("rating", ""),
            "gridEstimated": estimated,
            "colorSim": color,
            "text": text,
        }
        t = info.get("time") or DEFAULT_TIME
        base, parts, est = difficulty(lv)
        lv["base"] = round(base, 4)
        lv["parts"] = parts
        lv["estMoves"] = round(est, 2)
        lv["timeLimit"] = t
        lv["diff"] = final_diff(base, est, t)
        levels.append(lv)

levels.sort(key=lambda x: x["level"])
out = os.path.join(ROOT, "levels-data.js")
with open(out, "w", encoding="utf-8") as f:
    f.write("window.DIFF_CONFIG = " + json.dumps(
        {"weights": WEIGHTS, "secPerMove": SEC_PER_MOVE, "wTime": W_TIME}) + ";\n")
    f.write("window.LEVELS = " + json.dumps(levels, ensure_ascii=False) + ";\n")
print("Số level:", len(levels), "-> levels-data.js")
print("Có ảnh:", sum(1 for l in levels if l["hasImage"]),
      "| grid ước lượng:", sum(1 for l in levels if l["gridEstimated"]))
