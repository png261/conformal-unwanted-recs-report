# Ghi chú từ bài trình bày của tác giả (ACM RecSys 2025, 11 phút)

Video: https://www.youtube.com/watch?v=x3MspBiBinE — kênh ACM RecSys. Bản chép lời tự động: `paper/talk_transcript_x3MspBiBinE.txt`.

| Mốc | Nội dung | Dùng ở đâu trong báo cáo |
|---|---|---|
| 0:00 | Động lực: hệ gợi ý từng gợi ý video gây ám ảnh cho phụ nữ mang thai (tin tức). Công cụ giảm thiểu hiện có: ít người biết, kém hiệu quả → người dùng tự nghĩ ra "folk theories". | 1.1 |
| 0:50 | Câu hỏi: giảm nội dung không mong muốn chỉ bằng phản hồi nhị phân (gợi ý / đừng gợi ý), **có bảo đảm lý thuyết**. | 1.2 |
| 1:31 | KuaiRand là bộ dữ liệu duy nhất (theo tác giả biết) có tín hiệu "do not recommend" tường minh. Hai phát hiện: (1) vẫn có xác suất gặp lại video đã báo cáo; (2) thời gian xem rất ngắn là dấu hiệu (proxy) của video không mong muốn → cơ sở cho W% > β. | 3.1, 3.5 |
| 2:13 | Pipeline hai bước: kho video → lọc theo điểm s với ngưỡng λ → xếp hạng lại, lấy top-k. Rủi ro = tỉ lệ video người dùng báo cáo. | 2.1, 3.2 |
| 3:23 | CRC cho bảo đảm **mẫu hữu hạn, không phụ thuộc phân phối** (finite-sample, distribution-free) cho rủi ro **kỳ vọng**, với mọi α người dùng chọn, nếu hàm rủi ro thỏa điều kiện. | 2.3, 3.3 |
| 4:00 | Hạn chế của Remove: lọc càng nhiều càng ít video → Replace bằng video đã xem và thích, chọn trước theo thời gian xem lần đầu. | 3.4, 3.5 |
| 4:42 | Kết quả: tác giả nói "kiểm soát rủi ro gần như hoàn hảo với mọi mô hình và mọi chiến lược"; Replace cho danh sách dài hơn, nDCG cao hơn; Remove đạt giảm 100% nhưng phải gợi ý 0 video. | 4.3, 4.4 (đối chiếu: số liệu thô cho thấy Replace vượt α nhẹ khi lấy trung bình) |
| 5:40 | Tùy mô hình phải thay ít/nhiều video; giảm 100% thì toàn video đã xem → **mất tính bất ngờ (serendipity)**. Phải chọn video an toàn cẩn thận, nếu không sẽ phá bảo đảm (đường β thấp lệch khỏi đường chéo). | 4.4, 4.5, 6.2 |
| 6:44 | Q&A 1: mở rộng sang nội dung *tương tự* video đã báo cáo? Tác giả: là câu hỏi mở; nguồn video an toàn khác: video được cộng đồng đánh giá cao, video bạn bè thích (cả khi cold-start); thiếu dữ liệu để kiểm chứng, và phải cẩn thận vì các giả định khi dựng ngưỡng λ. | 6.2, 6.3 |
| 8:10 | Q&A 2: chất lượng gợi ý giảm? Tác giả: nDCG có giảm; đánh giá dùng thời gian xem ở lần xem thứ hai (có trong dữ liệu) nên tương đối thực tế; người dùng xem lại thường xem lâu hơn; bộ xếp hạng lại đơn giản (NCF) có thể cải thiện, ví dụ đưa thông tin "đã xem" vào; đồng ý Replace có thể làm hiệu năng dài hạn kém đi. | 4.4, 6.2, 6.3 |
