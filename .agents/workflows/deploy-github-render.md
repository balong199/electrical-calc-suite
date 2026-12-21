---
description: Chuẩn hóa cấu hình Production, kiểm thử cục bộ, đẩy code lên GitHub, triển khai lên Render (Blueprint) và chạy kiểm chuẩn Online
---

# Quy trình Tự động Đưa Hệ thống lên GitHub & Render (Có Kiểm chuẩn Online)

Thực hiện tuần tự 5 bước sau:

## Bước 1: Chuẩn hóa Code cho Môi trường Production (Render)
1. Kiểm tra `backend/requirements.txt`: xuất danh sách thư viện gọn sạch từ `backend/.venv` (chỉ giữ gói cần thiết: `fastapi`, `uvicorn[standard]`, `pydantic`, `numpy`, `scipy`, `openpyxl`, `xlrd`, `pypdf`, `python-docx`).
2. Kiểm tra CORS trong `backend/app/main.py`: đọc biến môi trường `ALLOWED_ORIGINS` (mặc định `*` hoặc tách dấu phẩy) để Frontend trên `*.onrender.com` gọi API không bị chặn CORS.
3. Kiểm tra biến API URL ở `frontend/`:
   - Đọc `process.env.NEXT_PUBLIC_API_URL`.
   - **Quan trọng trên Render**: `fromService.property: hostport` có thể trả về dạng `electrical-calc-backend.onrender.com` (không có `https://`). Hãy chuẩn hóa helper `getApiBaseUrl()` tự thêm `https://` nếu chuỗi không bắt đầu bằng `http://` hoặc `https://` (và fallback `http://127.0.0.1:8000` khi chạy local).
4. Kiểm tra dung lượng `reference_library/`: cảnh báo nếu có file PDF quá 50 MB (tránh lỗi giới hạn 100 MB/file của GitHub).

## Bước 2: Chạy Kiểm chuẩn Cục bộ (Pre-Deploy Gate)
1. Chạy `backend/.venv/Scripts/pytest.exe -v` (100% PASS).
2. Chạy `cd frontend && npm run build` (0 lỗi TypeScript / Build).
3. Kiểm tra `render.yaml` và `.gitignore` nằm đúng ở thư mục gốc.

## Bước 3: Đẩy Code lên GitHub
1. Kiểm tra `git status` và `gh auth status` (GitHub CLI).
   - Nếu đã đăng nhập `gh`: tự tạo repo mới (hoặc dùng remote hiện có), `git init`, `git add .`, `git commit -m "Deploy Electrical Calc Suite to Render"`, và `git push -u origin main`.
   - Nếu chưa đăng nhập GitHub trên máy: hướng dẫn người dùng chạy đúng 1 lệnh `gh auth login` (hoặc dán URL repo GitHub trống để Agent push lên).

## Bước 4: Triển khai lên Render bằng Blueprint (`render.yaml`)
1. Hướng dẫn người dùng 3 cú click trên https://dashboard.render.com (hoặc dùng Render CLI/API nếu đã có `RENDER_API_KEY`):
   - Bấm **New +** -> **Blueprint** -> chọn repo GitHub vừa đẩy lên -> bấm **Apply**.
   - Render sẽ tự động tạo đồng thời cả `electrical-calc-backend` và `electrical-calc-frontend` từ file `render.yaml`.
2. Xin người dùng 2 đường link live sau khi Render báo **Live** (ví dụ `https://electrical-calc-backend.onrender.com` và `https://electrical-calc-frontend.onrender.com`).

## Bước 5: Chạy Kiểm chuẩn Online (Post-Deploy Verification)
1. Chạy `backend/.venv/Scripts/python.exe scripts/verify_online_deploy.py --backend <URL_BACKEND> --frontend <URL_FRONTEND>`.
2. Chạy thêm bài test gọi trực tiếp 10 endpoint `POST /api/v1/calc/wb01..wb10` trên `<URL_BACKEND>` để xác nhận kết quả online khớp 100% với Golden Cases, không bị lỗi CORS, không `NaN`, không HTTP 500.
3. Nếu phát hiện lỗi nào trên bản online, tự sửa code -> `git push` để Render tự động re-deploy -> chạy lại kiểm chuẩn đến khi **ALL ONLINE CHECKS PASSED**.
