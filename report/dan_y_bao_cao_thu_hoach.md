# Dàn ý báo cáo thu hoạch

**Tên đề tài:** *Mitigating Unwanted Recommendations with Statistical Guarantees via Conformal Risk Control*
(Tạm dịch: *Giảm thiểu gợi ý không mong muốn với bảo đảm thống kê bằng Conformal Risk Control*)

**Bài báo nghiên cứu:** G. De Toni, E. Purificato, E. Gómez, A. Passerini, B. Lepri, C. Consonni. *You Don't Bring Me Flowers: Mitigating Unwanted Recommendations Through Conformal Risk Control*. RecSys 2025, pp. 492–502. DOI: 10.1145/3705328.3748054. arXiv: 2507.16829.
Hội nghị xếp hạng CORE A. Bài báo đạt **Best Full Paper Award**.

**Mã nguồn:**
- Repo chính thức của bài báo (tác giả): https://github.com/geektoni/mitigating-harm-recsys
- Repo của bài thu hoạch này: https://github.com/png261/conformal-unwanted-recs-report
- Slide thuyết trình (tương tác): https://png261.github.io/conformal-unwanted-recs-report/

Ký hiệu trạng thái: ✅ đã có dữ liệu hoặc kết quả · 🔄 cần chạy hoặc viết thêm

Tài liệu gồm 2 phần:
- **Phần I. Dàn ý báo cáo**: nội dung sẽ xuất hiện trong báo cáo.
- **Phần II. Ghi chú cho người viết**: nguyên tắc viết, ví dụ xuyên suốt, danh sách hình bảng, phân bổ trang, việc cần làm. Phần này không đưa vào báo cáo.

---

# Phần I. Dàn ý báo cáo

### Lời mở đầu (khoảng 1 trang)
- Lý do chọn đề tài, kể bằng câu chuyện của An (xem Phần II, mục B).
- Mục tiêu: (1) hiểu phương pháp, (2) tái lập kết quả, (3) đánh giá và đề xuất cải tiến.
- **Đóng góp của báo cáo này** (nêu rõ phần nào do mình làm):
  1. Tái lập kết quả của bài báo trên máy chỉ có CPU, kèm script và hướng dẫn công khai.
  2. Kiểm chứng định lượng lời hứa "rủi ro ≤ α" trên toàn bộ kết quả của tác giả.
  3. Chỉ ra các điểm lệch giữa bài báo và code.
  4. Đề xuất và thử nghiệm 2 cải tiến.
- Bố cục báo cáo: mỗi chương một câu.

### Bảng thuật ngữ và ký hiệu

| Thuật ngữ | Tiếng Anh | Giải thích ngắn |
|---|---|---|
| Hệ gợi ý | Recommender system | Hệ thống chọn nội dung để hiển thị cho từng người dùng |
| Nội dung không mong muốn | Unwanted content | Nội dung người dùng đã bấm "Không gợi ý nữa" hoặc "Báo cáo" |
| Rủi ro | Risk | Tỉ lệ nội dung không mong muốn trong danh sách gợi ý |
| α | Risk level | Mức rủi ro tối đa người dùng chấp nhận |
| Ngưỡng λ | Threshold | Điểm tối thiểu để một video được giữ lại |
| Tập hiệu chỉnh | Calibration set | Dữ liệu dùng để chọn ngưỡng λ |
| k | Top-k | Số video gợi ý mỗi lần (k = 20) |
| β | Watch-time threshold | Tỉ lệ thời gian xem tối thiểu để một video đã xem được coi là an toàn |
| Loại bỏ | Remove | Bỏ video có điểm thấp, danh sách có thể ngắn đi |
| Thay thế | Replace | Bỏ video có điểm thấp và lấp chỗ trống bằng video đã xem an toàn |
| nDCG@k, Recall@k | | Thước đo chất lượng gợi ý (càng cao càng tốt) |

---

### Chương 1. Vấn đề: vì sao hệ gợi ý cứ gợi ý nội dung ta không muốn?

