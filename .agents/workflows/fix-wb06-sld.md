---
description: Sửa triệt để lỗi tràn số đơn vị m/km trong WB06 và thay thế Sơ đồ 1 sợi (SLD) theo chuẩn Excel tuyến phân nhánh tự động cập nhật 100% nút/tuyến
---
# Workflow: WB06 SLD Excel-Style & BFS Unit Fix (v4.1)

1. **Tích hợp Engine BFS đa tuyến mới (`backend/app/engines/wb06_feeder_bfs.py`)**:
   - Thay thế hàm tính trào lưu WB06 hiện tại bằng `solve_wb06_network(...)`.
   - Thêm nút chọn đơn vị chiều dài `m / km` ngay trên thanh tiêu đề bảng `Biên tập Sơ đồ Tuyến phân nhánh` (giá trị `auto_detect_meters=True` luôn tự động bảo vệ khi người dùng nhập mét như `7974` mà quên đổi đơn vị, chấm dứt hoàn toàn lỗi tràn số `e+105%` và `Ic = 67,121 A`).
   - Định dạng lại toàn bộ KPI và bảng kết quả bằng số thập phân chuẩn (`2–4` chữ số sau dấu phẩy), không hiển thị chuỗi khoa học `2.0980713054442598e+105`.

2. **Tích hợp Component Sơ đồ 1 sợi chuẩn Excel (`frontend/src/components/wb06/Wb06FeederSLD.tsx`)**:
   - Gắn `Wb06FeederSLD` vào cả **khung xem trước bên phải** và **tab `Sơ đồ 1 sợi (SLD)`** ở dưới cùng.
   - Đảm bảo **mọi thay đổi** ở `Mã tuyến`, `Từ nút`, `Đến nút`, `Loại tuyến`, `CatalogDB`, `L`, `P_phát`, `Cosφ`, `Nhiệt độ` đều gọi lại `solve_wb06_network` và cập nhật lại toàn bộ các tuyến/nút trên SLD ngay lập tức (<50ms), **không bỏ sót bất kỳ nhánh rẽ hay tuyến độc lập nào**.
   - Hiển thị đầy đủ như ảnh Excel mẫu: đường trục ngang phân màu theo loại tuyến, khối thông số trên từng đoạn (`ΔQ`, `ΔP`, `Loại dây`, `L`, `ΔU`, `ΔU%` màu đỏ, `I / I_cp`, `Ic`), khối nút tua bin màu xanh (`TS1 / WTG1`) kèm 5 dòng (`Cosφ`, `P`, `Q`, `S`, `U_đm`, `U_nút pu`) bên dưới, và khung tổng cuối mỗi tuyến (`ΣΔU%`, `ΣΔQ`, `ΣΔP`, `ΣIc`, `PASS/FAIL`), có nút **Phóng to toàn màn hình** và **Tải SVG**.

3. **Kiểm chuẩn 2 bài toán thực tế & Deploy**:
   - Chạy `.venv\Scripts\python.exe scripts/verify_wb06_sld_bfs.py` (phải PASS 100% cả Case A 5 tuyến cáp biển 35kV và Case B tuyến TS1–TS5).
   - Chạy `pytest`, `npm run build`, kiểm tra trực tiếp trên trình duyệt tại WB06, sau đó `git add -A && git commit -m "fix(wb06): multi-feeder Excel SLD live sync & m/km BFS divergence guard" && git push`.
