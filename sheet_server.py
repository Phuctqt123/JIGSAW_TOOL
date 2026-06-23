# -*- coding: utf-8 -*-
"""
Local server cho nút "Cập nhật Google Sheet" trong levels.html.

Cách dùng:
  1. Đảm bảo đã build dữ liệu:  python build_levels.py
  2. Chạy server:               python sheet_server.py
  3. Mở levels.html, bấm "🔄 Cập nhật Google Sheet".

Yêu cầu: Sheet đã được CHIA SẺ (quyền Editor) cho service account:
  bot-713@bigquery-bot-499608.iam.gserviceaccount.com
và project đã bật Google Sheets API.
"""
import os, re, json, http.server, socketserver
import gspread
from google.oauth2.service_account import Credentials

ROOT = os.path.dirname(os.path.abspath(__file__))
KEY  = os.path.join(ROOT, "..", "PO_PROCESS", "bigquery-bot-499608-6e207634e6a5.json")
SHEET_ID = "19gaZtQD74DPniF7vJkmp58sW4ykiBSsxWAi9VVI9iSk"
TAB = "Difficulty (auto)"
WTAB = "Trọng số độ khó"
PORT = 8765

def load_levels():
    txt = open(os.path.join(ROOT, "levels-data.js"), encoding="utf-8").read()
    i, j = txt.index("["), txt.rindex("]")
    return json.loads(txt[i:j+1])

def load_config():
    txt = open(os.path.join(ROOT, "levels-data.js"), encoding="utf-8").read()
    m = re.search(r"window\.DIFF_CONFIG\s*=\s*(\{.*?\});", txt)
    return json.loads(m.group(1)) if m else {"secPerMove": 2.5, "wTime": 0.25}

def tier(d):
    return "Dễ" if d <= 45 else "Trung bình" if d <= 60 else "Khó" if d <= 80 else "Rất khó"

def open_sheet():
    creds = Credentials.from_service_account_file(
        KEY, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return gspread.authorize(creds).open_by_key(SHEET_ID)

def write_ws(sh, title, values):
    width = max((len(r) for r in values), default=1)
    values = [r + [""] * (width - len(r)) for r in values]   # bù cho thành hình chữ nhật
    try:
        ws = sh.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=title, rows=len(values) + 5, cols=width)
    ws.clear()
    ws.update(range_name="A1", values=values)   # keyword args -> chạy cả gspread 5.x lẫn 6.x

def push(sh, timers=None):
    levels = load_levels()
    cfg = load_config()
    sec, wt = cfg.get("secPerMove", 2.5), cfg.get("wTime", 0.25)
    timers = timers or {}
    header = ["Level", "Level Order", "Puzzle ID", "Image", "Grid", "Time (s)", "Est. Moves",
              "Difficulty %", "Mức", "Pieces %", "Color %", "Scatter %", "Unmerged %", "Home %",
              "Time +%", "Text (EN)"]
    def pct(parts, key):
        for p in parts:
            if p["key"] == key:
                return "" if p["score"] is None else round(p["score"] * 100)
        return ""
    rows = [header]
    for l in levels:
        parts = l.get("parts", [])
        est = l.get("estMoves", 0)
        # ưu tiên giờ người dùng chỉnh trên UI; nếu không có thì lấy mặc định trong data
        t = timers.get(str(l["level"])) or timers.get(l["level"]) or l.get("timeLimit") or 120
        pr = (est * sec) / t if t else 0
        d = round(100 * (l.get("base", 0) + wt * pr))
        rows.append([
            l["level"], l.get("levelOrder") or "", l.get("puzzleId") or "",
            l.get("image", ""), "%sx%s" % (l["gw"], l["gh"]), t, est,
            d, tier(d), pct(parts, "pieces"), pct(parts, "color"), pct(parts, "scatter"),
            pct(parts, "unmerged"), pct(parts, "home"), round(100 * wt * pr), l.get("text", ""),
        ])
    write_ws(sh, TAB, rows)
    return len(levels)

