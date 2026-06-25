# JIGSAW_TOOL

Bộ công cụ game xếp hình (Jigsaw) + chấm độ khó level.

## Trang chính
- **[home.html](home.html)** — 🏠 Trang chủ gom tất cả công cụ.
- **[generator.html](generator.html)** — ✨ Tạo level theo độ khó chỉ định (ảnh + độ khó + số lượng → cách sắp xếp, chơi thử, tải JSON).
- **[lv10.html](lv10.html)** — Phân tích tổ hợp & độ khó của Level 10, chơi thử (trang **tĩnh**, share được).
- **[index.html](index.html)** — Game Jigsaw (kéo cả khối, ghép dính, tool chấm độ khó).
- **[levels.html](levels.html)** — Bảng ~120 level: ảnh + lưới + thời gian + độ khó (đồ thị, tooltip phân tích).
- **[map30.html](map30.html)** — Map 30×30 (cho vui).

## Tài liệu
- **[TINH_DO_KHO.md](TINH_DO_KHO.md)** — cách tính độ khó từng trọng số, kèm ví dụ.

## Công cụ build (cần Python + Pillow + gspread)
- `build_levels.py` — sinh `levels-data.js` từ CSV + ảnh (giải nén từ zip tài sản, không kèm trong repo).
- `sheet_server.py` — server nhỏ đẩy dữ liệu lên Google Sheet.

## Chơi online (GitHub Pages)
Bật **Settings → Pages → branch `main`** rồi mở `https://<user>.github.io/JIGSAW_TOOL/lv10.html`.
