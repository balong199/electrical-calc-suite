# Đặc tả Kiến trúc v3.0: Web App Bảng tính Kỹ thuật Điện theo Concept Excel Sheet + Thư mục Tham chiếu Riêng (Google Antigravity)

Bản đặc tả v3.0 này thiết kế lại hoàn toàn trải nghiệm giao diện theo đúng **Concept Bảng tính Kỹ thuật Excel (Excel-Sheet Workbench)** mà kỹ sư điện quen dùng — kết hợp **bố cục sheet Excel sống + trang Phụ lục tính toán in A4 + hình vẽ kỹ thuật SVG + biểu đồ tương quan cập nhật tức thời** — và cho phép **Google Antigravity tự động đọc trực tiếp các file Excel mẫu, Catalog PDF và Tiêu chuẩn từ thư mục riêng `reference_library/`**.

---

## 1. Triết lý Giao diện v3.0: "Excel Engineering Workbench"

Thay vì giao diện form web rời rạc khó theo dõi, mỗi nhóm tính toán trên Web App hoạt động **y như một Workbook Excel chuyên nghiệp**:

1. **Thanh chuyển Nhóm Tính toán (10 Workbooks ở cạnh trái)**:
   - `WB01` Thông số Cáp & Đường dây (`M01`)
   - `WB02` Dòng mang tải & Nhiệt Cáp ngầm / J-Tube (`M02`)
   - `WB03` Ngắn mạch Nhiệt & Lực kẹp Cáp / Cáp biển (`M03`)
   - `WB04` Điện áp Cảm ứng Vỏ cáp & SVL (`M04`)
   - `WB05` Quá độ Đóng cắt 500/220/35kV (TRV, RRRV, TOV, CSV, CLR, MOV, TBA) (`M05`)
   - `WB06` Tổn thất Điện áp, Công suất & Trung tính 35kV (`M06`)
   - `WB07` Cân bằng CSPK & Tối ưu SVG tại POC (`M07`)
   - `WB08` Tiếp địa Trạm biến áp & Móng Tuabin Gió (`M08`)
   - `WB09` Đường dây Tải điện Trên không 22–500kV (5 hạng mục) (`M09`)
   - `WB10` Kinh tế – Tài chính NLTT & DPPA 6 Cấu hình (`M10`)

2. **Thanh Sheet Tabs ở đáy màn hình (giống hệt Excel)**:
   Mỗi Workbook có đúng các tab sheet quen thuộc ở cạnh dưới màn hình, ví dụ:
   - **WB02–WB04 (Cáp ngầm)**: `Số liệu` | `Nhiệt trở` | `Tổn thất` | `Dòng tải` | `Ngắn mạch lõi & vỏ` | `Điện áp cảm ứng & SVL` | `Hệ số tương hỗ` | `Catalog` | `Xuất phụ lục`
   - **WB06 (Tổn thất ĐZ/Cáp)**: `Drop voltage (Tuyến)` | `Trung tính 35kV (Ic)` | `Công thức` | `Data`
   - **WB07 (CSPK / SVG)**: `Data` | `MBA_Tuabin` | `Cap100` | `Cap90` ... `Cap01` | `Tính Q tại POC`
   - **WB08 (Tiếp địa)**: `Đo Wenner 2 lớp` | `WTG 1.1..1.7` | `TBA IEEE 80` | `Tổng hợp 7 TB` | `Bảng vật liệu`
   - **WB09 (ĐZ Trên không)**: `0_Tổng hợp` | `1_Phát nóng` | `2_OPGW` | `3_Ứng suất Độ võng` | `4_Cách điện Phụ kiện` | `5_Nối đất ĐZ` | `6_Tra cứu`

3. **Thanh Công thức (`fx` Formula Bar) & Tô màu ô chuẩn Excel**:
   - **Ô nền vàng nhạt / xanh nhạt chữ xanh đậm**: Ô nhập tay trực tiếp ngay trên bảng (nhấn gõ số hoặc chọn dropdown từ `Catalog`).
   - **Ô nền trắng chữ đen**: Ô công thức tự tính lại tức thời (<50 ms) ngay khi bạn đổi bất kỳ ô nhập liệu nào.
   - **Ô trạng thái (`Đáp ứng`)**: Tự động tô **Xanh (`PASS / ĐẠT`)**, **Vàng (`CẢNH BÁO`)**, **Đỏ (`FAIL / KHÔNG ĐẠT`)**.
   - **Thanh `fx` phía trên bảng**: Click vào bất kỳ ô kết quả nào sẽ hiện ngay công thức toán học chuẩn (KaTeX) + giá trị thế số cụ thể của ô đó.