> **Chương này trả lời:** vấn đề là gì, các cách làm trước đây thiếu gì, và bài báo mang lại điều gì mới?

**1.1 Vấn đề**
- Hệ gợi ý tối ưu cho thời gian xem, không tối ưu cho việc tôn trọng mong muốn của người dùng.
- Số liệu thật (từ bài báo): 8% người dùng gặp lại đúng video họ đã báo cáo ✅

**1.2 Bài báo đề xuất gì**
- Một câu tóm tắt: *"Một bước lọc đặt sau bất kỳ hệ gợi ý nào, cho phép người dùng chọn mức rủi ro α và bảo đảm bằng toán học rằng rủi ro trung bình không vượt α."*
- 3 điểm mới, viết bằng lời đơn giản: không cần huấn luyện lại; có bảo đảm; không làm danh sách bị hụt (nhờ Replace).

**1.3 Các nghiên cứu trước đây**
- Chia thành 4 nhóm. Mỗi nhóm viết 1 đoạn theo khuôn: ý tưởng → bài tiêu biểu → còn thiếu gì.
  - Công cụ phản hồi cho người dùng [40, 53].
  - Các cách giảm nội dung có hại [18, 44, 50].
  - Conformal trong hệ gợi ý [7, 61].
  - Hành vi xem lại nội dung [3, 21, 48].
- **Bảng 1.1:** so sánh bằng dấu ✓/✗ theo 4 tiêu chí (có bảo đảm, không cần train lại, giữ đủ k video, kiểm soát từng video). Đây là bảng giúp người đọc thấy ngay điểm mới.

**Tóm tắt chương.**

---

### Chương 2. Kiến thức nền

> **Chương này trả lời:** cần biết những gì để hiểu phương pháp?

Chỉ trình bày những gì Chương 3 dùng tới.

**2.1 Hệ gợi ý hai bước**
- **Hình 2.1:** *[Mô hình chấm điểm] → [Bước lọc] → [Xếp hạng] → 20 video*.
- nDCG và Recall: giải thích bằng ví dụ, công thức để ở phụ lục.

**2.2 Ý tưởng conformal, giải thích bằng lời**
- Ví dụ đời thường: bộ lọc thư rác. Ta muốn chọn ngưỡng lọc sao cho **trung bình không quá 1%** thư rác lọt vào hộp thư. Ta thử các ngưỡng trên một tập thư cũ đã biết nhãn (tập calibration), rồi chọn ngưỡng thấp nhất đạt yêu cầu, cộng thêm một chút dự phòng.
- Điều kiện cần: dữ liệu cũ và dữ liệu mới "giống nhau" (exchangeability).

**2.3 Conformal Risk Control** [6]
- Theorem 1, nói bằng lời: *chọn ngưỡng nhỏ nhất sao cho rủi ro đo trên dữ liệu cũ, cộng thêm một khoản "dự phòng" nhỏ, không vượt α.*
- **Bảng 2.1:** ví dụ tính tay với 4 người dùng ✅
- Hai lưu ý: "bảo đảm trung bình" chứ không phải "mọi lần"; rủi ro phải giảm (hoặc không tăng) khi lọc chặt hơn.

**2.4 Các mô hình chấm điểm** (ngắn, mỗi mô hình 2–3 câu): LightGCL, GFormer, SiReN, SIGFormer, NCF.

**Tóm tắt chương.**

---

### Chương 3. Phương pháp của bài báo, đi qua 3 bước

> **Chương này trả lời:** bài báo làm cụ thể như thế nào?

**3.1 Dữ liệu cho ta biết gì** (Section 3 của bài báo)
- **Bảng 3.1:** 4 quan sát và điều mỗi quan sát gợi ý cho thiết kế ✅

