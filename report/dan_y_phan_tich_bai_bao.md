# Dàn ý báo cáo thu hoạch

**Bài báo phân tích:** G. De Toni và cộng sự, *You Don't Bring Me Flowers: Mitigating Unwanted Recommendations Through Conformal Risk Control*, RecSys 2025. DOI: 10.1145/3705328.3748054 · arXiv: 2507.16829

**Trạng thái:** ✅ đã có nội dung hoặc số liệu · ✏️ cần viết hoặc sửa · 🔄 cần chạy thí nghiệm

## Đối chiếu với yêu cầu của cô

| Yêu cầu | Đáp ứng ở |
|---|---|
| Làm rõ motivation, idea | Chương 1, mục 3.1 |
| Giải thích công thức, định nghĩa khái niệm | Chương 2, Chương 3, Phụ lục A |
| Cơ sở của nghiên cứu | Mục 2.3, 3.1, 5.1 |
| Cái hay, cái dở | Mục 5.2, 5.3 (bằng chứng từ Chương 4) |
| Lấy từ bài gốc, tránh AI bịa | Mỗi công thức và số liệu ghi rõ nguồn; xem "Quy tắc nguồn" |
| Vấn đáp về bài học và bài báo | Danh sách câu hỏi ở cuối (không nộp) |

---

## Tóm tắt (1 trang) ✏️
Vấn đề, ý tưởng, cơ sở lý thuyết, kết quả chính, ưu điểm, hạn chế.

## Chương 1. Động cơ và ý tưởng (~15%)

**1.1. Hệ gợi ý và nội dung không mong muốn** ✅
**1.2. Cách làm hiện tại thiếu gì** ✏️
- Người dùng đã báo cáo nhưng vẫn gặp lại nội dung đó.
- Không có bảo đảm định lượng nào về mức rủi ro còn lại.

**1.3. Ý tưởng chính của bài báo** ✏️
- Lọc theo ngưỡng được hiệu chỉnh bằng Conformal Risk Control (CRC).
- Lấp chỗ trống bằng video đã xem và chưa bị báo cáo.
- Trình bày theo mạch: *vấn đề → cách cũ thiếu gì → ý tưởng → vì sao có bảo đảm*.

**1.4. Đóng góp của bài báo và nghiên cứu liên quan** ✅
- ✏️ Giới thiệu ngắn bài tiếp theo của cùng nhóm tác giả (FAccT 2026), phân tích ở mục 6.1.

## Chương 2. Cơ sở lý thuyết (~20%)

**2.1. Hệ gợi ý hai bước; nDCG@k, Recall@k** ✏️ định nghĩa hình thức, kèm nguồn
**2.2. Conformal prediction và tính hoán đổi** ✅
**2.3. Conformal Risk Control** ✏️
- Định lý, điều kiện (hoán đổi, đơn điệu, bị chặn), ý tưởng chứng minh.
- Công thức chọn ngưỡng: $\hat\lambda = \inf\{\lambda : \frac{n}{n+1}\hat R(\lambda) + \frac{B}{n+1} \le \alpha\}$
- Diễn giải vai trò của khoản dự phòng $\frac{B}{n+1}$ và ý nghĩa của bảo đảm theo kỳ vọng.

**2.4. Các mô hình chấm điểm** ✅ LightGCL, GFormer, SiReN, SIGFormer (ngắn gọn)

## Chương 3. Phương pháp của bài báo (~20%)

**3.1. Quan sát từ dữ liệu KuaiRand dẫn tới thiết kế** ✅
**3.2. Định nghĩa rủi ro và chọn ngưỡng** ✅
**3.3. Remove và hạn chế:** danh sách bị hụt, nDCG giảm ✅
**3.4. Replace, Tính chất 1 và tham số $\beta$** ✅
**3.5. Thuật toán tổng thể** ✅ mã giả và phân tích các bước

## Chương 4. Thực nghiệm (~20%)

### 4.1. Thiết lập ✏️

| | KuaiRand (bài báo) | Yambda (bộ thứ hai) |
|---|---|---|
| Lĩnh vực | Video ngắn | Âm nhạc |
| Phản hồi âm | "Không gợi ý nữa" | "Dislike" |
| Tín hiệu mức độ thích | Tỉ lệ thời gian xem | Tỉ lệ thời gian nghe |
| Rủi ro gốc $H$ | 0,235% | 3,757% |
| $\beta$ trong kết quả chính | 0 | 0,9 |
| Trọng số hiệu chỉnh | Không có | 1,2 |