4. **2 Dạng Hiển thị Sheet Chuẩn Kỹ sư Điện**:
   - **Dạng 1 — Lưới Bảng Tính Excel Sống (Live Spreadsheet Grid)**: Có tiêu đề gộp nhiều tầng (`Dây dẫn`, `Thông số NSX`, `ΔU (V / % / total %)`, `ΔP (kW / %)`), dải phân nhóm màu (`Line 1`, `MBA T1`, `Tuyến 1..10`), nút `+ Thêm dòng / + Thêm tuyến`, tự động tính tổng nhóm và trạng thái từng dòng.
   - **Dạng 2 — Trang Phụ lục Tính toán Chuẩn In A4 (Calculation Appendix Sheet)**: Bố cục đóng khung trang A4 (có nút `In / Xuất PDF / Xuất Word / Xuất Excel`), gồm: Tiêu đề `PHỤ LỤC TÍNH TOÁN...` $\to$ Công thức toán KaTeX nhúng ngay giữa trang $\to$ Bảng thông số `Ký hiệu | Giá trị (sửa trực tiếp) | Đơn vị | Diễn giải` $\to$ **Hình vẽ kỹ thuật SVG động** (mặt cắt cáp/J-Tube/hào cáp/móng tuabin/chuỗi cách điện) $\to$ Bảng kết quả tóm tắt (`1s | 3s`) $\to$ **Câu kết luận tự động tiếng Việt** (tự đổi văn bản khi kết quả chuyển từ Đạt sang Không đạt).

5. **Khung Biểu đồ Tương quan & Hình vẽ Trực tiếp (Split-Pane bên phải / bên dưới)**:
   - Có nút kéo chia đôi màn hình (Trái: Sheet Excel đang nhập liệu | Phải: **Biểu đồ tương quan ECharts + Hình vẽ mặt cắt SVG**).
   - Khi bạn sửa bất kỳ ô nào bên Sheet Excel (ví dụ đổi chiều dài đoạn cáp, đổi $\rho_{đất}$, đổi tốc độ gió $v$, đổi tiết diện dây), **cả bảng số, câu kết luận, hình vẽ SVG và đường cong trên biểu đồ tương quan đều cập nhật trực tiếp ngay lập tức**.

---

## 2. Cơ chế Thư mục Tham chiếu Riêng (`reference_library/`)

Ứng dụng được thiết kế có một thư mục độc lập `reference_library/` ngay trong dự án để bạn **chủ động thả toàn bộ file Excel mẫu, Catalog PDF, Tiêu chuẩn PDF và Hình vẽ CAD/PNG** vào đó:

```text
D:\electrical-calc-suite\
├── reference_library/                 # THƯ MỤC RIÊNG CỦA BẠN (ANTIGRAVITY TỰ ĐỌC)
│   ├── 01_excel_templates/            # Thả 10 file Excel mẫu vào đây để đối chiếu layout & công thức
│   ├── 02_catalogs/                   # Thả PDF Catalog (ZTT, LS VINA, CADI-SUN, ABB, MBA, CSV, OPGW...)
│   ├── 03_standards/                  # Thả PDF Tiêu chuẩn (QCVN 26:2025, TT 05/2025, IEC, IEEE...)
│   └── 04_drawings_diagrams/          # Thả ảnh/SVG sơ đồ (J-Tube, hào cáp, móng tuabin, cột BTLT...)
├── backend/                           # Python 3.12+ (.venv cục bộ, tránh xung đột ETAP)
│   └── app/
│       ├── core/
│       │   ├── library_ingestor.py    # Script tự quét reference_library/ -> cập nhật catalog_db.json & standards_db.json
│       │   ├── project_schema.py      # ProjectContext thống nhất (liên kết 10 Workbooks)
│       │   ├── dag_resolver.py        # Tự động đánh dấu & tính lại các Workbook liên quan
│       │   ├── standards_db.py        # Dữ liệu tiêu chuẩn IEC / IEEE / QCVN / TT 05 & TT 12/2025
│       │   └── catalog_db.py          # Dữ liệu thiết bị trích từ reference_library/02_catalogs/
│       └── engines/                   # 10 Engine tính toán thuần SI (đã sửa 14 lỗi BUG-01..BUG-14)
├── frontend/                          # Next.js 15 + TypeScript + AG Grid / TanStack Table + ECharts + KaTeX
└── START_APP.bat                      # Nhấn đúp chuột để mở App trên Windows 11
```