**3.2 Bước 1: Đo rủi ro**
- Rủi ro = tỉ lệ video bị báo cáo trong danh sách. Minh họa với danh sách của An.
- **Ghi chú:** bài báo (Eq. 5) chia cho số video còn lại |S|, còn code chia cho k. Cách chia cho k giúp rủi ro không tăng khi lọc bớt video, đúng với điều kiện của Theorem 1. Giải thích ngắn bằng ví dụ: bỏ 1 video vô hại khỏi danh sách 4 video có 1 video xấu thì tỉ lệ theo |S| tăng từ 1/4 lên 1/3, còn tỉ lệ theo k vẫn là 1/4.

**3.3 Bước 2: Chọn ngưỡng an toàn**
- Áp dụng Chương 2.3 vào bài toán.

**3.4 Vấn đề của cách chỉ loại bỏ (Remove)**
- **Hình 3.1:** ví dụ 4 video D, A, B, C trên trục điểm: muốn bỏ D thì phải bỏ hết.

**3.5 Bước 3: Thay thế (Replace), đóng góp chính**
- Ý tưởng: lấp chỗ trống bằng video An **đã xem, không báo cáo, và xem đủ lâu** (W% > β).
- Vì sao vẫn an toàn: Property 1, nói bằng lời: *"video đã xem kỹ mà không báo cáo thì gần như sẽ không bị báo cáo lần sau."*
- Property 1 chỉ đúng gần đúng (Fig 2 của bài báo). Ghi chú điều này ngay ở đây để Chương 4 nối lại.

**3.6 Ghép lại: Algorithm 1**
- **Hình 3.2:** sơ đồ 5 bước thay cho mã giả. Mã giả để ở phụ lục.
- **Ví dụ minh họa** với 4 video và k = 3 ✅

**Tóm tắt chương.**

---

### Chương 4. Thực nghiệm

> **Chương này trả lời:** phương pháp có hoạt động như bài báo nói không?

Mỗi thí nghiệm trình bày theo **cùng một khuôn 4 phần**: *Câu hỏi → Cách làm → Kết quả (hình hoặc bảng) → Ý nghĩa*.

**Liên hệ với các câu hỏi nghiên cứu của bài báo:**

| Câu hỏi của bài báo | Mục trong báo cáo |
|---|---|
| RQ1, RQ2: ảnh hưởng tới nDCG/Recall; Remove so với Replace | 4.3, 4.4 |
| RQ3: chọn mô hình chấm điểm nào | 4.4 |
| RQ4: ảnh hưởng của β | 4.5 |
| RQ5: nhóm ít báo cáo và nhóm hay báo cáo | 4.5, và Cải tiến 1 ở Chương 5 |

**4.1 Thiết lập** (ngắn gọn, chi tiết để ở phụ lục A) ✅
- Dữ liệu: 5.657 người dùng, 117.695 video. Máy: Apple M1, chỉ dùng CPU.
- Không huấn luyện lại mô hình chấm điểm; dùng kết quả dự đoán tác giả cung cấp.
- Cách chia dữ liệu thực tế trong code (test 21%, calibration 9%) khác mô tả trong bài báo (15/15). Ghi rõ điều này.

**4.2 Thí nghiệm 1: Kết quả có tái lập được không?**
- **Bảng 4.1:** so sánh với tác giả cho cấu hình LightGCL + Replace, β = 0, run 0: ngưỡng, rủi ro, |S| trùng tuyệt đối; nDCG lệch ≤ 0,002 ✅
- Mở rộng cho 16 cấu hình (phương án A) 🔄

**4.3 Thí nghiệm 2: Lời hứa "rủi ro ≤ α" có được giữ không?**
- **Bảng 4.2:** số lần vượt α, xét từng run và trung bình 10 run, cho 8 cấu hình ✅
- Ý nghĩa: Remove giữ được; Replace vượt rất nhẹ, phù hợp với việc Property 1 chỉ đúng gần đúng.

**4.4 Thí nghiệm 3: Đánh đổi giữa an toàn và chất lượng**
- **Hình 4.1:** nDCG theo mức giảm rủi ro, Remove so với Replace, cho 4 mô hình chấm điểm (vẽ từ kết quả tái lập).
- Ý nghĩa: Replace giữ chất lượng tốt hơn; mô hình không dùng phản hồi âm (LightGCL, GFormer) cần thay ít video hơn.