Hai bộ dùng cấu hình khác nhau, nên chỉ so **xu hướng**, không quy mọi khác biệt cho dữ liệu.

### 4.2. Kết quả của tác giả trên KuaiRand (RQ1–RQ5) ✅

### 4.3. Tái lập và kiểm chứng "rủi ro ≤ α" trên KuaiRand ✅
- Tái lập run 0 của 15 cấu hình; 12/15 trùng tuyệt đối về ngưỡng và rủi ro.
- Kiểm tra trên số liệu thô, không chuẩn hóa min–max.

### 4.4. Thực nghiệm trên bộ dữ liệu thứ hai: Yambda

**Câu hỏi:** các kết luận trên KuaiRand có còn đúng ở một lĩnh vực khác không?

**Phần A. Phân tích dữ liệu (Yambda-50M)** ✅ `notebooks/eda_story_kuairand_yambda.ipynb`

| Quan sát | KuaiRand-27K | Yambda-50M |
|---|---|---|
| Tỉ lệ báo cáo (người có ít nhất 1 báo cáo) | 0,14% | 0,24% |
| Tỉ lệ xem trung bình: bị báo cáo / không bị | 0,418 / 0,418 | 0,228 / 0,636 |
| Lần đầu không báo cáo, lần hai bị báo cáo | 0,06% | 0,32% |

Tính chất 1 cần item thay thế đủ an toàn. Trên Yambda, tỉ lệ bị báo cáo ở lần hai cao hơn tỉ lệ chung, nên giả định này có nguy cơ không đúng.

**Phần B. Phân tích lại kết quả của tác giả (Yambda-500M, 10 run)** ✅ số liệu, ✏️ phần viết

Nguồn: repo `geektoni/risk-controlling-recommender-systems`, commit 81373d3. Đây là kết quả **của tác giả**, báo cáo chỉ tính lại từ số thô.

| Mô hình | Số mức α bị vượt, Remove | Số mức α bị vượt, Replace | Replace: yêu cầu giảm 50%, thực đạt | nDCG@20 của Replace tại mức 50% |
|---|---|---|---|---|
| LightGCL | 7/25 | 12/25 | 50,4% | 0,622 |
| GFormer | 0/25 | 24/25 | **6,1%** | 0,604 |
| SiReN | 1/25 | 11/25 | 52,1% | 0,627 |
| SIGFormer | 9/25 | 17/25 | 42,7% | 0,622 |

*Vượt: rủi ro trung bình 10 run lớn hơn α trung bình. nDCG@20 khi không lọc: 0,584.*

Ba điểm cần bàn:
1. Replace vượt α ở nhiều mức hơn hẳn so với KuaiRand (LightGCL 9/25, GFormer 7/25). Khi yêu cầu giảm 100%, cả bốn mô hình chỉ đạt khoảng 81%.
2. Remove cũng vượt ở một số mức, nên Tính chất 1 không thể là nguyên nhân duy nhất. Mã nguồn có trọng số hiệu chỉnh ghi chú là để bù lệch phân phối.
3. Replace làm nDCG **tăng** trên Yambda nhưng giảm trên KuaiRand. Kết luận "an toàn phải trả giá bằng chất lượng" không đúng cho mọi lĩnh vực.

**Phần C. Tự huấn luyện và đánh giá trên Yambda-50M** 🔄 chưa chạy

Tác giả không công bố mô hình hay dự đoán trên Yambda, nên phải huấn luyện từ đầu. Kết quả phần này do **báo cáo tự thực hiện**, khác với Phần B.

*C1. Chuẩn bị dữ liệu*
- Tương tác organic; ghép dislike với lượt nghe; giữ bài được ít nhất một người nghe từ 2 lần.
- Giữ người dùng có tỉ lệ báo cáo từ 1%, như mã nguồn của tác giả.
- Chia 70% huấn luyện, 21% kiểm tra, 9% hiệu chỉnh; mỗi run một cách chia.

| Sau khi lọc (đếm thử trên toàn bộ dữ liệu) | Giá trị |
|---|---|
| Người dùng | 637 |
| Tương tác | 270.051 |
| Bài hát | 96.519 |
| Rủi ro gốc | 3,9% (bản 500M của tác giả: 3,76%) |
| Người có đủ 20 bài để hiệu chỉnh | khoảng 344 |

Mã nguồn lọc người dùng trên tập huấn luyện của từng run, nên số cuối cùng sẽ hơi khác. Báo cáo ghi số thực tế của từng run.

*C2. Huấn luyện*