* **Đồng bộ Catalog tự động**: Ngay trên thanh công cụ Web App có nút **"Quét lại `reference_library/`"**. Khi có dự án mới với hãng cáp/tuabin/MBA mới, bạn chỉ cần thả file PDF/Excel vào `reference_library/02_catalogs/` rồi bấm nút này để nạp vào danh mục dropdown `Catalog` của ứng dụng.

---

## 3. Đồ thị Liên kết 10 Nhóm Tính toán & Kiểm soát 14 Lỗi Công thức

### 3.1. Luồng Truyền Tham số Tự động giữa 10 Workbooks (DAG)

```mermaid
graph TD
    REF["reference_library/: Excel mẫu, Catalog PDF, Tiêu chuẩn PDF, Hình vẽ"]
    PC["ProjectContext: Un, Um, f, Isc_3p, Isc_1p, Ik2E, X/R, T_amb, rho_soil, rho_T"]

    REF -->|"library_ingestor.py"| DB["CatalogDB & StandardsDB"]
    DB --> WB01["WB01: Thông số Cáp & ĐZ (R, X, C, Zc, tau, Qc)"]
    PC --> WB01

    WB01 --> WB02["WB02: Dòng tải Cáp & J-Tube (IEC 60287, f1 IEC 60502-2)"]
    WB01 --> WB03["WB03: Ngắn mạch Lõi/Vỏ/Giáp & Kẹp cáp (IEC 60949, DNV-RP-F401, IEC 61914)"]
    WB02 -->|"theta_i"| WB03
    WB01 --> WB04["WB04: Điện áp cảm ứng & SVL (IEEE 575)"]
    WB02 -->|"I_load"| WB04

    WB01 --> WB05["WB05: Quá độ 500/220/35kV (TRV, RRRV, TOV, CSV, CLR, MOV, TBA)"]
    WB04 --> WB05

    WB01 --> WB06["WB06: Tổn thất Điện áp BFS & Trung tính cách ly 35kV (Ic > 10A)"]
    WB02 -->|"I_amp"| WB06
    WB06 -->|"Delta_P, Delta_Q, Qc"| WB07["WB07: CSPK & Tối ưu SVG tại POC (TT 05/2025)"]

    PC --> WB08["WB08: Tiếp địa TBA & Móng Tuabin (IEEE 80-2013, IEC 61400-24)"]
    WB03 -->|"k_r phân dòng"| WB08

    PC --> WB09["WB09: ĐZ Trên không 22-500kV (Phát nóng, OPGW, Cardano, Cách điện, Nối đất)"]
    DB --> WB09

    WB06 -->|"Delta_P% -> k_loss"| WB10["WB10: Tài chính NLTT & DPPA 6 Cấu hình (IRR/FIRR/EIRR/LCOE)"]
    WB07 -->|"CAPEX SVG"| WB10
```

### 3.2. Danh mục 14 Lỗi Đã Kiểm toán từ Excel/PDF Gốc (Bắt buộc Chặn trong Code)

