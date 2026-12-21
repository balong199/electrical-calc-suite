# Đặc tả Nâng cấp v3.2: Chuẩn hóa Dòng Ngắn mạch Lõi cáp (PL5/PL6/PL9) & Tùy biến Toàn diện Cáp Ngầm Biển / Ngầm Bờ / Đường dây Trên không

Tài liệu này tích hợp và hiệu chỉnh bộ bảng tính chuẩn `Ngắn mạch & Ổn định động Cáp ngầm bố trí tam giác (IEC 60949 / IEC 61914)` vào hệ thống Workbook (WB01–WB10), đồng thời bổ sung **Bộ chọn Loại Tuyến Tùy biến (`RouteType Selector`)** cho phép chuyển đổi liền mạch giữa **Cáp ngầm bờ**, **Cáp ngầm biển** và **Đường dây trên không** theo chuẩn **IEC / IEEE / QCVN**.

---

## 1. Kiểm toán 5 Lỗi Phổ biến trong Bảng tính Excel Tham chiếu (Đã chuẩn hóa trong App)

1. **Lệch thông số cáp trong `DÒNG MANG TẢI`**: Tiêu đề ghi `70mm2`, ô `D4` nhập `300 mm²` (`35 kV`), nhưng đường kính lõi `F23` lại là `41.8 mm` (của cáp `1200 mm² 110 kV`). $	o$ **App khóa đồng bộ cấu trúc hình học theo `CatalogDB` (cho phép Override có cảnh báo nhất quán $d_c pprox 1.13\sqrt{S/k_{fill}}$)**.
2. **Sai $eta = 234$ trong `DÒNG NGẮN MẠCH LÕI DẪN` (`PL5`)**: Theo **IEC 60949 Bảng I**, đồng chuẩn là $eta = 234.5	ext{ K}$ ($K = 226$). Nhãn `θr, θi` trong file gốc ghi nhầm "màn chắn" thay vì "lõi dẫn". $	o$ **Sửa đúng $eta = 234.5$ và tách rõ nhãn Lõi dẫn vs Màn chắn**.
3. **Link ngoài bị gãy**: `'[1]DÒNG MANG TẢI'!D16` (sheet `ĐIỆN ÁP CẢM ỨNG`) và `'[3]DÒNG MANG TẢI'!E161` (sheet `TỔN HAO`). $	o$ **Thay bằng luồng DAG nội bộ từ `ProjectContext` và `WB02`**.
4. **Gán cứng $arepsilon = 1.2$ trong `PL6`**: $	o$ **Tính phi đoạn nhiệt chuẩn IEC 60949 Mục 5.3 (màn chắn sợi) và Mục 6.1 (vỏ kim loại/nhôm gợn sóng/vỏ chì)**.
5. **Thiếu kiểm tra ổn định động (IEC 61914)**: $	o$ **Bổ sung tính lực điện động kẹp cáp $F_{trefoil} = 0.1732	imes 10^{-3} i_p^2 / S_{phase}	ext{ (kN/m)}$ và bước kẹp tối đa $L_{cleat,\max}$**.

---

## 2. Cơ chế Tùy biến 3 Loại Tuyến (`RouteType Selector`) & Liên kết Chéo giữa các WB

Người dùng chọn loại tuyến ngay tại thanh công cụ của **WB01 / WB02 / WB03 / WB06 / WB09** (hỗ trợ cả tuyến hỗn hợp nhiều phân đoạn Biển + Bờ + Trên không trong WB06 & WB07):

| Loại tuyến | Tiêu chuẩn áp dụng | WB01 (Thông số) | WB02 (Dòng tải & Tổn hao) | WB03 (Ngắn mạch & Ổn định động) | WB04 (Cảm ứng & SVL) | WB06 / WB07 (Tổn thất & CSPK) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Cáp ngầm bờ** (`onshore_cable`: 1 lõi / 3 lõi, chôn trực tiếp / đi ống / hào / J-Tube) | IEC 60287-1-1/2-1, IEC 60502-2 ($f_1$), IEC 60949, IEC 61914, IEEE 575, QCVN 26:2025 | $R_{ac}(T_{op}), X_1, C_1, Z_c, Q_c$ | $I_{amp}$, $W_c, W_d, W_s, W_t$, $T_1..T_4$, hệ số tương hỗ $F$ | Lõi (`PL5`), Màn chắn (`PL6` Mục 5.3/6.1), Dây nối đất (`PL9`), Kẹp cáp IEC 61914 | $E_{s,norm}, E_{s,fault}$, 4 điều kiện SVL | Trào lưu BFS ($\Pi$-model), $I_c$ trung tính 35kV |
| **2. Cáp ngầm biển** (`submarine_cable`: 3 lõi vỏ chì/CWS + giáp GSW/Inox 304L, đáy biển / J-Tube) | IEC 60287, IEC 60949, **DNV-RP-F401**, IEC 60724, QCVN 26:2025 | $R_{ac}, X_1, C_1$ (cao), $Q_c$ lớn | $I_{amp}$ (đáy biển $ho_T = 0.7	ext{--}0.8$, không khí, J-Tube), $\lambda_1, \lambda_2$ | Lõi (`PL5`) + **Phân dòng chạm đất 3 vỏ & Giáp thép (DNV-RP-F401)** + Kiểm tra nhiệt đồng thời | Nối đất 2 đầu / chuyển tiếp bờ | Bắt buộc tính $Q_c$ lớn trong WB07 (CSPK/SVG) |
| **3. Đường dây trên không** (`overhead_line`: ACSR / AAC / OPGW, đơn / phân pha) | QCVN 26:2025/BCT, **IEEE Std 738**, IEC 60949, QCVN 02:2022/BXD, IEC 60305/60815 | $r_0(T_{op}), x_0$ (phân pha $n_b$) | Chuyển sang **WB09 Tab Phát nóng** (QCVN & IEEE 738 theo gió $v$ & cao độ $H_e$) | Ngắn mạch **Lõi dây dẫn ACSR** & **Dây chống sét / OPGW** (6 kịch bản $t, k_p$) | Không dùng SVL; kiểm tra vầng quang (WB05) | Trào lưu BFS & cộng dồn $I_c$ với cáp ngầm |