| Mô hình | Vai trò | Dùng phản hồi âm? | Epoch | Batch |
|---|---|---|---|---|
| LightGCL | Chấm điểm rủi ro | Không | 3 | 1024 (mặc định trong mã) |
| GFormer | Chấm điểm rủi ro | Không | 3 | 4096 |
| SiReN | Chấm điểm rủi ro | Có | 3 | 4096 |
| SIGFormer | Chấm điểm rủi ro | Có | 3 | 1024 (mặc định trong mã) |
| NCF | Xếp hạng theo thời gian nghe | Không | 3 | 1024 (mặc định trong mã) |

- Giữ siêu tham số của tác giả, **không tinh chỉnh trên tập kiểm tra**.
- Script `run_all.sh` của tác giả không có lệnh cho LightGCL và NCF, nên hai mô hình này dùng giá trị mặc định của mã.
- Cần cờ `--reduced-training`, vì bước đánh giá yêu cầu tập huấn luyện đã được lọc người dùng.
- Vẽ đường loss của từng mô hình. Nếu loss chưa ổn định sau 3 epoch thì ghi là hạn chế, không âm thầm đổi số epoch.

*C3. Môi trường và khả năng tái lập*
- GPU NVIDIA H100; ghi phiên bản CUDA, PyTorch, hạt giống ngẫu nhiên và commit của mã nguồn.
- Ghi thời gian huấn luyện và VRAM cao nhất **đo được** của từng mô hình.
- Lưu dự đoán của từng run để có thể đánh giá lại mà không cần GPU.

*C4. Kiểm tra trước khi chạy đủ*
1. Chạy thử 1 run với LightGCL và NCF từ đầu đến cuối.
2. Rủi ro gốc phải gần 3,9%; khi không lọc, danh sách phải đủ 20 bài.
3. Tập huấn luyện, hiệu chỉnh và kiểm tra không trùng cặp (người dùng, bài hát).
4. Đạt cả ba thì mới chạy 4 mô hình × 10 run.

*C5. Đánh giá*

| Thí nghiệm | Cấu hình |
|---|---|
| Chính | 4 mô hình × Remove, Replace; $\beta = 0{,}9$; trọng số 1,2 (như tác giả) |
| Ảnh hưởng của $\beta$ | LightGCL + Replace; $\beta = 0$ và $0{,}9$ |
| Ảnh hưởng của trọng số | GFormer + Replace; trọng số 1,0 và 1,2 |

- 25 mức α, k = 20, 10 run; báo cáo trung bình và độ lệch chuẩn.
- **Độ đo:** rủi ro thô so với α, nDCG@20, Recall@20, độ dài danh sách, số bài thay thế.

*C6. Câu hỏi cần trả lời*
1. Replace có vượt α nhiều hơn Remove, như ở Phần B không?
2. GFormer + Replace có giảm rủi ro ít hơn hẳn yêu cầu, như ở Phần B không?
3. Tăng $\beta$ có làm bài thay thế an toàn hơn không?
4. nDCG có tăng khi dùng Replace không?

*C7. Hạn chế phải nêu*
- Bản 50M nhỏ hơn bản 500M của tác giả, nên đây **không phải tái lập chính xác**; chỉ so xu hướng.
- Với khoảng 344 người hiệu chỉnh, khoản dự phòng $\frac{1}{n+1}$ khoảng 0,29%, nên kết quả dao động nhiều hơn.
- 10 run chia lại cùng một dữ liệu, nên không độc lập hoàn toàn.

**Phương án dự phòng:** nếu không kịp chạy đủ, báo cáo LightGCL với 3 run; nếu vẫn không kịp, giữ Phần A và B.

### 4.5. So sánh hai bộ dữ liệu ✏️
Một bảng gồm ba cột: KuaiRand, Yambda-500M (số của tác giả), Yambda-50M (tự chạy). Chỉ rõ kết luận nào đúng ở cả ba, kết luận nào chỉ đúng trên KuaiRand.

## Chương 5. Đánh giá bài báo (~15%)

**5.1. Cơ sở nghiên cứu có vững không?** ✏️

| Giả định | Khi nào có thể hỏng | Bằng chứng |
|---|---|---|
| Hoán đổi được | Hành vi người dùng đổi theo thời gian | Mục 2.2, 4.4 |
| Rủi ro đơn điệu | Chia cho độ dài danh sách thay vì $k$ | Mục 3.2 |
| Item thay thế an toàn (Tính chất 1) | Item bị báo cáo ở lần xem hai | Mục 4.3, 4.4 |

