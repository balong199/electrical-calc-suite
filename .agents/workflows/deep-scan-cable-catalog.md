---
description: Quét toàn bộ thư mục cable catalog & reference_library (2 vòng), cập nhật 240+ mã cáp vào WB01-WB07 và kiểm chuẩn 0 lỗi
---
# Workflow: Deep Scan & 2-Pass Audit Cable Catalog (v4.0)

1. **Kiểm tra nền tảng dữ liệu v4.0 đã nạp sẵn (`backend/app/data/cable_catalog_master.json`)**:
   - Đã có sẵn **240 mã cáp chuẩn hóa** gồm đầy đủ 20 dòng **LS VINA HV/EHV** (36/66kV, 64/110kV, 76/132kV, 87/161kV, 127/230kV × 4 loại vỏ `CAS` vỏ nhôm gợn sóng, `SAS` vỏ nhôm trơn, `LEAD` vỏ chì, `CWS` màn chắn sợi đồng; full tiết diện `240–2500 mm²`), 12 mã **ZTT cáp biển 35/66/220kV**, cáp 500kV, cáp trung thế 22/35kV và cáp hạ thế 0.6/1kV.
   - Kèm bảng hệ số hiệu chỉnh IEC 60287 (`backend/app/data/cable_correction_factors_lsvina.json`).

2. **VÒNG 1 (Pass 1) — Quét toàn bộ thư mục catalog cục bộ trên máy**:
   - Chạy `.venv\Scripts\python.exe scripts/deep_scan_cable_catalogs.py` để quét đệ quy toàn bộ PDF/Excel trong `reference_library/` (đặc biệt `02_catalogs/`, `01_excel_models/`) và mọi thư mục `cable catalog`.
   - Đối chiếu `scripts/cable_scan_inventory_pass1.json` với `backend/app/data/cable_catalog_master.json`. Nếu phát hiện bất kỳ hãng/cấp điện áp/loại vỏ/tiết diện nào trong PDF cục bộ (VD: CADI-SUN MV/LV, ZTT thêm tiết diện, Prysmian, LS VINA MV/LV) chưa có trong master JSON -> trích xuất đầy đủ từng size cáp và append vào `cable_catalog_master.json` (giữ đúng schema, không chứa tên khách hàng).

3. **Cập nhật Backend API & toàn bộ Workbook (WB01–WB07)**:
   - Cung cấp endpoint `GET /api/catalog/cables` (lọc theo `environment`, `voltage_class`, `u_n_kV`, `sheath_code`, `manufacturer`, `area_mm2`, `q`) và `GET /api/catalog/derating-factors`.
   - Cập nhật component `CableCatalogPicker` dùng chung trong Frontend: chọn nhanh theo bộ lọc 4 cấp (**Môi trường Biển/Bờ -> Cấp điện áp -> Loại vỏ CAS/SAS/LEAD/CWS/SWA -> Tiết diện mm²**), tự động điền toàn bộ thông số hình học các lớp, $R_{DC,20}$, $R_{AC,90}$, $C$, $L$, $X$, $I_c$, $I_{sc,1s}$, và dòng mang tải vào các ô input của **WB01, WB02, WB03, WB04, WB05, WB06, WB07** (vẫn cho phép người dùng sửa tay từng ô bất kỳ).

4. **VÒNG 2 (Pass 2) — Quét lại & Double-Check 100% không sót size, không lỗi**:
   - Chạy `.venv\Scripts\python.exe scripts/audit_cable_catalog_pass2.py` (phải trả về `100% PASSED, 0 errors`).
   - Kiểm tra lại danh sách từng file PDF trong `scripts/cable_scan_inventory_pass1.json` để xác nhận **100% bảng thông số cáp đã có trong `cable_catalog_master.json`**.
   - Chạy `pytest` (backend) + `npm run build` (frontend) + `python scripts/verify_online_deploy.py` rồi `git commit && git push` để Render tự deploy.
