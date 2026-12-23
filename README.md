<p align="center">
  <img src="slides/img/hust_logo_full.png" alt="Đại học Bách khoa Hà Nội" width="420">
</p>

# Giảm gợi ý không mong muốn bằng Conformal Risk Control

Báo cáo thu hoạch học phần Web Mining (Đại học Bách khoa Hà Nội) của Nguyễn Hữu Phương, về bài báo:

> G. De Toni, E. Purificato, E. Gómez, A. Passerini, B. Lepri, C. Consonni. **You Don't Bring Me Flowers: Mitigating Unwanted Recommendations Through Conformal Risk Control**. *Proceedings of the 19th ACM Conference on Recommender Systems (RecSys 2025)*, pp. 492–502. Best Full Paper Award.
> DOI: [10.1145/3705328.3748054](https://doi.org/10.1145/3705328.3748054) · arXiv: [2507.16829](https://arxiv.org/abs/2507.16829)

| | |
|---|---|
| **Báo cáo (PDF)** | [report/latex/main.pdf](report/latex/main.pdf) |
| **Slide 10 phút (PDF)** | [slides/main_10min.pdf](slides/main_10min.pdf) |
| **Kết quả thô (tệp lớn)** | [Release `results-v1`](https://github.com/png261/conformal-unwanted-recs-report/releases/tag/results-v1) |
| **Mã gốc của tác giả** | [mitigating-harm-recsys](https://github.com/geektoni/mitigating-harm-recsys) (KuaiRand), [risk-controlling-recommender-systems](https://github.com/geektoni/risk-controlling-recommender-systems) (Yambda) |

## Nội dung chính

- **Bài báo:** một bước lọc đặt sau mô hình gợi ý bất kỳ, chỉ dùng phản hồi nhị phân của người dùng, giữ rủi ro trung bình dưới mức α mà không cần huấn luyện lại.
- **Thực nghiệm của báo cáo:** tái lập kết quả của tác giả trên KuaiRand, kiểm chứng bảo đảm thống kê trên nhiều cách chia hiệu chỉnh/kiểm tra, đo chi phí về chất lượng gợi ý và lặp lại trên Yambda.
- **Cải tiến:** thay điểm rủi ro bằng mô hình có giám sát (gradient-boosted trees) huấn luyện trên nhãn báo cáo; ở cùng mức rủi ro, nDCG@20 tăng từ 0,403 lên 0,592.

Chi tiết và các hạn chế còn lại được trình bày trong báo cáo.

## Cấu trúc repo

| Thư mục | Nội dung |
|---|---|
| `report/latex/` | Mã LaTeX và bản PDF của báo cáo |
| `report/*.md` | Dàn ý báo cáo |
| `slides/` | Slide thuyết trình 10 phút (Beamer), dữ liệu của các biểu đồ và lời thoại (`script_10min.md`, `script_10min_vi.md`) |
| `experiments_ext/critique/` | Kiểm chứng bảo đảm, chi phí chất lượng, phân tích theo nhóm người dùng, chia theo thời gian, điểm rủi ro có giám sát |
| `experiments_ext/group_crc/`, `per_user_crc/`, `conservative_replace/` | Ngưỡng theo nhóm, ngưỡng theo từng người dùng và Replace thận trọng |
| `experiments_ext/yambda/` | Tiền xử lý và huấn luyện trên Yambda (Slurm), kèm bộ chia dữ liệu và dự đoán đã lưu |
| `results/` | Kết quả của mọi thí nghiệm đã chạy, mỗi thư mục con ứng với một thí nghiệm |
| `notebooks/` | Phân tích khám phá dữ liệu KuaiRand và Yambda |
| `scripts/` | Script tái lập trên máy chỉ có CPU và script tạo số liệu cho hình |
| `paper/` | Văn bản bài báo và ghi chú từ bài nói của tác giả |
| `mitigating-harm-recsys/`, `risk-controlling-recommender-systems/` | Mã gốc của tác giả (git submodule, giữ nguyên) |

### Kết quả thô

Hai thư mục quá lớn để đưa vào git được lưu ở [release `results-v1`](https://github.com/png261/conformal-unwanted-recs-report/releases/tag/results-v1):

| Tệp | Nội dung | Giải nén vào |
|---|---|---|
| `critique_raw_kr.tar.part-aa`, `-ab`, `-ac` | Kết quả từng người dùng tại từng ngưỡng, KuaiRand (3.200 tệp, 5,0 GB) | `results/critique/raw/` |
| `critique_raw_yb.tar`, `critique_raw_ybt.tar` | Như trên, Yambda chia ngẫu nhiên và chia theo thời gian | `results/critique/raw/` |
| `critique_sup_scores.tar` | Điểm rủi ro của các mô hình có giám sát | `results/critique/sup_scores/` |

```bash
cd results/critique
cat critique_raw_kr.tar.part-* | tar -xf -
tar -xf critique_raw_yb.tar && tar -xf critique_raw_ybt.tar && tar -xf critique_sup_scores.tar
```

## Biên dịch báo cáo và slide

```bash
cd report/latex && tectonic main.tex
cd slides && tectonic main_10min.tex     # hoặc sh build.sh để tạo lại dữ liệu biểu đồ
```

## Tái lập trên máy không có GPU

Phần đánh giá (Section 7 của bài báo) dùng các dự đoán mà tác giả đã tính sẵn, nên không cần GPU và không cần huấn luyện lại.

```bash
git clone --recurse-submodules https://github.com/png261/conformal-unwanted-recs-report.git
cd conformal-unwanted-recs-report/mitigating-harm-recsys
uv venv -p 3.11 .venv
uv pip install -p .venv/bin/python torch "pandas<3" "numpy<2.3" scipy scikit-learn matplotlib seaborn tqdm

# 1. Tạo các bộ chia train/test (giống train_rec.py --build-only-dataset, nhưng không cần thư viện GNN)
cd methods && ../.venv/bin/python ../../scripts/build_splits.py 10 && cd ..

# 2. Chạy đánh giá (1 run, khoảng 4–5 phút trên Apple M1)
PYTHONPATH=. .venv/bin/python ranker_kuairand.py --runs 1 --score-model lightgcl \
  --score-type harm --method hybrid --cores 8 --beta 0.0 --epoch 100

# 3. Vẽ lại các hình của bài báo khi máy không có LaTeX
PYTHONPATH=. .venv/bin/python ../scripts/nolatex.py analytics/plot_figure_3_and_4.py results/01_results_remove_replace/
```

| Script | Chức năng |
|---|---|
| `scripts/build_splits.py` | Tạo bộ chia dữ liệu cho 10 run |
| `scripts/run_plan_a.sh` | Chạy lại run 0 của 15 cấu hình |
| `scripts/compare.py` | So sánh kết quả tái lập với kết quả của tác giả |
| `scripts/guarantee.py` | Đếm số lần rủi ro thực tế vượt α |
| `scripts/nolatex.py` | Chạy script vẽ hình của tác giả với LaTeX bị tắt |
| `scripts/make_*_figs.py` | Tạo số liệu cho các hình của báo cáo |

Khác biệt so với hướng dẫn gốc: pandas ≥ 3 làm lỗi script vẽ hình (dùng `pandas<3`); LightGCL và GFormer gọi `.cuda()` trực tiếp nên phần huấn luyện cần GPU NVIDIA.

## Giấy phép

Mã gốc của tác giả dùng giấy phép GPL-3.0. Các script trong repo này dựa trên mã đó nên cũng phát hành theo GPL-3.0. Ảnh, logo và ảnh chụp màn hình trong `slides/img/` thuộc về chủ sở hữu tương ứng.
