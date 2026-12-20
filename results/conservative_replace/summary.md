# Cải tiến 2 — Hiệu chỉnh thận trọng cho Replace (run 0, 1, 2; β = 0; k = 20)

Code: `experiments_ext/conservative_replace/`. Số liệu chi tiết: `summary.json`, CSV `results_conservative_*.csv`
(cột `variant`), đường cong hiệu chỉnh `calibration_conservative_*.json`. "Gốc" = file kết quả của tác giả.

## p̂ (từ train_data, lượt xem lặp lại có lần đầu không báo cáo và W% > 0)
| run | n | x (báo cáo lần 2) | p̂ | cận trên Clopper–Pearson 95% | Wilson 95% |
|---|---|---|---|---|---|
| 0 | 65 753 | 4 | 6,08e-5 | 1,56e-4 | 1,56e-4 |
| 1 | 65 873 | 5 | 7,59e-5 | 1,77e-4 | 1,78e-4 |
| 2 | 66 039 | 4 | 6,06e-5 | 1,55e-4 | 1,56e-4 |

## Kết quả
"Vượt / run": số mức α (trên 25, kể cả α = 0) có H > α ở run 0/1/2. "Vượt TB": trên đường trung bình 3 run (trong ngoặc: chỉ α > 0).
"Max TB" / "Max 1 run": mức vượt tương đối lớn nhất (H−α)/α với α > 0. nDCG, |S|, số video thay thế: trung bình 25 mức α × 3 run.

| Mô hình | Hiệu chỉnh | Vượt / run | Vượt TB | Max TB | Max 1 run | nDCG@20 | \|S\| | thay thế |
|---|---|---|---|---|---|---|---|---|
| LightGCL | Gốc (H=0) | 5/1/12 | 2 (1) | 0,04% | 15,0% | 0,3655 | 15,08 | 4,08 |
| LightGCL | p̂ | 5/1/12 | 1 (0) | – | 15,0% | 0,3640 | 15,00 | 4,13 |
| LightGCL | p̂ UCB | 5/1/11 | 1 (0) | – | 10,6% | 0,3607 | 14,82 | 4,26 |
| GFormer | Gốc (H=0) | 9/12/1 | 7 (6) | 4,6% | 15,8% | 0,3211 | 13,17 | 4,78 |
| GFormer | p̂ | 7/11/1 | 3 (2) | 2,7% | 14,1% | 0,3193 | 13,05 | 4,87 |
| GFormer | p̂ UCB | 5/10/1 | 3 (2) | 1,7% | 9,4% | 0,3169 | 12,91 | 4,98 |

- Đơn điệu hóa **không đổi ngưỡng nào** (biến thể `monotone_only` trùng `original` ở cả 75 mức α × run; `point` trùng `point_nomono`, `ucb` trùng `ucb_nomono`).
- Số mức (α, run) có ngưỡng khác gốc: LightGCL 16 (p̂) và 45 (UCB) / 75; GFormer 28 và 43 / 75.
- Kiểm tra tái lập (`original` so với file của tác giả): GFormer trùng ngưỡng 75/75, rủi ro trùng tuyệt đối; LightGCL trùng 74/75 (một mức α lệch ngưỡng do chọn ngẫu nhiên video thay thế khi hiệu chỉnh), chênh rủi ro tối đa 9,9e-6. nDCG lệch tối đa 0,011 (LightGCL) / 0,0024 (GFormer) do chọn ngẫu nhiên video thay thế lúc đánh giá.

## Diễn giải
- Ở α = 0 (thay toàn bộ có thể), trung bình 8,7–8,8 video thay thế trong top-20 và H ≈ 3,0–3,9e-5, tức khoảng 7–9e-5 báo cáo / video thay thế — cùng bậc với p̂. Phần "vi phạm Property 1" đóng góp cỡ 1e-5–4e-5 vào rủi ro.
- Mức vượt lớn nhất trong một run (theo giá trị tuyệt đối) là 1,1e-4 / 3,9e-5 / 2,4e-4 (LightGCL run 0/1/2) và 9,9e-5 / 2,5e-4 / 3,9e-5 (GFormer): lớn hơn nhiều so với phần do Property 1. Phần lớn lần vượt theo từng run đến từ dao động ngẫu nhiên giữa tập hiệu chỉnh và tập kiểm tra (CRC chỉ bảo đảm rủi ro *kỳ vọng* ≤ α), không phải từ giả định Property 1.
- Cải tiến giảm số mức bị vượt trên đường trung bình (GFormer 7→3) và giảm mức vượt tương đối lớn nhất, đổi lại nDCG@20 giảm 0,4–1,3% (tương đối). Không loại bỏ được các lần vượt trong từng run.

Hạn chế: p̂ là thống kê tổng hợp tính trên cùng tập lượt xem lặp lại mà lúc đánh giá dùng làm kho video thay thế; chỉ 3 run.
