# Đặc tả Nâng cấp WB08 (v3.1): Hệ thống Tiếp địa Tuabin Gió (Trên bờ / Gần bờ / Ngoài khơi) & Trạm biến áp

Tài liệu này bổ sung và chuẩn hóa toàn bộ **Workbook WB08 (Tiếp địa)** theo tiêu chuẩn **IEC 61400-24:2019, IEEE Std 80-2013, IEEE Std 81, DNV-RP-B401, QCVN 26:2025/BCT**, tích hợp kế thừa từ file `Bang tinh tiep dia tuabin TH.xlsx` và `earthing caculation (1).xls` của dự án, với giao diện **Excel-Sheet Workbench** dễ đọc, tùy biến (customize) 100% mọi thông số.

---

## 1. Cấu trúc 5 Sheet Tabs của WB08 (ở cạnh dưới màn hình giống Excel)

| Tab Sheet | Mục đích | Tính năng Tùy biến (Customize) & Hình vẽ |
| :--- | :--- | :--- |
| **`1_Do_Wenner_2Lop`** | Nhập số liệu đo Wenner 4 cọc & phân tích đất 2 lớp $(ho_1, ho_2, H_1)$ | Thêm/xóa không giới hạn vị trí tuabin (`WTG 1.1..N`); vẽ đường cong Wenner đo vs mô hình. |
| **`2_Onshore_Vong_LuoiVuong`** | **Tuabin Trên bờ**: Vòng móng + Lưới tiếp địa vuông + Cọc/Giếng sâu | Bật/tắt từng lớp (Vòng móng / Lưới vuông $L 	imes W$ bước $D$ / Cọc sâu / Giếng khoan); **hình vẽ mặt bằng SVG động** co giãn theo kích thước nhập; kiểm tra $R_{ht}$, OEM ($\le 10\ \Omega$), $<4\ \Omega$, $E_m \le U_{tx}$, $E_s \le U_b$. |
| **`3_Nearshore_BaiTrieu`** | **Tuabin Gần bờ / Bãi triều**: Đài cọc cao BTCT / Cọc ống thép | Tính song song **2 kịch bản Triều kiệt ($h_0 = 0	ext{ m}$) & Triều cường ($h_0 = h_{\max}$)**; tùy chọn loại cọc (BTCT có lớp bê tông bảo vệ $ho_{conc}$ hoặc Thép ống), tùy chọn bổ sung vòng/cọc chống ăn mòn (Inox 316L / Thép mạ kẽm); cảnh báo **CẤM dùng đồng trần trong nước mặn**. |
| **`4_Offshore_Monopile_Jacket`** | **Tuabin Ngoài khơi**: Móng đơn Monopile / Móng giàn Jacket (3–4 chân) | Tùy chọn Monopile hoặc Jacket, đường kính $D$, chiều sâu nước $h_0$, chiều dài ngàm $L_{emb}$, hệ số lớp sơn phủ $f_{bare}$ (DNV-RP-B401); kiểm tra dây nối đẳng thế (IEEE 80 Eq. 37), phối hợp Anode hy sinh GACP, màn chắn/giáp cáp biển và GPR bề mặt biển. |
| **`5_TBA_va_TongHop`** | **Tiếp địa TBA (IEEE 80-2013)** + Bảng tổng hợp toàn dự án + Xuất Phụ lục A4 | Kế thừa & sửa lỗi `earthing caculation (1).xls` ($h_0=1.0, K_i, S_f \cdot D_f$); xuất trang Phụ lục A4 (`.docx`/`.xlsx`) có câu kết luận tự động tiếng Việt. |

---

## 2. Phương pháp & Công thức Chuẩn hóa cho 3 Loại Môi trường Tuabin