**5.2. Ưu điểm** ✅ Bảo đảm toán học; không phụ thuộc mô hình; dễ tích hợp; thiết kế xuất phát từ dữ liệu; tái lập được.

**5.3. Hạn chế** ✏️

| Nhận xét | Bằng chứng |
|---|---|
| Replace chỉ giữ bảo đảm gần đúng | KuaiRand: vượt 9/25 mức với LightGCL; Yambda: 11–24/25 mức |
| Ngưỡng chung không bảo vệ tốt nhóm hay báo cáo | Nhóm này vượt α ở 23/25 mức (10 run, LightGCL) |
| Chi phí lớn trên KuaiRand | Giảm 50% rủi ro: nDCG 0,607 → 0,356 (giảm khoảng 41%) |
| Hình chuẩn hóa min–max che các lần vượt | So hình của bài báo với số thô |
| Dễ bị ảnh hưởng khi một nhóm phối hợp báo cáo | Bài FAccT 2026 của chính nhóm tác giả, xem mục 6.1 |
| Bài báo và mã nguồn lệch nhau | Mẫu số của rủi ro (độ dài danh sách và $k$); tỉ lệ chia dữ liệu |

**5.4. Bảng tổng hợp ưu điểm và hạn chế** ✏️ Phân biệt ý do tác giả tự nêu và nhận xét của báo cáo.

## Chương 6. Hướng cải tiến (~10%)

**6.1. Từ hạn chế của bài gốc đến cải tiến trong bài FAccT 2026** ✏️

Nguồn: De Toni và cộng sự, *With a Little Help From My Friends: Collective Manipulation in Risk-Controlling Recommender Systems*, FAccT 2026, arXiv: 2603.28476.

*Mạch lập luận*

| Bước | Nội dung | Nguồn |
|---|---|---|
| Hạn chế đã được thừa nhận | Một ngưỡng chung tác động khác nhau tới người dùng hay báo cáo và ít báo cáo; gợi ý cá nhân hóa ngưỡng nếu mỗi người có đủ dữ liệu | Bài gốc, Section 7 (RQ5), Section 8 |
| Hậu quả nghiêm trọng hơn | Nhóm 1% người dùng phối hợp báo cáo có thể làm nDCG của người khác giảm tới 20% trong trường hợp xấu nhất | FAccT, Section 6 |
| Cải tiến | Thay ngưỡng chung bằng ngưỡng riêng $\hat\lambda_u$ cho từng người dùng | FAccT, Section 7, Eq. (13) |

*Cơ chế của điểm yếu:* báo cáo phối hợp làm rủi ro đo trên tập hiệu chỉnh tăng, ngưỡng chung siết chặt hơn, và mọi người dùng bị lọc nhiều hơn. Bảo đảm rủi ro không bị phá vỡ; phần bị ảnh hưởng là chất lượng gợi ý.

*Công thức cải tiến:*
$$\hat\lambda_u = \inf\Big\{\lambda : \frac{Q_u}{Q_u+1}\hat R_u(\lambda) + \frac{1}{Q_u+1} \le \alpha\Big\}$$
Trong đó $Q_u$ là số mẫu hiệu chỉnh của người dùng $u$. Báo cáo của một người chỉ ảnh hưởng tới ngưỡng của chính người đó.

*Kết quả tác giả báo cáo* (khi bị tấn công theo chiến lược LowRisk, so với ngưỡng chung): nDCG@20 tăng tới 0,3; Recall@20 tăng tới 0,4; số video lặp lại giảm khoảng 99%.

*Đánh giá cải tiến:*
- Ưu điểm: giải quyết đúng hạn chế đã nêu và cô lập tác động của nhóm phối hợp.
- Hạn chế: khi $Q_u$ nhỏ, khoản dự phòng $\frac{1}{Q_u+1}$ có thể lớn hơn $\alpha$, khiến hệ thống phải lọc tối đa.
- Phạm vi: chỉ giải quyết hạn chế về ngưỡng chung, không giải quyết vị trí trong danh sách, bảo đảm theo kỳ vọng hay Tính chất 1.

**6.2. Kiểm chứng ngưỡng theo từng người dùng trên KuaiRand** ✅ `results/per_user_crc/`

LightGCL + Replace, mức giảm 50%, 10 run, khoảng 4.055 người dùng có đủ dữ liệu hiệu chỉnh. Thí nghiệm **không mô phỏng tấn công**, nên không so trực tiếp với số của bài FAccT.

