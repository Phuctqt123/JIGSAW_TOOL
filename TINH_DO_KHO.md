# Cách tính độ khó level — Game Jigsaw

Tài liệu giải thích **từng trọng số** trong công thức chấm độ khó, kèm **ví dụ số cụ thể**.

---

## 1. Công thức tổng

```
Độ khó (%) = 100 × ( base  +  W_time × áp_lực_thời_gian )
```

- **base** = trung bình **có trọng số** của 5 tiêu chí nội tại (kết quả 0–1).
- Phần **thời gian** được **CỘNG THÊM**, không chặn trần → độ khó có thể **vượt 100%**.

```
base = 0.40·Pieces + 0.25·Color + 0.15·Scatter + 0.10·Unmerged + 0.10·Home
```

| Tiêu chí | Trọng số | Loại | Phụ thuộc |
|---|---|---|---|
| Pieces (số mảnh) | **0.40** | Tĩnh | Lưới |
| Color (màu giống nhau) | **0.25** | Tĩnh | Ảnh + lưới |
| Scatter (ghép-được ở xa) | **0.15** | Động | Thế cờ |
| Unmerged (chưa ghép sẵn) | **0.10** | Động | Flag |
| Home (xa vị trí đúng) | **0.10** | Động | Thế cờ |
| Time (áp lực thời gian) | **+0.25** | Cộng thêm | estMoves + T |

> 3 tiêu chí **Động** được lấy **trung bình 16 lần mô phỏng trộn ngẫu nhiên** (tôn trọng cụm ghép sẵn từ `flag`). 2 tiêu chí **Tĩnh** tính một lần.

Quy ước ô/lưới: `cols = grid_w`, `rows = grid_h`; ô số `i` có `hàng = i // cols`, `cột = i % cols`. Mảnh đúng của ô `i` chính là mảnh số `i`.

---

## 2. Pieces — Số mảnh  (trọng số 0.40)

**Đo:** lưới càng nhiều mảnh càng khó. Đường cong **bão hòa**: tăng nhanh khi lưới nhỏ, thoải dần về 100%.

**Công thức:**
```
n = (cols + rows) / 2
Pieces = clamp( 1 − 0.2 × 2^(5−n) , 0, 1 )
```

**Ví dụ:**

| Lưới | n | 2^(5−n) | Pieces |
|---|---|---|---|
| 3×3 | 3 | 4 | `1 − 0.2×4 = 0.20` → **20%** |
| 4×4 | 4 | 2 | `1 − 0.2×2 = 0.60` → **60%** |
| 5×5 | 5 | 1 | `1 − 0.2×1 = 0.80` → **80%** |
| 6×6 | 6 | 0.5 | `1 − 0.2×0.5 = 0.90` → **90%** |
| 7×7 | 7 | 0.25 | `0.95` → **95%** |

→ Đóng góp vào tổng = `0.40 × Pieces × 100`. Ví dụ 5×5: `0.40 × 0.80 × 100 = 32 điểm`.

---

## 3. Color — Màu các mảnh giống nhau  (trọng số 0.25)

**Đo:** các mảnh **dễ bị nhầm** vì giống màu → khó. Mảnh nhiều **chi tiết (texture)** thì dễ định vị → bớt khó.

**Công thức (mỗi mảnh):**
```
confuse  = clamp( 1 − minΔE / 25 , 0, 1 )      # ΔE = khoảng cách màu (Lab) tới mảnh GẦN nhất
texFac   = clamp( texture / 45 , 0, 1 )         # texture = độ lệch chuẩn độ sáng trong mảnh
điểm_mảnh = confuse × (1 − 0.4 × texFac)
Color    = trung bình điểm_mảnh trên tất cả mảnh
```
(Hằng số: `REF_DE = 25`, `REF_TEX = 45`.)

**Ví dụ 1 — mảnh dễ nhầm (vùng trời xanh phẳng):**
- Mảnh A màu trời, có mảnh B cũng màu trời gần đó → `minΔE = 8`.
- `confuse = 1 − 8/25 = 0.68`.
- Trời phẳng, ít chi tiết → `texture = 6` → `texFac = 6/45 = 0.13`.
- `điểm_mảnh = 0.68 × (1 − 0.4×0.13) = 0.68 × 0.947 = 0.64` → **khó**.