### 2.1. Tuabin Trên bờ (`Onshore` — Vòng tiếp địa móng kết nối Lưới tiếp địa vuông)
* **Nguyên lý chuẩn (IEC 61400-24:2019 + IEEE Std 80-2013)**:
  * **Bước 1 — Dây tiếp địa (IEEE 80 Eq. 37)**:
    $$A_{\min} = I_f \sqrt{rac{t_c lpha_r ho_r \cdot 10^4 / 	ext{TCAP}}{\ln\left(1 + rac{T_m - T_a}{K_0 + T_a}ight)}}	ext{ (mm}^2)$$
  * **Bước 2 — Vòng móng kết hợp Lưới vuông (CÓ XÉT ĐIỆN TRỞ TƯƠNG HỖ $R_m$)**:
    * Chiều dài dây ngang tổng: $L_c = L_{ring} + L_{grid} = 2\pi r_{ring} + (n_x L_y + n_y L_x)$ trong diện tích bao $A = L_x L_y$.
    * Áp dụng công thức **Schwarz (IEEE 80 Eq. 53)** (đã sửa lỗi dấu `-0.15*(L/W)`):
      $$R_1 = rac{ho_a}{\pi L_c}\left[\ln\left(rac{2 L_c}{a'}ight) + rac{K_1 L_c}{\sqrt{A}} - K_2ight], \quad a' = \sqrt{d_c \cdot 2h}$$
      $$R_2 = rac{ho_{rod}}{2\pi N_r L_r}\left[\ln\left(rac{4 L_r}{b}ight) - 1 + rac{2 K_1 L_r}{\sqrt{A}}\left(\sqrt{N_r} - 1ight)^2ight]$$
      $$R_m = rac{ho_{rod}}{\pi L_c}\left[\ln\left(rac{2 L_c}{L_r}ight) + rac{K_1 L_c}{\sqrt{A}} - K_2 + 1ight], \quad R_{tot} = rac{R_1 R_2 - R_m^2}{R_1 + R_2 - 2 R_m}$$
    * Nếu bổ sung giếng khoan sâu (đã sửa lỗi ngoặc): $R_{well} = rac{ho_2}{2\pi L_w}\left[\ln\left(rac{8 L_w}{d_w}ight) - 1ight]$.
  * **Bước 3 — Kiểm tra An toàn Bước & Tiếp xúc (IEEE 80-2013)**:
    * Tính $C_s$, $U_{tx,cp}$, $U_{b,cp}$ (tùy chọn 50 kg / 70 kg), $E_m$, $E_s$ (với $h_0 = 1.0	ext{ m}, K_i = 0.644 + 0.148n$).
    * So sánh đồng thời 3 ngưỡng: `OEM ≤ 10 Ω`, `Mục tiêu nội bộ ≤ 4 Ω`, `Em ≤ Utx` & `Es ≤ Ub`.

### 2.2. Tuabin Gần bờ / Bãi triều (`Nearshore` — Đài cọc cao BTCT / Cọc ống thép)
* **Nguyên lý chuẩn (Đặc thù bãi triều Việt Nam + IEC 61400-24 + DNV-RP-B401)**:
  * **Không chôn lưới vuông bằng đồng trần dưới bùn biển** (tránh xói lở & ăn mòn Galvanic Đồng–Thép trong nước mặn). Điện cực chính là **$N_p$ cọc móng** (ngàm sâu $L_{emb} = 25	ext{--}50	ext{ m}$) nối đẳng thế vào cốt thép đài cọc.
  * Điện trở 1 cọc ở **Kịch bản Triều kiệt ($h_0 = 0	ext{ m}$, xấu nhất)**:
    * Với cọc thép ống: $R_{sb,1} = rac{ho_{mud}}{2\pi L_{emb}}\left[\ln\left(rac{8 L_{emb}}{D_p}ight) - 1ight]$.
    * Với **cọc Bê tông cốt thép (BTCT)**: cộng thêm điện trở lớp vỏ bê tông bảo vệ $ho_{conc} pprox 200\ \Omega\cdot	ext{m}$:
      $$R_{sb,1,BTCT} = R_{sb,1} + rac{ho_{conc}}{2\pi L_{emb}}\ln\left(rac{D_p}{D_{rebar}}ight)$$
  * Điện trở 1 cọc ở **Kịch bản Triều cường ($h_0 \ge 0.2	ext{ m}$)**: ghép song song đoạn ngâm nước biển/lợ $R_{sw,1} = rac{ho_{sw}}{2\pi h_0}\ln\left(rac{4 h_0}{D_p}ight)$ với $R_{sb,1}$.
  * Điện trở toàn nhóm $N_p$ cọc (có hệ số che chắn nhóm cọc $\eta_p = 0.55	ext{--}0.75$):
    $$R_{nearshore} = rac{R_{1,pile}}{N_p \cdot \eta_p}$$
  * **Kiểm tra ăn mòn**: Tự động bật **Cảnh báo Đỏ** nếu người dùng chọn vật liệu tiếp xúc nước mặn là Đồng trần (`Bare Copper`) nối chung với cọc thép — khuyến nghị chuyển sang **Thép mạ kẽm nhúng nóng / Inox 316L** phối hợp bảo vệ Catốt (DNV-RP-B401).

### 2.3. Tuabin Ngoài khơi (`Offshore` — Monopile / Jacket)
* **Nguyên lý chuẩn (IEC 61400-24:2019 + DNV-RP-B401 + AIP/E3S CDEGS)**:
  * Thân thép Monopile ($D = 4	ext{--}10	ext{ m}$) hoặc Jacket ($N_{leg} = 3	ext{--}4$ chân) ngâm trong nước biển ($ho_0 pprox 0.25	ext{--}1.0\ \Omega\cdot	ext{m}$, sâu $h_0$) và ngàm đáy biển ($L_{emb}, ho_1$) đóng vai trò điện cực tự nhiên:
    $$R_{sw} = rac{ho_0}{2\pi h_0 \cdot f_{bare}}\ln\left(rac{4 h_0}{D}ight), \quad R_{sb} = rac{ho_1}{2\pi L_{emb}}\left[\ln\left(rac{8 L_{emb}}{D}ight) - 1ight]$$
    $$R_{mp} = rac{1}{rac{1}{R_{sw}} + rac{1}{R_{sb}}} \cdot k_{mut}, \quad R_{jacket} = rac{R_{mp,leg}}{N_{leg}\cdot \eta_{leg}}$$
    *(trong đó $f_{bare} \in [0.1, 1.0]$ là tỷ lệ diện tích tiếp xúc trần/hư hại sơn phủ theo DNV-RP-B401; mặc định `1.0` cho thép trần hoặc `0.15` cho thép sơn phủ epoxy + anode hy sinh).*
  * Kiểm tra đồng thời:
    1. $R_{offshore} \le 4.0\ \Omega$ (thường đạt $0.01	ext{--}0.35\ \Omega$).
    2. Tiết diện dây nối đẳng thế trong tháp / sàn Transition Piece (IEEE 80 Eq. 37).
    3. GPR bề mặt biển $= I_g \cdot R_{offshore}$ (đánh giá an toàn cho tàu CTV & thợ lặn).
    4. Kiểm tra tương thích vật liệu với hệ thống Anode hy sinh GACP (DNV-RP-B401).

---

## 3. Biểu đồ Tương quan & Hình vẽ Kỹ thuật SVG Động cho WB08

1. **Tab Onshore**:
   - **Hình vẽ SVG động**: Mặt bằng Vòng móng tròn ($r_{ring}$) nằm trong Lưới vuông ($L_x 	imes L_y$, bước lưới $D$) + vị trí cọc sâu ở các nút góc — tự động vẽ lại số ô lưới khi người dùng đổi $L_x, L_y, D$.
   - **Biểu đồ 1**: $R_{tot}, E_m, E_s$ theo bước lưới $D$ ($2	ext{--}8	ext{ m}$) kèm đường ngưỡng $U_{tx}, U_b$.
   - **Biểu đồ 2**: So sánh $U_{tx,cp}$ theo thời gian cắt $t_s$ ($0.1	ext{--}1.0	ext{ s}$) và độ dày lớp đá dăm $h_s$.
2. **Tab Nearshore**:
   - **Hình vẽ SVG động**: Mặt cắt Đài cọc cao BTCT + nhóm cọc cắm qua mực nước triều ($h_0$) vào lớp bùn sét ($ho_1$).
   - **Biểu đồ 3**: Đường cong $R_{nearshore}$ theo **mực nước thủy triều $h_0 \in [0, 10]	ext{ m}$** cho 3 mức $ho_{mud}$ (thấy rõ điểm cực đại nguy hiểm tại Triều kiệt $h_0 = 0	ext{ m}$).
3. **Tab Offshore**:
   - **Hình vẽ SVG động**: Mặt cắt Monopile / Jacket qua tầng nước biển ($h_0$) + bùn sét ($ho_1$) + Anode hy sinh GACP + cáp ngầm biển nối vào Transition Piece.
   - **Biểu đồ 4**: Đường cong $R_{offshore}$ theo chiều sâu nước $h_0$ và tỷ lệ sơn phủ $f_{bare}$.
