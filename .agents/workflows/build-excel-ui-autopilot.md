---
description: Autopilot xây dựng Web App giao diện Excel-Sheet Workbench (10 Workbooks), tự đọc thư mục reference_library/, double-check 6 lớp và tạo START_APP.bat
---

# Quy trình Autopilot v3.0 (Excel-Sheet Workbench + Reference Library)

Thực hiện tuần tự 6 bước sau theo `SPEC_V3.md`, `GEMINI.md` và `.agents/rules/engineering-standards.md`:

## Bước 0: Quét Thư mục Tham chiếu Riêng (`reference_library/`)
1. Tạo `backend/.venv` bằng Python 3.12+ (`py -3.12 -m venv backend/.venv`) và cài: `fastapi`, `uvicorn`, `pydantic`, `numpy`, `scipy`, `openpyxl`, `xlrd`, `pypdf`, `python-docx`, `pytest`, `httpx`.
2. Viết `backend/app/core/library_ingestor.py` để quét:
   - `reference_library/01_excel_templates/` (đọc danh sách sheet, tiêu đề cột, thông số mẫu để giữ đúng bố cục quen thuộc của kỹ sư).
   - `reference_library/02_catalogs/` (trích xuất bảng thông số cáp/dây dẫn/MBA/SVL bổ sung vào `catalog_db.json` bên cạnh dữ liệu nền chuẩn từ `SPEC_V3.md`).
   - `reference_library/03_standards/` (lưu danh mục tiêu chuẩn & đường dẫn tham chiếu).
   - `reference_library/04_drawings_diagrams/` (phục vụ tĩnh qua API `/api/v1/assets/drawings/` để hiển thị trong các trang Phụ lục A4).
3. Tạo API `POST /api/v1/library/rescan` để người dùng bấm cập nhật lại thư mục bất cứ lúc nào từ giao diện Web.

## Bước 1: Xây dựng Lõi Dữ liệu & 10 Calculation Engines (Backend)
Triển khai `project_schema.py`, `dag_resolver.py`, `standards_db.py`, `catalog_db.py` và 10 engines (`wb01`..`wb10`) theo 4 cụm (`[WB01–03]`, `[WB04–05]`, `[WB06–08]`, `[WB09–10]`).
- Mỗi Workbook API cung cấp:
  - `POST /api/v1/calc/{wb_id}`: trả về dữ liệu dạng **Sheet Tabs** (gồm bảng lưới + trang Phụ lục A4 + công thức `fx` từng ô + câu kết luận tiếng Việt + đánh giá Đạt/Không đạt + gợi ý 3 cấp).
  - `POST /api/v1/sweep/{wb_id}`: trả về mảng dữ liệu vẽ biểu đồ tương quan thời gian thực.
  - `POST /api/v1/export/{wb_id}?format=xlsx|docx`: xuất file Excel có công thức thật hoặc phụ lục Word chuẩn in A4.
- Viết `backend/tests/test_golden_cases.py` kiểm chứng đủ 10 Golden Cases ở Mục 4 của `SPEC_V3.md` và chạy `pytest -v` đến khi 100% PASS.

## Bước 2: Dựng Giao diện Web "Excel-Sheet Workbench" (Frontend Next.js 15)
1. **Khung ứng dụng giống Excel**:
   - Cạnh trái (có thể thu gọn): Danh sách 10 Workbooks (`WB01`–`WB10`) có chấm trạng thái (`Xanh/Vàng/Đỏ/Cần tính lại`).
   - Thanh công cụ trên cùng (Ribbon gọn): `Dự án mới` | `Mở/Lưu project.json` | `Quét lại reference_library/` | `Tính lại toàn bộ` | `Bật/Tắt khung Biểu đồ` | `Xuất Excel (.xlsx)` | `Xuất Phụ lục Word (.docx)` | `In A4`.
   - Thanh **`fx` Formula Bar**: Hiển thị tọa độ ô đang chọn + công thức KaTeX + giá trị thế số cụ thể.
   - Cạnh dưới cùng: **Thanh Sheet Tabs giống hệt Excel** (màu tab nổi bật cho sheet đang mở, ví dụ `Số liệu | Nhiệt trở | Tổn thất | Dòng tải | Ngắn mạch | SVL | Catalog | Xuất phụ lục`).
2. **2 Component Sheet Chuẩn**:
   - `ExcelGridSheet.tsx`: Bảng lưới Excel mật độ cao, gộp header nhiều tầng, tô màu ô nhập liệu (vàng/xanh nhạt), sửa trực tiếp trên ô (Enter/Tab di chuyển như Excel), dropdown chọn nhanh từ `Catalog`, nút `+ Thêm dòng / + Thêm tuyến`, tự cập nhật tổng nhóm & cột `PASS/FAIL` tức thời.
   - `AppendixA4Sheet.tsx`: Trang Phụ lục tính toán đóng khung A4 (viền xanh/xám giống Page Break Preview của Excel), nhúng công thức KaTeX giữa trang, ô nhập liệu ngay trên dòng thông số, **hình vẽ kỹ thuật SVG động** (hoặc ảnh từ `04_drawings_diagrams/`), bảng tóm tắt kết quả và câu kết luận tiếng Việt tự động.
3. **Khung Biểu đồ Tương quan Trực tiếp (`CorrelationDock.tsx`)**:
   - Split-pane bên phải (kéo thả độ rộng được), vẽ toàn bộ biểu đồ tương quan của Workbook hiện tại bằng **Apache ECharts**, tự động cập nhật ngay khi người dùng sửa bất kỳ ô nào bên Sheet Excel.

## Bước 3: Tự động Double-Check 6 Lớp (Mục 5 của SPEC_V3.md)
1. Pydantic validation & mã lỗi 422 tiếng Việt.
2. Edge-case & `allow_nan=False` stress-test (`P=0`, `I_sc=0`, `t/S>0.1`, dòng tiền toàn âm).
3. Stress-test 12 kịch bản cố ý gây lỗi (`TH1–TH10`, `OPGW-57 @ 0.5s`, `TB1 @ 1.0s`).
4. Đồng bộ OpenAPI TypeScript types & `npm run build` 0 lỗi.
5. Kiểm tra DAG không vòng lặp & cập nhật đúng các Workbook hạ lưu.
6. Kiểm tra Playwright E2E trên cả 10 Workbooks: sửa thử ô trên lưới Excel -> kiểm tra kết quả & biểu đồ cập nhật -> 0 lỗi Console/Network -> kiểm tra file `.xlsx` xuất ra có 0 lỗi công thức.

## Bước 4: Tạo 1-Click Launcher (`START_APP.bat`)
Tạo `START_APP.bat` ở thư mục gốc để người dùng nhấn đúp chuột là khởi chạy Backend (cổng 8000), Frontend (cổng 3000) và tự mở trình duyệt tại `http://localhost:3000`.
