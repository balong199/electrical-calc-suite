# Engineering Standards & 14-Bug Prevention Rules (v3.0)

1. **BUG-01 (WB02 — IEC 60287 Wd)**: Đổi `U_0 = U_n * 1000 / sqrt(3)` sang **Volt** trước khi tính `Wd = 2*pi*f*C*(U_0**2)*tan_d` (W/m).
2. **BUG-02 (WB04 — IEEE 575)**: Dùng đúng `2e-4 H/km` (`mu_0/(2*pi)*1000`), không dùng hằng số `1`.
3. **BUG-03 (WB03 — IEC 61914 Lực kẹp cáp)**: Với `i_p` (kA) và `S_phase` (m): `F_trefoil = 0.1732e-3 * i_p**2 / S_phase` (**kN/m**), `F_flat = 0.20e-3 * i_p**2 / S_phase` (**kN/m**).
4. **BUG-04 (WB03 — IEC 60949 & DNV-RP-F401)**: Tách rõ Mục 5.3 (sợi, `S_1wire`) vs Mục 6.1 (vỏ ống, đa thức `M`); tra động `sigma2, rho2, sigma3, rho3` từ `catalog_db.json`; hỗ trợ phân dòng `G(theta_i)` và `Z(theta_i)`.
5. **BUG-05 (WB06 — BFS Power Flow)**: Dùng `alpha_Cu = 0.00393`, `alpha_Al = 0.00403` ở `T_op` thực tế; giải Backward/Forward Sweep có `B/2`.
6. **BUG-06 (WB06 — Trung tính 35kV)**: Tính `I_c = 3*omega*C_0*U_ph*L` toàn lưới; cảnh báo đỏ nếu `I_c > 10 A` (QCVN 26:2025/BCT); dùng chạm đất kép `I_k2E` cho nối đất & màn chắn.
7. **BUG-07 (WB07 — CSPK K85)**: Cấm cộng đúp `Q_sau_MBA`; tính trào lưu từ cây JSON động.
8. **BUG-08 (WB07 — 4 đoạn cáp 3x630mm2)**: Khóa chặt `cable_id` với `catalog_db.json`; đoạn hỗn hợp phải tách 2 dòng riêng.
9. **BUG-09 (WB08 — Tiếp địa Tuabin)**: Sửa dấu `-0.15*(L/W)+5.5` (Schwarz), sửa ngoặc `LN(8*L/d)-1` (giếng khoan sâu), gắn đúng địa chất từng tuabin, kiểm tra đồng thời `OEM <= 10 Ohm`, `< 4 Ohm`, và `Em <= Utx, Es <= Ub` (IEEE 80-2013).
10. **BUG-10 (WB08 — Tiếp địa TBA)**: Chuẩn IEEE 80-2013: `h_0 = 1.0 m`, `K_i = 0.644 + 0.148*n`, tường minh `S_f * D_f`.
11. **BUG-11 (WB09 — Phát nóng ĐZ)**: Đúng `R_20 = 0.1182` cho `ACSR 240/32`, nội suy `lambda_air(T_film)` và hiệu chỉnh cao độ `H_e` (IEEE 738).
12. **BUG-12 (WB09 — OPGW)**: Quét 6 kịch bản `(t, k_p)`, tính `t_max`, gợi ý nâng cấp `OPGW-70`.
13. **BUG-13 (WB09 — Cardano)**: Giải chính xác bậc 3 `sigma^3 + A*sigma^2 - B = 0` (residual < 1e-12), tự chuyển trạng thái cơ sở khi `L >= L_3k`, tính động `p_2` theo đường kính `d`.
14. **BUG-14 (WB10 — Tài chính DPPA)**: Tách tuyệt đối `FCFF` (Project FIRR), `FCFE` (Equity FIRR), `ECF` (EIRR, `SCF=0.90`); giải IRR bằng Bisection/Brent (trả `null` + cảnh báo nếu không hoàn vốn).