**4.5 Thí nghiệm 4: Tham số β và các nhóm người dùng** 🔄
- Tái lập Fig 5 (β) và Fig 6 (nhóm người dùng) của bài báo.

**4.6 Giới hạn của thực nghiệm**
- Mới chạy 1 run cho mỗi cấu hình (bài báo chạy 10 run), nên chưa có độ lệch chuẩn.
- Khác phiên bản thư viện so với tác giả; chạy trên CPU thay vì GPU.
- Chỉ có một bộ dữ liệu.

**Ô "Tóm tắt kết quả":** 3–4 câu trả lời ngắn cho các câu hỏi đã đặt ra.

---

### Chương 5. Đề xuất cải tiến

> **Chương này trả lời:** có thể khắc phục những điểm yếu đã phát hiện ở Chương 4 không?

**Cách trình bày mỗi cải tiến (cùng một khuôn 5 phần):**
1. **Vấn đề:** điểm yếu nào, bằng chứng ở đâu (số hình hoặc số bảng).
2. **Ý tưởng:** nói bằng lời trước, dùng lại câu chuyện của An.
3. **Cách làm:** thay đổi gì trong thuật toán và trong code.
4. **Thí nghiệm:** so sánh với phương pháp gốc của bài báo, dùng cùng dữ liệu và cùng số run.
5. **Kết quả và ý nghĩa:** cải tiến có hiệu quả không, và phải đánh đổi điều gì.

Chỉ kết luận sau khi đã có số liệu. Nếu cải tiến không hiệu quả, vẫn báo cáo trung thực và phân tích lý do; kết quả âm tính vẫn có giá trị.

---

#### 5.1 Cải tiến 1 (chính): Ngưỡng riêng cho từng nhóm người dùng 🔄

**Vấn đề.**
- Bài báo dùng **một ngưỡng λ̂ chung** cho mọi người dùng.
- RQ5 (Fig 6) cho thấy nhóm hay báo cáo chi phối việc chọn ngưỡng, nên nhóm ít báo cáo bị lọc quá tay: mức giảm rủi ro thực tế lớn hơn mức họ yêu cầu.
- Bài báo tự nêu hướng này ở Section 8 nhưng chưa làm.

**Ý tưởng.**
- An hiếm khi báo cáo, còn Bình báo cáo rất nhiều. Dùng chung một ngưỡng thì An bị mất nhiều video hay một cách không cần thiết.
- Chia người dùng thành nhóm, rồi **chọn ngưỡng riêng cho từng nhóm** bằng chính Theorem 1, chỉ dùng dữ liệu calibration của nhóm đó.
- Cơ sở lý thuyết: conformal theo nhóm (Mondrian / group-conditional conformal). Nếu dữ liệu hoán đổi được *trong từng nhóm*, bảo đảm "rủi ro ≤ α" đúng **cho từng nhóm**, mạnh hơn bảo đảm chung của bài báo.

**Cách chia nhóm.**
- Chỉ dùng **dữ liệu huấn luyện** để xếp nhóm, không dùng nhãn của tập test, để không rò rỉ thông tin.
- Lưu ý: bài báo mô tả ngưỡng H < 0,1%, còn code (`extract_only_top_users`) chia theo phân vị. Chọn một định nghĩa, ghi rõ trong báo cáo, và dùng cùng định nghĩa cho cả phương pháp gốc lẫn cải tiến.

**Cách làm.**
- Trong `ranker_kuairand.py`: tách người dùng calibration theo nhóm, gọi `calibrate_gamma_precomputed` cho từng nhóm, rồi dùng ngưỡng của nhóm tương ứng khi đánh giá từng người dùng.
- Phần lõi (Theorem 1) giữ nguyên; chỉ thay đổi *dữ liệu đưa vào*.