### Ma trận Tương quan Tự động giữa các Workbook (DAG)
* Đổi **Loại tuyến / Tiết diện $S$ / Vật liệu (Cu/Al)** ở `WB01` $ightarrow$ tự cập nhật `WB02` ($I_{amp}, 	heta_i, W_c, W_d, W_s, W_t$), `WB03` ($I_{AD}, I_{SC}, 	heta_{actual}, S_{\min}, F_{cleat}$), `WB04` ($E_{s,norm}, E_{s,fault}$), `WB05` ($Z_c, 	au, Q_c, 	ext{TRV}, 	ext{TOV}$), `WB06` ($\Delta U\%, \Delta P, I_c$), `WB07` ($Q_{POC}, Q_{SVG}$), và `WB10` ($k_{loss}$).
* Đổi **Dòng ngắn mạch $I_{sc,3p}, I_{sc,1p}, I_{k2E}, t_{fault}$** ở `ProjectContext` $ightarrow$ tự kiểm tra lại đồng thời `WB03` (Lõi + Màn chắn + Kẹp cáp), `WB04` (SVL), `WB05` (Máy cắt & Kháng), `WB08` (Tiếp địa Onshore/Nearshore/Offshore & Hầm cáp `PL8`), và `WB09` (OPGW).

---

## 3. Đặc tả Chi tiết Sheet `PL5: Dòng ngắn mạch Lõi cáp` & `PL9: Dây nối đất` trong WB03

* **Công thức IEC 60949:2008/2023 (Đoạn nhiệt cho Lõi dẫn & Dây nối đất)**:
  $$I_{AD} = rac{S \cdot K}{\sqrt{t}}\sqrt{\ln\left(rac{	heta_f + eta}{	heta_i + eta}ight)} 	imes 10^{-3}	ext{ (kA)}$$
  $$	heta_{actual} = (	heta_i + eta)\exp\left[\left(rac{I_{req}\cdot 1000\sqrt{t}}{S \cdot K}ight)^2ight] - eta	ext{ (}^\circ	ext{C)}, \quad S_{\min} = rac{I_{req}\cdot 1000\sqrt{t}}{K\sqrt{\lnrac{	heta_f+eta}{	heta_i+eta}}}	ext{ (mm}^2)$$
* **Kiểm tra ràng buộc tự động**:
  1. Điều kiện đoạn nhiệt $t / S < 0.1	ext{ s/mm}^2$ (cảnh báo nếu vượt ngưỡng).
  2. $I_{AD} \ge \max(I_{k3}, I_{k1}, I_{k2E})$ và $	heta_{actual} \le 	heta_f$ (`250°C` XLPE HVAC, `160°C` PVC/HVDC).
  3. Hiển thị bảng so sánh nhanh tại `t = 0.2s | 0.5s | 1.0s | 3.0s` và biểu đồ đường cong $I_{AD}(t)$ vs đường ngang $I_{req}$ + biểu đồ $	heta_{actual}(I_{req})$ vs vạch đỏ $250^\circ	ext{C}$.
  4. Tự động sinh câu kết luận tiếng Việt chuẩn hồ sơ thẩm tra (theo bố cục Phụ lục `PL5` IEC 60949).

### Benchmark Test Cases Bắt buộc (Đã kiểm chứng bằng Python)
* **`Benchmark_Cu_300mm2_IEC60949` (`Cu 300 mm²`, `K=226, β=234.5, 90→250°C`)**:
  * $t = 0.5	ext{ s}$: $I_{AD} = 60.706	ext{ kA}$, $S_{\min}(@8.43	ext{ kA}) = 41.7	ext{ mm}^2$.
  * $t = 1.0	ext{ s}$: $I_{AD} = 42.925	ext{ kA}$, $	heta_{actual}(@8.43	ext{ kA}) = 95.3^\circ	ext{C}$, $	heta_{actual}(@39.64	ext{ kA}) = 222.5^\circ	ext{C} \le 250^\circ	ext{C}$ (`PASS`), $S_{\min}(@39.64	ext{ kA}) = 277.0	ext{ mm}^2$.
  * $t = 3.0	ext{ s}$: $I_{AD} = 24.783	ext{ kA}$.
