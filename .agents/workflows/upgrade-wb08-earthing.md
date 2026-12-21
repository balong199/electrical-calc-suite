---
description: Nâng cấp WB08 (Tiếp địa Tuabin Trên bờ + Gần bờ + Ngoài khơi & TBA), thêm hình vẽ SVG động, biểu đồ tương quan và Double-Check 0 lỗi
---

# Quy trình Nâng cấp Tự động WB08 (v3.1)

Thực hiện tuần tự 4 bước theo `SPEC_WB08_V3_1.md`:

## Bước 1: Nâng cấp Backend Engine (`backend/app/engines/wb08_earthing.py`)
1. Bổ sung đầy đủ 4 chế độ tính toán độc lập (tùy biến 100% mọi tham số đầu vào):
   - `onshore_ring_square_grid`: Vòng móng + Lưới vuông có xét điện trở tương hỗ $R_m$ (Schwarz IEEE 80 Eq. 53) + cọc/giếng sâu (đã sửa `-0.15*L/W` và `LN(8*L/d)-1`) + kiểm tra $U_{tx}, U_b$ (IEEE 80-2013) + OEM $\le 10\ \Omega$.
   - `nearshore_high_pile`: Đài cọc cao (chọn BTCT có lớp bê tông bảo vệ $ho_{conc}$ hoặc Cọc ống thép), tự động tính đồng thời Triều kiệt ($h_0 = 0	ext{ m}$) và Triều cường ($h_0 = h_{\max}$), kèm cảnh báo ăn mòn điện hóa nếu chọn đồng trần trong nước mặn.
   - `offshore_monopile_jacket`: Monopile hoặc Jacket ($N_{leg}$ chân) có hệ số sơn phủ $f_{bare}$ (DNV-RP-B401), tính GPR bề mặt biển, dây nối đẳng thế IEEE 80 Eq. 37 và kiểm tra tương thích GACP.
   - `substation_ieee80`: Tiếp địa TBA chuẩn IEEE 80-2013.
2. Tạo API `/api/v1/sweep/wb08` hỗ trợ quét biến: bước lưới $D$ (Onshore), mực nước triều $h_0$ (Nearshore), chiều sâu nước & $f_{bare}$ (Offshore).

## Bước 2: Nâng cấp Giao diện Excel-Sheet Workbench cho WB08 (`frontend/`)
1. Tạo đủ **5 Sheet Tabs ở cạnh dưới** của WB08:
   `1_Do_Wenner_2Lop` | `2_Onshore_Vong_LuoiVuong` | `3_Nearshore_BaiTrieu` | `4_Offshore_Monopile_Jacket` | `5_TBA_va_TongHop`
2. Thiết kế giao diện cực kỳ dễ hiểu, dễ đọc, dễ thao tác:
   - Mọi ô nhập liệu tô màu vàng/xanh nhạt, có đơn vị rõ ràng, có ghi chú gợi ý (tooltip tiếng Việt) giải thích ý nghĩa vật lý của từng thông số.
   - Tích hợp **3 hình vẽ SVG kỹ thuật động** (Mặt bằng Vòng + Lưới vuông cho Onshore; Mặt cắt Đài cọc cao + Mực triều cho Nearshore; Mặt cắt Monopile/Jacket + Anode GACP cho Offshore) tự co giãn theo số liệu nhập.
   - Khung biểu đồ tương quan ECharts đặt ngay cạnh sheet, cập nhật tức thời (<50 ms) khi gõ sửa ô số.
   - Câu kết luận tự động tiếng Việt + gợi ý khắc phục 3 cấp khi có mục `FAIL` hoặc cảnh báo ăn mòn.

## Bước 3: Double-Check Toàn diện (0 Lỗi)
1. Bổ sung 3 Golden Test Cases mới (Onshore Ring+SquareGrid, Nearshore Low/High Tide, Offshore Monopile) + Edge-Case tests (`h_water = 0`, `N_rods = 0`, `f_bare = 0.1`, chọn đồng trần ở biển -> bật cảnh báo) vào `backend/tests/test_golden_cases.py`.
2. Chạy `backend/.venv/Scripts/pytest.exe -v` (100% PASS) và `cd frontend && npm run build` (0 lỗi TypeScript).
3. Kiểm tra giao diện WB08 trên trình duyệt (0 lỗi Console/Network, không `NaN`/`Infinity`, biểu đồ & hình SVG nhảy đúng khi đổi số).

## Bước 4: Đẩy cập nhật lên GitHub (nếu đã nối Git) để Render tự động re-deploy và chạy lại `scripts/verify_online_deploy.py`.