**Thí nghiệm.**
- So sánh: **Ngưỡng chung** (bài báo) với **Ngưỡng theo nhóm** (cải tiến); chiến lược Replace và Remove; LightGCL; β = 0; k = 20.
- Đo cho **từng nhóm**: rủi ro thực tế so với α, nDCG@20, số video bị thay thế.
- **Hình 5.1:** giống Fig 6 của bài báo, thêm đường của phương pháp cải tiến.

**Kết quả kỳ vọng (cần kiểm chứng).**
- Nhóm ít báo cáo: ít video bị thay thế hơn, nDCG cao hơn, rủi ro vẫn ≤ α.
- Nhóm hay báo cáo: ngưỡng chặt hơn, rủi ro ≤ α.
- Đánh đổi cần thảo luận: nhóm nhỏ thì khoản dự phòng `1/(n+1)` lớn hơn, nên ngưỡng có thể bảo thủ hơn.

**Chi phí:** khoảng 4–6 giờ (sửa code và chạy), chỉ cần CPU.

---

#### 5.2 Cải tiến 2: Hiệu chỉnh "thận trọng" cho chiến lược Replace 🔄

**Vấn đề.**
- Bảng 4.2: khi lấy trung bình 10 run, Replace với LightGCL và GFormer vẫn **vượt α ở 7–9/25 mức α** (vượt khoảng 5% tương đối).
- Nguyên nhân (đọc trong code `process_gammas`): khi hiệu chỉnh, video thay thế được **gán cứng là an toàn** (H = 0), tức là giả định Property 1 đúng tuyệt đối. Thực tế có video bị báo cáo ở lần xem thứ hai (Table 2), nên hiệu chỉnh lạc quan hơn thực tế.

