# Cải tiến 1 — Ngưỡng λ̂ riêng cho từng nhóm người dùng (group-conditional / Mondrian CRC)

Thư mục này là bản sao **đã sửa** của `mitigating-harm-recsys/ranker_kuairand.py` và `src/`
(mã gốc của De Toni et al., RecSys 2025). Mã gốc trong submodule không bị sửa.

## Thay đổi so với mã gốc

| File | Thay đổi |
|---|---|
| `ranker_group_crc.py` | Sao chép từ `ranker_kuairand.py`. Phần đọc dữ liệu, mô hình, tính điểm, hiệu chỉnh toàn cục **giữ nguyên**. Thêm: (1) chia người dùng thành nhóm *hard* / *easy* bằng đúng hàm `extract_only_top_users` của tác giả (chỉ dựa trên `train_data`); (2) chạy thêm `calibrate_gamma_precomputed` (cùng Theorem 1, cùng lưới 100 giá trị γ, cùng min/max) trên người dùng calibration của từng nhóm; (3) với mỗi α trong cùng lưới 25 giá trị, chọn γ bằng đúng quy tắc của mã gốc cho đường cong chung và cho từng nhóm; (4) đánh giá mỗi người dùng test với γ của nhóm mình (cải tiến) và với γ chung (bài báo), rồi tổng hợp theo nhóm. Thêm tham số `--run-ids`, `--tag`. |
| `src/utils.py` | Thêm 2 hàm bọc `process_user_with_ids`, `process_user_only_model_with_ids` (trả thêm user id để gom kết quả theo nhóm). Các hàm gốc không đổi. |
| `analyze.py` | Tổng hợp CSV → `results/group_crc/summary.{json,md}` và dữ liệu hình `report/latex/figures/data_5_1/*.dat`. |

Định nghĩa nhóm (giống mã gốc): tỉ lệ báo cáo của người dùng trong tập train `r_u`; ngưỡng `q` = phân vị 75% của `r_u`.
*hard* = `r_u ≥ q`, *easy* = `r_u ≤ q`. Người dùng thuộc cả hai (đúng bằng `q`) được xếp vào *hard* khi hiệu chỉnh;
người dùng không có trong train (không thuộc nhóm nào) dùng λ̂ chung. Ở run 0–2 không có trường hợp nào như vậy (overlap = 0, other = 0).

Mỗi γ chỉ được đánh giá một lần cho mỗi người dùng rồi dùng lại cho cả hai cách (chung / theo nhóm), nên trong cùng một run
hai cách so sánh trên cùng một kết quả ngẫu nhiên của bước thay thế.

## Lệnh chạy

```bash
cd experiments_ext/group_crc
for m in hybrid remove; do for r in 0 1 2; do
  PYTHONPATH=. ../../mitigating-harm-recsys/.venv/bin/python ranker_group_crc.py \
     --run-ids $r --cores 4 --beta 0.0 --score-model lightgcl --score-type harm --method $m --epoch 100
done; done
mv results_group_crc_*.csv calib_group_crc_*.csv ../../results/group_crc/
../../mitigating-harm-recsys/.venv/bin/python analyze.py
```

(`hybrid` trong mã = *Replace* trong bài báo.) Mỗi run mất khoảng 15–20 phút trên Apple M1 khi máy đang bận.

## Kiểm tra tính đúng

Cột `approach=global` chính là phương pháp gốc. `analyze.py` so sánh nó với kết quả 10 run của tác giả
(`results/01_results_remove_replace`, `results/03_results_hard_easy_users`) trên cùng run — xem mục "Kiểm tra" trong `results/group_crc/summary.md`.
