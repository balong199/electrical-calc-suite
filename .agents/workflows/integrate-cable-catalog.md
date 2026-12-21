---
description: Tích hợp Master Cable Catalog (50+ mã cáp Biển/Bờ, Hạ/Trung/Cao/Siêu cao áp) + trình quét PDF bổ sung từ reference_library/02_catalogs/ vào toàn bộ Web App
---

# Quy trình Tích hợp Master Cable Catalog (v3.3)

## Bước 1: Nạp Database Cáp Chuẩn (`cable_catalog_master.json`) & Quét bổ sung `reference_library/02_catalogs/`
1. Nạp file `backend/app/data/cable_catalog_master.json` vào `backend/app/core/catalog_db.py` làm cơ sở dữ liệu lõi (gồm đầy đủ LS VINA 64/110kV Lead & CWS 240–2500 mm², ZTT Submarine 35/66/220kV, MV 22/35kV, EHV 500kV, LV 0.6/1kV).
2. Mở rộng `backend/app/core/library_ingestor.py` để quét thêm mọi file PDF/Excel catalog người dùng đặt trong `reference_library/02_catalogs/` (ví dụ LS VINA 220kV, CADI-SUN MV/LV, ABB Submarine), trích xuất bảng thông số (tiết diện, đường kính lõi, bề dày cách điện/vỏ, $R_{DC20}, R_{AC90}, C, L, X, I_{sc}, I_{cp}$) và tự động gộp vào `cable_catalog_master.json` (chống trùng lặp theo `id`).
3. Cung cấp API lọc thông minh:
   `GET /api/v1/catalog/cables?application=&voltage_class=&manufacturer=&screen_type=&search=`
   và nút **`POST /api/v1/catalog/cables`** cho phép người dùng tự thêm/lưu mã cáp mới (Custom Cable) ngay trên giao diện Web.

## Bước 2: Tích hợp Bộ Chọn Cáp (Cable Catalog Picker) vào Toàn bộ Các Workbook Liên quan
1. Xây dựng component dùng chung `CableCatalogPicker.tsx` hiển thị dạng bảng Excel có bộ lọc trực quan:
   - **Ứng dụng**: `[Tất cả | Cáp ngầm biển | Cáp ngầm bờ | Đường dây trên không]`
   - **Cấp điện áp**: `[Hạ thế 0.6/1kV | Trung thế 22–35kV | Cao thế 66–220kV | Siêu cao áp 500kV]`
   - **Hãng SX & Loại vỏ**: `LS VINA | ZTT | CADI-SUN | IEC Standard` × `Vỏ chì (Lead) | Sợi đồng (CWS) | Nhôm gợn sóng (CAS) | Giáp thép (GSW)`
2. Khi người dùng chọn 1 mã cáp trong `WB01, WB02, WB03, WB04, WB05, WB06, WB07`, hệ thống **tự động điền đầy đủ 100%** thông số hình học từng lớp (`d_c, t_cs, t_ins, t_is, t_metal_sheath, t_outer_sheath, OD`), thông số điện (`R_dc20, R_ac90, C, L, X, I_sc_1s`), và dòng mang tải (`chôn trực tiếp / trong ống / không khí / đáy biển`) vào đúng các ô nhập liệu của Sheet Excel, đồng thời **vẫn cho phép sửa tay từng ô** để customize.

## Bước 3: Double-Check 0 Lỗi & Cập nhật Online
1. Chạy `pytest -v` xác minh toàn bộ 50+ mã cáp load hợp lệ, không `NaN`, không trùng ID, tính toán `WB01–WB07` khi chọn thử ngẫu nhiên cáp 110kV LS VINA Lead/CWS, cáp biển ZTT 35/66/220kV và cáp LV 0.6/1kV đều khớp công thức IEC 60287 / IEC 60949.
2. Chạy `npm run build` (0 lỗi TypeScript), kiểm tra trình duyệt, rồi `git push` cập nhật bản Render và chạy lại `scripts/verify_online_deploy.py`.