**Ý tưởng.**
- Khi hiệu chỉnh, không coi video thay thế là an toàn tuyệt đối. Thay vào đó, mỗi video thay thế đóng góp vào rủi ro một lượng bằng **xác suất bị báo cáo lần hai ước lượng từ dữ liệu huấn luyện**, p̂ = P(báo cáo lần hai | lần đầu không báo cáo, W% > β). Có thể dùng cận trên của khoảng tin cậy cho p̂ để thận trọng hơn.
- **Không dùng trực tiếp phản hồi lần hai (`is_hate_y`) của chính các video sẽ dùng khi đánh giá**: tập video thay thế dùng chung cho calibration và test, nên làm vậy là rò rỉ dữ liệu và kết quả sẽ đẹp một cách giả tạo.
- Vì rủi ro lúc này có thể không còn giảm đơn điệu theo λ, áp dụng **đơn điệu hóa (monotonization)** theo footnote của bài báo: R̃(λ) = max của R̂(λ') với mọi λ' ≥ λ.

**Cách làm.**
- Trong `src/calibration.py` (`process_gammas`): thay dòng gán `harmful_items[index_replaced_items] = 0` bằng giá trị p̂.
- Thêm bước đơn điệu hóa trước khi chọn ngưỡng trong `ranker_kuairand.py`.

**Thí nghiệm.**
- So sánh: Replace gốc với Replace thận trọng; LightGCL và GFormer; β = 0; 10 run nếu đủ thời gian (tối thiểu 3 run).
- Đo: số mức α bị vượt (xét trung bình các run), nDCG@20, |S|.
- **Bảng 5.1:** số lần vượt α trước và sau cải tiến.

**Kết quả kỳ vọng (cần kiểm chứng).**
- Số lần vượt α giảm về 0 hoặc gần 0, đổi lại nDCG giảm nhẹ vì ngưỡng chặt hơn.
- Nếu đúng như vậy, đây là bằng chứng rằng phần vượt α đến từ giả định Property 1.

**Chi phí:** khoảng 2–3 giờ, chỉ cần CPU.

---

#### 5.3 Cải tiến 3 (tùy chọn): Rủi ro có tính đến vị trí 🔄

**Vấn đề.**
- Rủi ro trong bài báo coi video ở vị trí 1 và vị trí 20 là như nhau. Trên thực tế người dùng chủ yếu nhìn thấy các video đầu danh sách. Bài báo tự nêu hạn chế này ở Section 8.

**Ý tưởng.**
- Đánh trọng số giống nDCG: video bị báo cáo ở vị trí j bị phạt theo w_j = 1/log2(j+1), chuẩn hóa để rủi ro nằm trong [0, 1].
- Theorem 1 vẫn dùng được, nhưng cần đơn điệu hóa vì khi lọc bớt video, các video còn lại dịch lên vị trí có trọng số cao hơn.

**Thí nghiệm.**
- So sánh rủi ro thường với rủi ro theo vị trí. Đo số video bị báo cáo trong top-5 và nDCG@20.
- Kỳ vọng: ít video bị báo cáo ở đầu danh sách hơn.

**Chi phí:** khoảng 3–4 giờ. Chỉ làm nếu còn thời gian.

---

#### 5.4 Tổng hợp

- **Bảng 5.2:** so sánh 3 cải tiến với phương pháp gốc theo các cột: vấn đề giải quyết, thay đổi trong code, kết quả chính, đánh đổi.

**Đề xuất phạm vi:** làm **Cải tiến 1 và 2**. Hai cải tiến này giải quyết trực tiếp hai điểm yếu đã đo được (RQ5 và Bảng 4.2), dễ cài đặt, và chạy được trên máy hiện có. Cải tiến 3 để ở mục hướng phát triển nếu không đủ thời gian.

**Tóm tắt chương.**

---

### Chương 6. Đánh giá

> **Chương này trả lời:** bài báo mạnh ở đâu, yếu ở đâu?

- **Bảng 6.1:** hai cột Ưu điểm | Hạn chế. Mỗi ý 1 dòng, kèm bằng chứng (số mục hoặc số hình).
- Tách rõ hai loại hạn chế:
  - **Do tác giả tự nêu:** một bộ dữ liệu, một ngưỡng chung cho mọi người dùng, rủi ro không tính vị trí, bảo đảm chỉ theo kỳ vọng.
  - **Do tôi phát hiện khi tái lập:**
    - Bảo đảm của Replace chỉ đúng xấp xỉ (Bảng 4.2).
    - Công thức rủi ro trong bài báo (chia cho |S|) chưa khớp với code (chia cho k); cách của code mới là cách thỏa điều kiện của Theorem 1.
    - Tỉ lệ chia dữ liệu trong code khác mô tả trong bài báo.
    - Hình trong bài báo (Fig 3, 5, 6) chuẩn hóa min–max mức rủi ro trước khi vẽ. Với số liệu thô, nhóm người dùng hay báo cáo có rủi ro vượt α rất xa ở các mức giảm thấp; điều này không thấy rõ trên Fig 6.
    - Khoản dự phòng `1/(n+1)` chiếm khoảng 8% của α khi α rất nhỏ (cần tính lại với số người dùng calibration thực tế).
    - Mức giảm rủi ro tuyệt đối nhỏ (từ khoảng 0,24% về 0%) so với mức giảm chất lượng (nDCG giảm tới khoảng một nửa).
- Hướng phát triển: 3–4 gạch đầu dòng (bao gồm các cải tiến chưa làm kịp ở Chương 5).

---

### Kết luận và thu hoạch
- Trả lời lại câu hỏi ở lời mở đầu: hệ thống có giữ được lời hứa với An không? Các cải tiến ở Chương 5 giúp giữ lời hứa tốt hơn đến đâu?
- Đối chiếu với 4 đóng góp đã nêu ở lời mở đầu: làm được gì, chưa làm được gì.
- **Bài học rút ra:**
  - Kiến thức: conformal risk control, hệ gợi ý hai bước, cách đánh giá một bảo đảm thống kê.
  - Kỹ năng: đọc bài báo, đối chiếu bài báo với code, tái lập trong điều kiện phần cứng hạn chế.
  - **Khó khăn và cách giải quyết:** không có GPU (dùng dự đoán có sẵn); thư viện GNN không cài được trên Mac (tự viết script chia dữ liệu); lỗi pandas 3 và thiếu LaTeX khi vẽ hình.
  - Nhận thức: kết quả trong bài báo cần được kiểm chứng, và giải thưởng không có nghĩa là không có điểm yếu.

---

### Tài liệu tham khảo
Dùng thống nhất một chuẩn (IEEE hoặc APA). Kiểm tra lại năm và nơi công bố của từng bài trước khi nộp.
- [Bài báo chính] G. De Toni et al. You Don't Bring Me Flowers: Mitigating Unwanted Recommendations Through Conformal Risk Control. RecSys 2025.
- [6] A. N. Angelopoulos, S. Bates, A. Fisch, L. Lei, T. Schuster. Conformal risk control. ICLR (bài báo ghi năm 2023; cần kiểm tra lại năm công bố chính thức).
- [7] A. N. Angelopoulos, K. Krauth, S. Bates, Y. Wang, M. I. Jordan. Recommendation systems with distribution-free reliability guarantees. COPA (PMLR), 2023.
- [18] J. Chee et al. Harm mitigation in recommender systems under user preference dynamics. KDD 2024.
- [40] A. Liu, S. Wu, P. Resnick. How to train your YouTube recommender to avoid unwanted videos. ICWSM 2024.
- [44] M. Morik, A. Singh, J. Hong, T. Joachims. Controlling Fairness and Bias in Dynamic Learning-to-Rank. SIGIR 2020.
- [61] Y. Xu, W. Guo, Z. Wei. Two-stage conformal risk control with application to ranked retrieval. arXiv:2404.17769, 2024.
- [3] A. Anderson, R. Kumar, A. Tomkins, S. Vassilvitskii. The dynamics of repeat consumption. WWW 2014.
- Các bài gốc của LightGCL, GFormer, SiReN, SIGFormer, NCF (xem danh mục tham khảo của bài báo).
- CORE Rankings Portal: https://portal.core.edu.au/conf-ranks/

(Số trong ngoặc vuông là số tham khảo trong bài báo.)

### Phụ lục (nơi chứa phần "nặng")
- A. Cài đặt, lệnh chạy, cách xử lý lỗi trên Mac (link tới README của repo).
- B. Công thức đầy đủ (nDCG, Recall, Theorem 1) và mã giả Algorithm 1.
- C. Bảng số liệu đầy đủ.
- D. Các đoạn code chính và phần code đã sửa cho các cải tiến.
- E. Slide thuyết trình tương tác: https://png261.github.io/conformal-unwanted-recs-report/ (có thể kéo thanh để thay đổi λ, α và mức giảm mong muốn).

---

# Phần II. Ghi chú cho người viết (không đưa vào báo cáo)

## A. Nguyên tắc viết để báo cáo dễ đọc

1. **Mở đầu mỗi chương bằng một câu hỏi.** Người đọc biết ngay chương đó để làm gì.
2. **Trực giác trước, công thức sau.** Mỗi công thức có một câu "nói bằng lời" ngay bên dưới.
3. **Dùng một ví dụ xuyên suốt** (mục B).
4. **Mỗi đoạn văn chỉ nói một ý**, câu đầu đoạn nói ý chính.
5. **Mỗi hình và bảng phải có câu kết luận** ngay bên dưới: "Hình này cho thấy…".
6. **Thuật ngữ:** lần đầu xuất hiện thì ghi tiếng Việt kèm tiếng Anh trong ngoặc; sau đó dùng thống nhất một cách gọi.
7. **Cuối mỗi chương có ô "Tóm tắt chương"** gồm 3–4 gạch đầu dòng.
8. **Chuyển phần nặng xuống phụ lục:** chứng minh, bảng số liệu đầy đủ, chi tiết cài đặt.
9. **Dùng ít ký hiệu toán:** chỉ giữ λ, α, k, β.
10. **Tách rõ phần của bài báo và phần của mình:** dùng "bài báo đề xuất…" và "trong báo cáo này, tôi…".

## B. Ví dụ xuyên suốt

> **Câu chuyện của An.** An dùng một ứng dụng video ngắn. Mỗi lần mở app, An thấy 20 video được gợi ý. Có vài video về chủ đề An không muốn xem; An đã bấm "Không gợi ý nữa" nhưng chúng vẫn quay lại. An muốn nói với hệ thống: *"Trong 20 video gợi ý cho tôi, nội dung tôi không muốn xem chỉ được chiếm tối đa α phần trăm."* Bài báo trả lời câu hỏi: **làm sao hệ thống hứa được điều đó, và giữ lời hứa một cách có thể chứng minh?**

Dùng câu chuyện này ở:
- Chương 1: nêu vấn đề.
- Chương 2: giải thích ngưỡng lọc và tập calibration ("những người dùng giống An mà ta đã biết họ báo cáo gì").
- Chương 3: Remove (danh sách của An bị hụt) và Replace (lấp chỗ trống bằng video An đã xem kỹ và không báo cáo).
- Chương 5: cải tiến (ngưỡng riêng cho An, người ít báo cáo, và cho Bình, người hay báo cáo).
- Kết luận: hệ thống có giữ lời hứa với An không.

## C. Danh sách hình và bảng (ít nhưng rõ)

| # | Nội dung | Chương |
|---|---|---|
| Bảng 1.1 | So sánh với các phương pháp trước (✓/✗) | 1 |
| Hình 2.1 | Sơ đồ hệ gợi ý hai bước | 2 |
| Bảng 2.1 | Ví dụ tính tay chọn ngưỡng | 2 |
| Bảng 3.1 | 4 quan sát từ dữ liệu | 3 |
| Hình 3.1 | Ví dụ Remove làm hụt danh sách (trục điểm) | 3 |
| Hình 3.2 | Sơ đồ 5 bước của Algorithm 1 | 3 |
| Bảng 4.1 | Tái lập so với tác giả | 4 |
| Bảng 4.2 | Số lần vượt α | 4 |
| Hình 4.1 | nDCG: Remove so với Replace, 4 mô hình | 4 |
| Hình 5.1 | Ngưỡng chung so với ngưỡng theo nhóm, cho từng nhóm người dùng | 5 |
| Bảng 5.1 | Số lần vượt α trước và sau hiệu chỉnh thận trọng | 5 |
| Bảng 5.2 | Tổng hợp các cải tiến | 5 |
| Bảng 6.1 | Ưu điểm và hạn chế | 6 |

## D. Phân bổ độ dài (ví dụ cho báo cáo khoảng 30 trang)

| Phần | Tỉ lệ | Số trang |
|---|---|---|
| Lời mở đầu, thuật ngữ | 5% | 1–2 |
| Chương 1 | 12% | 3–4 |
| Chương 2 | 13% | 4 |
| Chương 3 | 20% | 6 |
| Chương 4 | 22% | 6–7 |
| Chương 5 | 18% | 5–6 |
| Chương 6, kết luận | 10% | 3 |

Điều chỉnh theo số trang giảng viên yêu cầu. Chương 4 và 5 là phần thể hiện công sức riêng của bạn, nên không cắt bớt hai chương này.

## E. Việc cần làm tiếp

| Việc | Phục vụ mục | Thời gian ước tính |
|---|---|---|
| Chạy phương án A (16 cấu hình × 1 run) | 4.2–4.5 | ~70 phút máy chạy |
| Cải tiến 2: hiệu chỉnh thận trọng cho Replace | 5.2 | ~2–3 giờ |
| Cải tiến 1: ngưỡng theo nhóm người dùng | 5.1 | ~4–6 giờ |
| Cải tiến 3 (tùy chọn): rủi ro theo vị trí | 5.3 | ~3–4 giờ |
| Vẽ các hình minh họa 2.1, 3.1, 3.2 | 2, 3 | ~1 giờ |
| Tóm tắt các bài [6], [7], [18] | 1.3, 2.3 | ~1 giờ |
| Kiểm tra lại năm và nơi công bố của tài liệu tham khảo | TLTK | ~30 phút |