**Ví dụ 2 — mảnh khác biệt rõ (mắt con vật):**
- Mảnh gần nhất vẫn cách màu xa → `minΔE = 40`.
- `confuse = 1 − 40/25 = clamp(−0.6) = 0` → `điểm_mảnh = 0` → **dễ**.

**Ví dụ 3 — màu na ná nhưng nhiều chi tiết (lông thú vằn):**
- `minΔE = 10` → `confuse = 0.6`.
- Nhiều chi tiết → `texture = 40` → `texFac = 0.89`.
- `điểm_mảnh = 0.6 × (1 − 0.4×0.89) = 0.6 × 0.644 = 0.39` → texture **kéo độ khó xuống**.

→ Đóng góp = `0.25 × Color × 100`. Ví dụ Color=0.55 → `13.75 điểm`.

---

## 4. Scatter — Mảnh ghép-được ở xa nhau  (trọng số 0.15)

**Đo:** hai mảnh **đáng lẽ kề nhau** (trong lời giải) đang **cách xa** trên bàn → phải kéo nhiều → khó. Đây là vị trí **tương đối**.

**Công thức:**
```
denom = (cols−1) + (rows−1) − 1
Với mỗi cặp hàng xóm trong lời giải (ngang: i & i+1; dọc: i & i+cols):
    d   = khoảng cách Manhattan giữa 2 ô đang chứa chúng
    góp = clamp( (d − 1) / denom , 0, 1 )
Scatter = trung bình góp trên mọi cặp
```

**Ví dụ (lưới 4×4 → denom = 3+3−1 = 5):**
- Cặp mảnh 0 và 1 (đáng lẽ kề ngang). Mảnh 0 đang ở ô (0,0), mảnh 1 đang ở ô (1,3):
  - `d = |0−1| + |0−3| = 4` → `góp = (4−1)/5 = 0.60`.
- Nếu chúng đang kề đúng (`d = 1`) → `góp = 0`.
- Nếu cách 1 ô (`d = 2`) → `góp = (2−1)/5 = 0.20`.

→ Đóng góp = `0.15 × Scatter × 100`. (Trên dữ liệu thật Scatter ≈ 0.33 → ~5 điểm.)

---

## 5. Unmerged — Chưa ghép sẵn khối nào  (trọng số 0.10)

**Đo:** màn bắt đầu đã có **cụm dính sẵn** chưa. Càng ít ghép sẵn → càng khó. Lấy từ cột `flag`.

**Công thức:**
```
totalPairs = rows×(cols−1) + cols×(rows−1)      # tổng số cặp ô kề nhau
good       = số cặp kề đang ĐÚNG vị trí tương đối (đã dính liền)
Unmerged   = 1 − good / totalPairs
```

**Ví dụ (lưới 4×4 → totalPairs = 4×3 + 4×3 = 24):**
- `flag = 0` (không ghép sẵn): `good = 0` → `Unmerged = 1.0` → **khó nhất**.
- `flag = 1+5` (1 cụm 5 mảnh xếp 2×2+1 dính nhau): cụm đó tạo ~4 cặp dính → `good = 4` → `Unmerged = 1 − 4/24 = 0.83`.
- `flag = 2+7+9` (gần như ghép hết): `good ≈ 20` → `Unmerged = 1 − 20/24 = 0.17` → **dễ**.

→ Đóng góp = `0.10 × Unmerged × 100`. Ví dụ `flag=0` → 10 điểm; `flag=2+7+9` → ~1.7 điểm.

---

## 6. Home — Mảnh ở xa so với lời giải  (trọng số 0.10)

**Đo:** mỗi mảnh đang cách **ô đúng tuyệt đối** của nó bao xa. Khác Scatter (tương đối) — đây là so với **đáp án cuối cùng**.

**Công thức:**
```
maxD = (cols−1) + (rows−1)
Với mỗi mảnh:  góp = manhattan(ô hiện tại, ô đúng) / maxD
Home = trung bình góp trên tất cả mảnh
```

**Ví dụ (lưới 4×4 → maxD = 6):**
- Mảnh 0 (đúng ở góc (0,0)) đang nằm ở góc đối (3,3): `d = 6` → `góp = 6/6 = 1.0`.
- Mảnh đang đúng chỗ: `góp = 0`.
- Mảnh lệch 2 ô: `góp = 2/6 = 0.33`.

