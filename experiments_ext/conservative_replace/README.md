# Cải tiến 2 — Hiệu chỉnh "thận trọng" cho chiến lược Replace

Thư mục này chứa bản **sao chép có sửa đổi** của `ranker_kuairand.py` và `src/` từ
`mitigating-harm-recsys` (code gốc của De Toni et al., RecSys 2025). Code gốc không bị sửa.
`methods` là symlink tới `../../mitigating-harm-recsys/methods` (dữ liệu chia sẵn + dự đoán của ranker).

## Vấn đề
Trong `src/calibration.py::process_gammas` (code gốc), khi hiệu chỉnh ngưỡng cho Replace
(`--method hybrid`), mọi video thay thế bị gán cứng `harmful = 0` (coi Property 1 đúng tuyệt đối),
trong khi lúc đánh giá, video thay thế dùng phản hồi thật ở lần xem thứ hai (`is_hate_y`).

## Thay đổi
1. `src/calibration.py` (chỉ **thêm**, không sửa hàm cũ):
   - `process_gammas_multi`: giống nhánh `hybrid` của `process_gammas`, nhưng mỗi video thay thế
     nằm trong top-k đóng góp một lượng `p` vào số video bị báo cáo. Tính đồng thời cho nhiều `p`
     (`p = 0` cho lại đúng rủi ro hiệu chỉnh của code gốc).
   - `calibrate_gamma_precomputed_multi`, `monotonize_risk` (R~(γ) = max_{γ' ≥ γ} R^(γ')),
     `select_gamma` (cùng quy tắc chọn ngưỡng như code gốc).
2. `ranker_conservative.py` (từ `ranker_kuairand.py`):
   - `--run-ids` để chỉ chạy một số run.
   - p̂ = P(báo cáo ở lần xem thứ hai | lần đầu không báo cáo, W% > β), tính **tổng hợp** trên các dòng
     của `train_data` có `is_hate_y` (đúng tập `test_repeated_videos` mà code gốc dùng làm kho video
     an toàn). Cận trên: Clopper–Pearson 95% (hai phía); Wilson cũng được ghi lại trong JSON.
   - Hiệu chỉnh một lần, rồi chọn ngưỡng cho 6 biến thể:
     | variant | p dùng khi hiệu chỉnh | đơn điệu hóa |
     |---|---|---|
     | `original` | 0 | không (phải trùng code gốc) |
     | `monotone_only` | 0 | có |
     | `point_nomono` | p̂ | không |
     | `ucb_nomono` | cận trên CP 95% | không |
     | `point` | p̂ | có |
     | `ucb` | cận trên CP 95% | có |
   - Mỗi ngưỡng γ khác nhau chỉ được đánh giá một lần trên tập test (cache), rồi dùng chung cho các biến thể.
   - Xuất CSV (thêm cột `variant`) và JSON (p̂, đường cong rủi ro hiệu chỉnh từng biến thể).
3. `analyze.py`: so sánh với kết quả Replace gốc của tác giả trên cùng các run, ghi
   `results/conservative_replace/summary.{json,md}` và file `.dat` cho hình trong báo cáo.

**Hạn chế:** p̂ là một thống kê tổng hợp tính trên chính tập video đã xem (`train_data` có `is_hate_y`)
mà lúc đánh giá cũng dùng làm kho video thay thế. Ta không dùng nhãn `is_hate_y` của từng video cụ thể
khi hiệu chỉnh, nhưng p̂ vẫn mang thông tin tổng hợp từ cùng nguồn đó.

## Lệnh chạy
```bash
cd "/Users/png/01. Project/HUST/webmining/experiments_ext/conservative_replace"
PY=../../mitigating-harm-recsys/.venv/bin/python
for m in lightgcl gformer; do
  PYTHONPATH=. $PY ranker_conservative.py --run-ids 0 1 2 --epoch 100 --cores 4 --beta 0.0 \
      --score-model $m --score-type harm --method hybrid
done
mv results_conservative_*.csv calibration_conservative_*.json ../../results/conservative_replace/
$PY analyze.py ../../mitigating-harm-recsys ../..
```
Mỗi run mất ~15 phút khi máy đang chạy song song các thực nghiệm khác.
