---
description: Nâng cấp WB01-WB09 chuẩn hóa IEC 60949 (PL5/PL6/PL7/PL8/PL9), bộ chọn tùy biến Cáp ngầm biển / Ngầm bờ / ĐZ trên không, liên kết chéo DAG và Double-Check 0 lỗi
---

# Quy trình Nâng cấp Tự động v3.2 (Cáp Ngầm Biển / Bờ / ĐZ Trên không + Ngắn mạch Lõi cáp)

Thực hiện tuần tự 4 bước theo `SPEC_CABLE_OHL_UNIFIED_V3_2.md`:

## Bước 1: Nâng cấp Backend (`catalog_db.py`, `dag_resolver.py`, `wb01..wb09`)
1. Thêm trường `route_type` (`onshore_cable | submarine_cable | overhead_line`) vào `ProjectContext` và cấu trúc phân đoạn tuyến của `WB06`/`WB07` (hỗ trợ tuyến hỗn hợp nhiều đoạn Biển + Bờ + Trên không).
2. Sửa triệt để 5 lỗi bảng tính mẫu tham chiếu (đồng bộ đường kính lõi với tiết diện `S`, sửa `beta = 234.5` cho đồng theo IEC 60949 Bảng I, bỏ link ngoài bị gãy, tính phi đoạn nhiệt chuẩn Mục 5.3/6.1 thay vì gán cứng `eps = 1.2`, bổ sung lực kẹp cáp IEC 61914 `kN/m`).
3. Nâng cấp `wb03_short_circuit.py` có đủ 4 tab tính toán chuẩn Excel:
   - `PL5_NganMach_LoiCap`: $I_{AD}$ tại `0.2s / 0.5s / 1.0s / 3.0s`, $	heta_{actual}$, $S_{\min}$, kiểm tra $t/S < 0.1$, câu kết luận tiếng Việt.
   - `PL6_NganMach_ManChan_Giap`: Mục 5.3 (sợi), Mục 6.1 (vỏ ống/chì/nhôm gợn sóng), và DNV-RP-F401 (cáp biển 3 lõi).
   - `PL9_DayNoiDat_va_KepCap`: Tiết diện dây nối đất (IEC 60949 / IEEE 80) + lực điện động kẹp cáp (IEC 61914).
   - `LienKet_WB`: Tự động lấy `S`, vật liệu và `theta_i` từ `WB02` (cáp) hoặc `WB09` (ĐZ trên không), cho phép Override trực tiếp.
4. Cập nhật `dag_resolver.py` đảm bảo khi thay `route_type`, `S`, hoặc `I_sc`, mọi WB hạ lưu (`WB01..WB10`) đều tự cập nhật không vòng lặp.

## Bước 2: Nâng cấp Giao diện Excel-Sheet Workbench (`frontend/`)
1. Thêm bộ chọn nhanh **`Loại tuyến: [Cáp ngầm bờ | Cáp ngầm biển | Đường dây trên không]`** ở thanh Ribbon trên cùng của `WB01, WB02, WB03, WB06, WB09`.
2. Dựng trang Phụ lục A4 cho `PL5_NganMach_LoiCap` (chuẩn hóa bố cục `DÒNG NGẮN MẠCH LÕI DẪN` theo IEC 60949, có ô nhập liệu màu vàng sửa trực tiếp, công thức KaTeX, bảng `0.2s / 0.5s / 1.0s / 3.0s`, biểu đồ đường cong $I_{AD}(t)$ & $	heta_{actual}(I_{req})$ bằng ECharts, và câu kết luận tự động).
3. Cho phép trong `WB06` (Tổn thất điện áp) và `WB07` (CSPK/SVG) mỗi dòng đoạn tuyến đều chọn được loại tuyến riêng (`Cáp biển`, `Cáp bờ`, hoặc `ĐZ trên không`) từ dropdown `CatalogDB`.

## Bước 3: Chạy Double-Check 0 Lỗi
1. Bổ sung Benchmark Tests (`Benchmark_Cu_300mm2_IEC60949`: `Cu 300 mm²` @ `0.5s / 1.0s / 3.0s`, `8.43 kA` & `39.64 kA`) và test chuyển đổi cả 3 loại tuyến (`onshore_cable`, `submarine_cable`, `overhead_line`) vào `backend/tests/test_golden_cases.py`.
2. Chạy `backend/.venv/Scripts/pytest.exe -v` (100% PASS) và `cd frontend && npm run build` (0 lỗi TypeScript).
3. Kiểm tra giao diện trên trình duyệt: đổi giữa 3 loại tuyến, gõ sửa tiết diện `S` và thời gian `t` ở `PL5` -> xác minh kết quả, biểu đồ và các WB liên quan nhảy số chính xác, 0 lỗi Console/Network, 0 `NaN`.

## Bước 4: Push GitHub & Kiểm chuẩn Online trên Render (nếu đã nối Git).