def push_weights(sh):
    intro = [
        ["TRỌNG SỐ & CÔNG THỨC ĐÁNH GIÁ ĐỘ KHÓ — GAME JIGSAW"],
        ["Tổng độ khó = trung bình CÓ TRỌNG SỐ của 5 tiêu chí dưới đây, quy về thang 0–100% (càng cao = càng khó)."],
        ["Công thức tổng:  Difficulty% = round( 100 × Σ(trọng_số × điểm_tiêu_chí) / Σ(trọng_số đang dùng) ).  Nếu thiếu 1 tiêu chí (vd ảnh không đọc được màu) thì tự chuẩn hóa lại theo các tiêu chí còn lại."],
        ["Tiêu chí phụ thuộc thế cờ (Scatter, Unmerged, Home) lấy TRUNG BÌNH 16 lần mô phỏng trộn ngẫu nhiên (có tôn trọng cụm ghép sẵn từ Flag). Pieces & Color cố định theo lưới + ảnh."],
        ["Yếu tố THỜI GIAN (#6) được CỘNG THÊM ngoài 100% gốc: Difficulty% += W_time × (estMoves × 2.5s) / T. Vì vậy độ khó CÓ THỂ VƯỢT 100% khi thời gian quá ngắn."],
        [],
    ]
    header = ["#", "Mã", "Tên tiêu chí", "Trọng số (%)", "Đo cái gì", "Khoảng giá trị",
              "Công thức rút gọn", "Cách tính chi tiết", "Phụ thuộc vào", "Loại",
              "Điểm CAO nghĩa là", "Tham số tinh chỉnh", "Ghi chú"]
    factors = [
        [1, "pieces", "Số mảnh", 40,
         "Số lượng mảnh của lưới (n×n)", "0–100%",
         "1 − 0.2 × 2^(5−n),  n=(rộng+cao)/2",
         "Đường cong bão hòa: 3×3≈20%, 4×4≈60%, 5×5≈80%, 6×6≈90%, 7×7≈95%. Mỗi khi tăng 1 cạnh thì khoảng cách tới 100% giảm một nửa.",
         "Kích thước lưới", "Tĩnh (theo lưới)", "Lưới càng nhiều mảnh càng khó",
         "Hệ số 0.2 & mốc neo 5 (5×5=80%); cơ số 2 = tốc độ bão hòa",
         "Trọng số lớn nhất vì số mảnh ảnh hưởng mạnh nhất tới độ khó"],
        [2, "color", "Màu các mảnh giống nhau", 25,
         "Mức các mảnh DỄ NHẦM do giống màu", "0–100%",
         "mean( confuse × (1 − 0.4 × texFac) )",
         "Mỗi mảnh: màu trung bình → không gian Lab; tìm mảnh khác gần màu nhất (deltaE nhỏ nhất). confuse = clamp(1 − minDeltaE/25). Mảnh nhiều chi tiết (texture) thì bớt khó: texFac = clamp(texture/45). Lấy trung bình toàn bộ mảnh.",
         "Ảnh + lưới", "Tĩnh (theo ảnh)", "Nhiều mảnh trông na ná → dễ đặt nhầm → khó",
         "REF_DE=25 (ngưỡng khác-rõ với mắt), REF_TEX=45 (texture giúp dễ)",
         "Tính sẵn bằng Python (Pillow) nên chạy được cả trên file://"],
        [3, "scatter", "Mảnh ghép-được ở xa nhau", 15,
         "Hai mảnh ĐÁNG LẼ kề nhau đang cách xa trên bàn", "0–100%",
         "mean( clamp((d−1)/denom, 0,1) )",
         "Với mỗi cặp hàng xóm trong lời giải, đo khoảng cách Manhattan d giữa 2 ô đang chứa chúng; chuẩn hóa (d−1)/denom với denom=(rộng−1)+(cao−1)−1; lấy trung bình mọi cặp.",
         "Thế cờ (vị trí TƯƠNG ĐỐI)", "Động (mô phỏng 16 lần)", "Các mảnh cùng nhóm nằm rải rác → khó",
         "— (chỉ phụ thuộc thế cờ)", "Khác Home: đo khoảng cách GIỮA các mảnh cùng nhóm"],
        [4, "unmerged", "Chưa ghép sẵn khối nào", 10,
         "Mức CHƯA có cụm dính sẵn lúc bắt đầu", "0–100%",
         "1 − (số cặp đã dính đúng / tổng cặp kề)",
         "Đếm số cặp kề đang đúng vị trí tương đối (đã dính liền) chia tổng số cặp kề, rồi lấy phần bù. Cụm ghép sẵn lấy từ cột Flag (vd 2+5+7 = 2 cụm cỡ 5 và 7).",
         "Flag (cụm ghép sẵn)", "Động (mô phỏng 16 lần)", "Càng ít ghép sẵn → càng khó",
         "Nguồn: cột flag trong levels_full.csv", "Flag càng nhiều/càng to → Unmerged càng thấp (dễ hơn)"],
        [5, "home", "Mảnh ở xa so với lời giải", 10,
         "Mỗi mảnh cách ô ĐÚNG của nó bao xa", "0–100%",
         "mean( manhattan(ô hiện tại, ô đúng) / maxD )",
         "Với mỗi mảnh, đo khoảng cách Manhattan tới đúng ô của nó; maxD=(rộng−1)+(cao−1); lấy trung bình toàn bộ mảnh.",
         "Thế cờ (vị trí TUYỆT ĐỐI)", "Động (mô phỏng 16 lần)", "Mảnh nằm xa chỗ đúng cuối cùng → khó",
         "— (chỉ phụ thuộc thế cờ)", "Khác Scatter: đo so với ĐÁP ÁN tuyệt đối"],
        [6, "time", "Áp lực thời gian", "25 (cộng thêm)",
         "Thiếu giờ so với công sức cần đi", "0 → ∞ (KHÔNG chặn trần)",
         "Difficulty% += W_time × (estMoves × 2.5s) / T",
         "estMoves = số lượt tối thiểu ước lượng = N − số chu trình hoán vị (trung bình 16 lần trộn). requiredTime = estMoves × 2.5s. Áp lực = requiredTime / T (T = thời gian cho phép). Cộng W_time × áp_lực × 100 điểm, không giới hạn trên.",
         "estMoves + Thời gian T", "Động (cộng thêm)", "Càng ít giờ so với công sức → càng khó (vô hạn)",
         "SEC_PER_MOVE=2.5s, W_TIME=0.25; T mặc định = time_limit_sec", "CỘNG THÊM ngoài 100% gốc → có thể đẩy độ khó vượt 100%"],
    ]
    tiers = [
        [],
        ["PHÂN MỨC THEO ĐIỂM TỔNG"],
        ["Mức", "Khoảng điểm"],
        ["Dễ", "≤ 45"],
        ["Trung bình", "46 – 60"],
        ["Khó", "61 – 80"],
        ["Rất khó", "≥ 81"],
        [],
        ["Tổng trọng số", "100%"],
        ["Số lần mô phỏng trộn (TRIALS)", 16],
        ["Chỉnh trọng số tại", "build_levels.py (biến WEIGHTS) — nhớ chạy lại build rồi bấm Cập nhật"],
    ]
    write_ws(sh, WTAB, intro + [header] + factors + tiers)

