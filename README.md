# Mitigating Unwanted Recommendations with Statistical Guarantees via Conformal Risk Control

**Báo cáo (PDF):** [report/latex/main.pdf](report/latex/main.pdf) · **Slide 10 phút (PDF):** [slides/main_10min.pdf](slides/main_10min.pdf)

Báo cáo thu hoạch về bài báo:

> G. De Toni, E. Purificato, E. Gómez, A. Passerini, B. Lepri, C. Consonni. **You Don't Bring Me Flowers: Mitigating Unwanted Recommendations Through Conformal Risk Control**. *Proceedings of the 19th ACM Conference on Recommender Systems (RecSys 2025)*, pp. 492–502. Best Full Paper Award.
> DOI: [10.1145/3705328.3748054](https://doi.org/10.1145/3705328.3748054) · arXiv: [2507.16829](https://arxiv.org/abs/2507.16829)

- **Slide thuyết trình (tương tác):** https://png261.github.io/conformal-unwanted-recs-report/
- **Repo chính thức của bài báo:** https://github.com/geektoni/mitigating-harm-recsys (được gắn vào repo này dưới dạng submodule tại `mitigating-harm-recsys/`)
- **Repo thực nghiệm Yambda của tác giả:** https://github.com/geektoni/risk-controlling-recommender-systems (submodule tại `risk-controlling-recommender-systems/`)

## Nội dung

| Thư mục | Nội dung |
|---|---|
| `report/latex/` | Mã LaTeX và bản PDF của báo cáo (`tectonic main.tex`) |
| `report/*.md` | Dàn ý báo cáo |
| `slides/` | Slide thuyết trình 10 phút (Beamer): `main_10min.tex`, `main_10min.pdf`, lời thoại `script_10min*.md` |
| `experiments_ext/` | Mã các thí nghiệm của báo cáo: `critique/` (kiểm chứng bảo đảm, chi phí chất lượng, điểm rủi ro có giám sát), `group_crc/`, `per_user_crc/`, `conservative_replace/`, `yambda/` (huấn luyện trên Yambda và dự đoán đã lưu) |
| `notebooks/` | Phân tích khám phá dữ liệu KuaiRand và Yambda |
| `scripts/` | Script hỗ trợ tái lập trên máy chỉ có CPU (macOS) và script tạo số liệu cho hình |
| `results/` | Kết quả tái lập và các thí nghiệm; các tệp trung gian lớn (`results/critique/raw*`, `sup_scores/`, ...) không đưa lên repo, chạy lại mã trong `experiments_ext/` để tạo |
| `docs/` | Slide thuyết trình (reveal.js), được host bằng GitHub Pages |
| `mitigating-harm-recsys/`, `risk-controlling-recommender-systems/` | Code gốc của tác giả (git submodule) |

## Tái lập trên máy không có GPU

Đánh giá (Section 7 của bài báo) dùng các dự đoán ranker mà tác giả đã tính sẵn, nên không cần GPU và không cần huấn luyện lại.

```bash
git clone --recurse-submodules https://github.com/png261/conformal-unwanted-recs-report.git
cd conformal-unwanted-recs-report
cd mitigating-harm-recsys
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
| `scripts/nolatex.py` | Chạy script vẽ hình của tác giả với LaTeX bị tắt |
| `scripts/compare.py` | So sánh kết quả tái lập với kết quả của tác giả |
| `scripts/guarantee.py` | Đếm số lần rủi ro thực tế vượt α |
| `scripts/build_slide_data.py` | Tổng hợp kết quả của tác giả thành dữ liệu cho slide |

Các khác biệt so với hướng dẫn gốc: pandas ≥ 3 làm lỗi script vẽ hình (dùng `pandas<3`); LightGCL và GFormer gọi `.cuda()` trực tiếp nên phần huấn luyện cần GPU NVIDIA.

## Giấy phép

Code gốc của tác giả dùng giấy phép GPL-3.0. Các script trong repo này dựa trên code đó nên cũng phát hành theo GPL-3.0.