→ Đóng góp = `0.10 × Home × 100`. (Dữ liệu thật Home ≈ 0.41 → ~4 điểm.)

---

## 7. Time — Áp lực thời gian  (CỘNG THÊM, trọng số 0.25, không chặn trần)

**Đo:** thời gian cho phép có đủ so với **công sức cần** không. Thiếu giờ → khó, tăng **vô hạn**.

**Bước 1 — ước lượng số lượt tối thiểu (estMoves):**
```
Với một thế cờ: estMoves = N − (số chu trình của hoán vị)
(N = tổng mảnh; lấy TRUNG BÌNH 16 lần mô phỏng trộn)
```
Chu trình: đi theo "mảnh ở ô này thuộc về ô kia" tới khi quay lại. Cụm dài k cần k−1 lượt.

**Ví dụ estMoves:**
- 3×3 (9 mảnh) trộn ngẫu nhiên ≈ 2–3 chu trình → `estMoves ≈ 9 − 2.5 = 6.5`.
- 5×5 (25 mảnh) ≈ 3 chu trình → `estMoves ≈ 25 − 3 = 22`.
- Có cụm ghép sẵn → nhiều mảnh đã đúng chỗ (chu trình dài 1) → `estMoves` giảm.

**Bước 2 — áp lực & cộng vào độ khó:**
```
requiredTime = estMoves × SEC_PER_MOVE        # SEC_PER_MOVE = 2.5 giây/lượt
áp_lực       = requiredTime / T               # T = thời gian cho phép (giây)
phần cộng    = W_time × áp_lực × 100           # W_time = 0.25
```

**Ví dụ (5×5, estMoves = 22):**

| Thời gian T | áp_lực = 22×2.5/T | phần cộng = 0.25×áp_lực×100 |
|---|---|---|
| 150s | `55/150 = 0.367` | **+9.2 điểm** |
| 90s | `55/90 = 0.611` | **+15.3 điểm** |
| 60s | `55/60 = 0.917` | **+22.9 điểm** |
| 30s | `55/30 = 1.833` | **+45.8 điểm** |

→ `requiredTime = estMoves × 2.5` cũng chính là **thời gian "vừa đủ" gợi ý** để set timer.

---

## 8. Ví dụ tính trọn vẹn một level (5×5)

Giả sử các tiêu chí:
```
Pieces = 0.80   Color = 0.55   Scatter = 0.33   Unmerged = 0.96   Home = 0.42
estMoves = 22   T = 150s
```

**base:**
```
base = 0.40×0.80 + 0.25×0.55 + 0.15×0.33 + 0.10×0.96 + 0.10×0.42
     = 0.320   + 0.1375   + 0.0495   + 0.096    + 0.042
     = 0.645
```

**Thời gian:**
```
áp_lực = 22×2.5 / 150 = 0.367
```

**Tổng:**
```
Độ khó = 100 × (0.645 + 0.25×0.367)
       = 100 × (0.645 + 0.0917)
       = 73.7  →  74%  →  "Rất khó"
```

Nếu rút thời gian xuống **60s**: `áp_lực = 0.917` → `Độ khó = 100×(0.645+0.229) = 87%`.

---

## 9. Phân mức theo điểm tổng

| Mức | Khoảng điểm |
|---|---|
| 🟢 Dễ | ≤ 40 |
| 🟡 Trung bình | 41 – 54 |
| 🟠 Khó | 55 – 71 |
| 🔴 Rất khó | ≥ 72 |

---

## 10. Hằng số chỉnh (trong `build_levels.py`)

```python
WEIGHTS = {"pieces": 0.40, "color": 0.25, "scatter": 0.15, "unmerged": 0.10, "home": 0.10}
SEC_PER_MOVE = 2.5     # giây/lượt
W_TIME       = 0.25    # trọng số áp lực thời gian (cộng thêm)
TRIALS       = 16      # số lần mô phỏng trộn
DEFAULT_TIME = 120     # giây mặc định nếu thiếu time_limit_sec
# Color: REF_DE = 25, REF_TEX = 45 (trong hàm color_sim)
```

Sau khi đổi hằng số: chạy lại `PYTHONUTF8=1 python build_levels.py` rồi bấm **Cập nhật Google Sheet**.