| Cách chọn ngưỡng | Rủi ro (%) | nDCG@20 | Số mức α bị vượt (trung bình 10 run) |
|---|---|---|---|
| Ngưỡng chung (bài gốc) | 0,131 | 0,345 | 18/24 |
| Theo nhóm (thử nghiệm của báo cáo) | 0,066 | 0,493 | 0/24 |
| Từng người, Eq. (13) | 0,004 | 0,264 | 0/24 |

- Cài đặt Eq. (13) của báo cáo dùng 10 mẫu con mỗi người, nên khoản dự phòng là 1/11 và 100% người dùng bị lọc tối đa.
- 🔄 Cần đối chiếu lại: theo ghi chú trong `experiments_ext/per_user_crc/README.md`, mã nguồn FAccT dùng luật khác Eq. (13) và đo rủi ro gốc trên tập kiểm tra. Kiểm tra trực tiếp mã nguồn trước khi đưa vào báo cáo.
- Nhận định: ngưỡng theo nhóm là phương án trung gian giữa ngưỡng chung và ngưỡng cá nhân.

**6.3. Hiệu chỉnh thận trọng cho Replace** ✅ tóm tắt, chi tiết ở Phụ lục D

**6.4. Các hạn chế còn mở** ✏️ rủi ro theo vị trí, bảo đảm với xác suất cao, sở thích thay đổi theo thời gian, đánh giá trực tuyến

## Kết luận và tài liệu tham khảo

## Phụ lục
- **A.** Bảng ký hiệu và công thức
- **B.** Cài đặt, chi tiết tái lập và nhật ký huấn luyện trên Yambda (cấu hình, đường loss, thời gian, VRAM)
- **C.** Số liệu đầy đủ (KuaiRand, Yambda)
- **D.** Chi tiết hai cải tiến

---

# Ghi chú cho người viết (không nộp)

## Quy tắc nguồn
1. Mỗi công thức ghi bài gốc và số phương trình hoặc định lý.
2. Mỗi số liệu ghi rõ: tác giả công bố, mình tính lại, hay mình tự chạy.
3. Chỉ trích dẫn tài liệu đã mở và kiểm tra.
4. Giả thuyết phải viết là giả thuyết.

## Mẫu giải thích công thức
Công thức và nguồn → ý nghĩa ký hiệu → diễn giải → điều kiện áp dụng → vai trò trong phương pháp.

## Câu hỏi vấn đáp nên ôn
1. Vì sao CRC cần tính hoán đổi và tính đơn điệu?
2. Khoản $\frac{B}{n+1}$ có ý nghĩa gì? Khi $n$ nhỏ thì sao?
3. "Rủi ro ≤ α theo kỳ vọng" khác gì với "luôn ≤ α"?
4. Vì sao một run vượt α không mâu thuẫn với định lý?
5. Vì sao Replace có thể mất bảo đảm còn Remove thì không, xét về lý thuyết?
6. Vì sao Remove vẫn vượt α ở một số mức trên Yambda?
7. nDCG@k và Recall@k tính thế nào, khác nhau ra sao?
8. Hệ gợi ý hai bước gồm những gì, vì sao phải tách?
9. Vì sao chọn Yambda? Nó khác KuaiRand ở điểm nào?
10. Vì sao báo cáo phối hợp không phá bảo đảm rủi ro mà vẫn gây hại?
11. Vì sao ngưỡng theo từng người dùng hạn chế được thao túng, và cái giá là gì?
12. Vì sao phải tách tập hiệu chỉnh khỏi tập huấn luyện?
13. Kết quả tự chạy trên Yambda-50M khác tác giả ở đâu, vì sao?

## Thay đổi so với bản LaTeX hiện tại
- Chương 6 (Đánh giá) chuyển thành Chương 5 và thêm mục 5.1.
- Chương 5 (Cải tiến) rút gọn thành mục 6.2 và 6.3, chi tiết chuyển vào Phụ lục D.
- Mục 5.3 (rủi ro theo vị trí) gộp vào 6.4.
- Thêm mục 4.4 và 4.5 về Yambda.
- Thêm mục 6.1 về bài FAccT 2026, trình bày như cải tiến cho hạn chế của bài gốc.

## Thứ tự làm việc
1. Viết 4.4 Phần A và B (đã có số liệu).
2. Phần C: chuẩn bị dữ liệu → chạy thử 1 run trên H100 → kiểm tra theo C4 → chạy 4 mô hình × 10 run → đánh giá.
3. Viết 5.1, 5.3 và 6.1.
4. Chuẩn hóa định nghĩa, ký hiệu và nguồn ở Chương 2 và 3.
5. Viết Tóm tắt, rà nguồn toàn bài.