class Handler(http.server.SimpleHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")

    def do_OPTIONS(self):
        self.send_response(204); self._cors()
        self.send_header("Access-Control-Allow-Headers", "*"); self.end_headers()

    def _update(self, timers=None):
        try:
            sh = open_sheet()
            cnt = push(sh, timers)
            push_weights(sh)
            body = json.dumps({"ok": True, "count": cnt, "tab": TAB, "weightsTab": WTAB})
            self.send_response(200)
        except Exception as e:
            body = json.dumps({"ok": False, "error": str(e)})
            self.send_response(500)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self._cors(); self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def do_GET(self):
        if self.path.split("?")[0] == "/update-sheet":
            return self._update()
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] == "/update-sheet":
            timers = {}
            try:
                n = int(self.headers.get("Content-Length", 0))
                if n:
                    timers = json.loads(self.rfile.read(n).decode("utf-8")).get("timers", {})
            except Exception:
                timers = {}
            return self._update(timers)
        self.send_response(404); self._cors(); self.end_headers()

    def log_message(self, *a): pass   # bớt log rác

if __name__ == "__main__":
    os.chdir(ROOT)
    print("Sheet server chay tai http://localhost:%d" % PORT)
    print("-> Mo levels.html roi bam nut 'Cap nhat Google Sheet'. Ctrl+C de dung.")
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