1. **`BUG-01` (WB02 — `DONG TAI_CAP.xls`)**: $W_d$ phải dùng $U_0 = U_n \cdot 1000/\sqrt{3}$ (**Volt**), tránh sai $10^6$ lần.
2. **`BUG-02` (WB04 — `DONG TAI_CAP.xls`)**: Điện áp cảm ứng phẳng phải dùng $\omega \cdot 2\times 10^{-4}\text{ H/km}$ (IEEE 575), không gán `1`.
3. **`BUG-03` (WB03 — IEC 61914)**: Lực kẹp cáp $F_{trefoil} = 0.1732\times 10^{-3} i_p^2 / S_{phase}\text{ (kN/m)}$, $F_{flat} = 0.20\times 10^{-3} i_p^2 / S_{phase}\text{ (kN/m)}$ ($i_p$ kA, $S$ m).
4. **`BUG-04` (WB03 — IEC 60949 & DNV-RP-F401)**: Tách rõ Mục 5.3 (sợi, $S_{1wire}$) vs Mục 6.1 (vỏ ống, đa thức $M$); tra động $\sigma_2, \rho_2, \sigma_3, \rho_3$ từ `CatalogDB`; hỗ trợ phân dòng $G(\theta_i)$ và $Z(\theta_i)$.
5. **`BUG-05` (WB06 — `Kiem tra ton that...`)**: $\alpha_{Cu}=0.00393, \alpha_{Al}=0.00403$ (không dùng `0.0004`) ở $T_{op}$ thực tế; giải **Backward/Forward Sweep (BFS)** có $\Pi$-model ($B/2$).
6. **`BUG-06` (WB06 — Trung tính 35kV)**: Tính $I_c = 3\omega C_0 U_{ph} L$ toàn lưới (GĐ1+GĐ2); cảnh báo đỏ khi $I_c > 10\text{ A}$ (QCVN 26:2025/BCT); kiểm tra nối đất/màn chắn bằng chạm đất kép $I_{k2E}$.
7. **`BUG-07` (WB07 — `CSPK Kỳ Anh K85`)**: Cấm cộng đúp $Q_{sau MBA}$ tại đoạn 3.4; tính động từ cấu trúc tuyến.
8. **`BUG-08` (WB07 — `CSPK 4 đoạn 3x630mm2`)**: Khóa chặt `cable_id` với `CatalogDB` (tránh hụt `+10.20 MVAr` dung kháng do gán nhầm dây trên không).
9. **`BUG-09` (WB08 — `Bang tinh tiep dia tuabin TH`)**: Sửa dấu `-0.15*(L/W)+5.5` (Schwarz), sửa ngoặc `LN(8*L/d)-1` (giếng khoan sâu, giảm sai số `13.0%`), gắn đúng địa chất từng tuabin (`TB3–TB5`), kiểm tra đồng thời `OEM ≤ 10 Ω`, `< 4 Ω`, và `Em ≤ Utx, Es ≤ Ub` (IEEE 80-2013).
10. **`BUG-10` (WB08 — `earthing caculation (1).xls`)**: Chuẩn IEEE 80-2013: $h_0 = 1.0\text{ m}$, $K_i = 0.644 + 0.148n$, tường minh $S_f \cdot D_f$.
11. **`BUG-11` (WB09 — Phát nóng ĐZ)**: Đúng $R_{20}=0.1182\ \Omega/\text{km}$ cho `ACSR 240/32`; nội suy $\lambda_{air}(T_{film})$ và hiệu chỉnh cao độ $H_e$ (IEEE 738).
12. **`BUG-12` (WB09 — OPGW)**: Quét 6 kịch bản $(t, k_p)$, tính $t_{\max}$, gợi ý nâng cấp `OPGW-70`.
13. **`BUG-13` (WB09 — Ứng suất Độ võng)**: Giải nghiệm dương bậc 3 bằng **Cardano** (sai số $< 10^{-12}$), tự động chuyển trạng thái cơ sở khi $L \ge L_{3k}$, tính động $p_2$ theo đường kính $d$.
14. **`BUG-14` (WB10 — Tài chính DPPA)**: Tách tuyệt đối `FCFF` (Project FIRR), `FCFE` (Equity FIRR), `ECF` (EIRR, `SCF=0.90`); giải IRR bằng Bisection/Brent (trả `null` + cảnh báo nếu không hoàn vốn, cấm `NaN`).

---

## 4. Quy chuẩn Bảng Kiểm chứng Số học (10/10 Golden Cases Đã Xác minh)

Mọi Engine trong `backend/tests/test_golden_cases.py` bắt buộc vượt qua 10 ca kiểm chứng chuẩn đã xác minh bằng Python:

| Workbook | Ca kiểm chứng chuẩn | Kết quả Đã xác minh | Sai số cho phép |
| :---: | :--- | :--- | :---: |
| **WB01** | Cáp ngầm 500kV Ninh Sơn ($10.07\text{ km}\times 2$) | $C_1 = 0.1893\ \mu\text{F/km}$, $Z_c = 28.68\ \Omega$, $Q_c = 299.47\text{ MVAr}$ | $< 0.2\%$ |
| **WB02** | Tổn thất điện môi 220kV ($C=0.2\ \mu\text{F/km}$) | $W_d = 1.0137\text{ W/m}$ (sửa lỗi $10^{-6}$) | $< 0.2\%$ |
| **WB03** | ZTT `3x300` Pb + Kẹp cáp IEC 61914 ($80\text{ kA}, 0.1\text{ m}$) | $I_{AD,Cu}=42.925\text{ kA}$, $I_{SC,Pb}=10.32\text{ kA}$, $F_{trefoil}=11.08\text{ kN/m}$ | $< 0.5\%$ |
| **WB04** | SVL 500kV ($L_{sec}=0.45\text{ km}, \rho=100$) | $D_e = 931.3\text{ m}$, $E_{s,norm}=91.9\text{ V}$, $E_{s,fault}=4.89\text{ kV}$ | $< 1.0\%$ |
| **WB05** | Vầng quang 500kV (`ACSR 400/51`, $n=3$) & TRV | $E_{rms} = 16.83\text{ kV/cm} \le 18.90$; $\text{TRV} = 788.1\text{ kV}_p \le 817$ | $< 0.5\%$ |
| **WB06** | Trung tính cách ly 35kV Thăng Hưng | $I_{c,tot} = 10.78\text{ A}$ ($9.41\text{ A}$ cáp + $1.37\text{ A}$ ĐZ) $\to$ cảnh báo $>10\text{ A}$ | $< 0.5\%$ |
| **WB07** | Chênh lệch $Q_c$ 4 đoạn `3x630mm2` Kỳ Anh | $\Delta Q_c = +10{,}200.89\text{ kVAr}$ (`11,451.86` vs `1,250.97`) | $< 0.1\%$ |
| **WB08** | Tiếp địa `TB1` Thăng Hưng + Giếng khoan sâu | $U_{tx,50}=459.3\text{ V}$, $U_{b,50}=1{,}489.2\text{ V}$; sửa ngoặc $R_{well} = 68.73\ \Omega$ | $< 0.5\%$ |
| **WB09** | Cardano `ACSR 120/19` & `OPGW-57/70` | Residual $= 2.84\times 10^{-14}$; `OPGW-57@0.35s=8.77 kA`, `OPGW-70@0.5s=9.40 kA` | $< 0.2\%$ |
| **WB10** | Giải IRR Bisection/Brent (Wind 50MW) | Hội tụ $18.13\%$ (không `NaN`, không phân kỳ) | $< 0.05\%$ |

---

## 5. Quy trình Double-Check 6 Lớp (Tự động Chạy trong Antigravity)

1. **Lớp 1 (Pydantic & SI Guard)**: Kiểm tra mọi biến dương (`L, t, S, U_n, r_i > r_c, theta_f > theta_i`), trả mã 422 tiếng Việt rõ ràng.
2. **Lớp 2 (Anti-NaN / Edge-Case)**: Test $P=0$, $I_{sc}=0$, $t/S > 0.1$, dòng tiền toàn âm; FastAPI khóa `allow_nan=False`.
3. **Lớp 3 (Stress-Test 12 Kịch bản Lỗi)**: Đẩy cố ý `TH1–TH10`, `OPGW-57 @ 0.5s`, `TB1 @ 1.0s` xác minh 100% bật đỏ & xuất gợi ý 3 cấp.
4. **Lớp 4 (OpenAPI ↔ TypeScript Sync)**: Sinh tự động types từ FastAPI sang Frontend, `npm run build` 0 lỗi.
5. **Lớp 5 (DAG Cycle & Live Recalc Test)**: Sửa 1 ô trong `Data` / `ProjectContext` xác minh các sheet & biểu đồ hạ lưu cập nhật tức thời, không vòng lặp.
6. **Lớp 6 (Playwright E2E + Export Test)**: Tự mở đủ 10 Workbook trên trình duyệt, gõ thử sửa số trực tiếp trên ô Excel, kiểm tra biểu đồ nhảy số, 0 lỗi Console/Network, và kiểm tra file `.xlsx`/`.docx` xuất ra không có lỗi `#REF!`/`#VALUE!`.