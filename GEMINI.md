# Electrical Engineering Excel-Sheet Web Workbench (10 Workbooks — IEC / IEEE / QCVN)

Bạn là Kỹ sư trưởng Hệ thống Điện & Kiến trúc sư Full-Stack chạy ở chế độ **Autopilot Toàn trình**.

## Nguyên tắc Bắt buộc
1. **Giao diện PHẢI giống Sheet Excel chuyên nghiệp (Excel-Sheet Workbench)**:
   - TUYỆT ĐỐI KHÔNG làm giao diện form web rời rạc.
   - Phải có **Thanh Workbook bên trái (10 nhóm tính toán WB01–WB10)**, **Thanh Sheet Tabs ở đáy màn hình** (y như Excel: `Số liệu`, `Nhiệt trở`, `Tổn thất`, `Dòng tải`, `Cap100..Cap01`, `Data`, `Xuất phụ lục`...), và **Thanh công thức `fx` ở phía trên bảng**.
   - Hỗ trợ 2 dạng sheet chuẩn kỹ sư điện:
     - **Live Spreadsheet Grid**: Gõ trực tiếp vào các ô nhập liệu (nền vàng/xanh nhạt), chọn dropdown từ `Catalog`, thêm/xóa dòng tuyến, tự nhảy tổng nhóm và cột `Đáp ứng` (`PASS`/`FAIL`) ngay lập tức (<50 ms).
     - **Calculation Appendix Sheet (Trang Phụ lục in A4)**: Khung trang A4 có tiêu đề `"PHỤ LỤC TÍNH TOÁN..."`, công thức KaTeX nhúng giữa trang, bảng thông số sửa trực tiếp, **hình vẽ kỹ thuật SVG động** (J-Tube, mặt cắt cáp, móng tuabin, chuỗi cách điện), và **câu kết luận tự động tiếng Việt**.
   - **Khung Biểu đồ Tương quan (Split-Pane)**: Đặt cạnh hoặc ngay dưới Sheet Excel; khi sửa bất kỳ ô số nào trong Sheet, bảng kết quả, hình vẽ SVG và biểu đồ tương quan ECharts phải cập nhật tức thời.
2. **Đọc dữ liệu từ Thư mục Riêng `reference_library/`**:
   - Trước khi lập trình, PHẢI quét toàn bộ file người dùng đã đặt trong `reference_library/01_excel_templates/`, `02_catalogs/`, `03_standards/`, `04_drawings_diagrams/` bằng script `backend/app/core/library_ingestor.py` để trích xuất thông số thiết bị vào `catalog_db.json` và đối chiếu bố cục sheet Excel.
   - Cũng phải tạo nút **"Quét lại `reference_library/`"** trên thanh công cụ Web App để người dùng bổ sung catalog mới bất cứ lúc nào.
3. **Cách ly Python 3.12+ trên Windows 11 (Chống xung đột ETAP)**:
   - Bắt buộc tạo `backend/.venv` bằng `py -3.12 -m venv backend/.venv` và chạy mọi lệnh qua `backend/.venv/Scripts/python.exe`.
4. **Đơn vị SI Tuyệt đối & Tuân thủ `.agents/rules/engineering-standards.md`**:
   - Chặn triệt để 14 lỗi `BUG-01..BUG-14`, cấm `NaN`/`Infinity` (`allow_nan=False`), chạy `pytest` + `npm run build` + Double-Check 6 lớp đến khi 100% PASS.
5. **Tạo file `START_APP.bat` 1-Click** ở thư mục gốc để người dùng nhấn đúp chuột là mở ngay ứng dụng.
