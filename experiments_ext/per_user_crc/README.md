# So sánh ngưỡng chung, theo nhóm và theo từng người dùng

So sánh ba mức hiệu chỉnh λ̂ trên cùng cách chia, cùng điểm dự đoán (LightGCL, NCF) và cùng lưới α, 10 run.
Ngưỡng theo từng người dùng được đề xuất trong De Toni et al., *With a Little Help From My Friends* (FAccT 2026), Eq. 13.
Thí nghiệm này không mô phỏng tấn công phối hợp.

| Ký hiệu | Cách chọn ngưỡng | Dùng nhãn test để chọn người cần lọc? |
|---|---|---|
| `global` | Ngưỡng chung (bài báo gốc) | Không |
| `group` | Theo nhóm hard/easy (cải tiến 1) | Không |
| `pu_eq13` | Eq. 13 cho từng người, 10 mẫu con 70%, dự phòng 1/11, α chung | Không |
| `pu_plugin` | Như trên nhưng bỏ dự phòng (không có bảo đảm) | Không |
| `pu_calrule` | Luật trong mã FAccT, rủi ro gốc của mỗi người đo trên calibration | Không |
| `pu_oracle` | Luật trong mã FAccT, rủi ro gốc đo trên **test** (chỉ để tham khảo) | **Có** |

Lưới α của mọi phương pháp lấy từ rủi ro gốc trung bình trên test, giống mã gốc.

## Chạy

```bash
bash run_all.sh                                   # khoảng 33 phút trên Apple M1, 8 lõi
PY=../../mitigating-harm-recsys/.venv/bin/python
$PY validate.py ../../results/per_user_crc 0 1 2  # đối chiếu với results/group_crc
$PY analyze.py                                    # tạo summary.md
```

## Ghi chú

- `src/` và `methods/` là liên kết tới mã và dữ liệu có sẵn, không bị sửa. Mã được gọi trên dữ liệu của từng người nên nhanh hơn.
- Bảng chính dùng người dùng test có đủ dữ liệu calibration (≥ 20 video, khoảng 4.055 người). Ở tập `all`, người không đủ dữ liệu dùng ngưỡng chung.
- Khi hiệu chỉnh, mã gốc xếp hạng video theo điểm rủi ro, còn khi kiểm tra lại xếp theo thời gian xem dự đoán. Mặc định ở đây theo mã gốc;
  `--calib-rank watch` dùng thời gian xem ở cả hai bước (kết quả trong `calib_rank_watch/`).
- Người dùng nằm đúng ngưỡng phân vị 75% được xếp vào *hard* cả khi hiệu chỉnh và khi báo cáo.
