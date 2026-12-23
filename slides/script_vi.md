# Kịch bản thuyết trình, bản 10 phút

Dùng với `slides/main.pdf` (17 slide và 11 slide phụ lục, 37 trang). Bản đầy đủ: `script_full_vi.md` (không có trong repo).

- **[bấm]** nghĩa là chuyển sang trang PDF tiếp theo.
- Độ dài: 1534 tiếng, khoảng 10,3 phút nếu nói 170 tiếng mỗi phút và mất 3 giây mỗi lần chuyển trang, chưa tính hỏi đáp.
- Bị trễ? Ở slide 11 bỏ câu về 15 cấu hình, và ở slide 15 chỉ nêu giới hạn đầu và cuối.
- Đổi "tôi" thành "em" nếu trình bày trước thầy cô.
- Câu hỏi dễ gặp: xem cuối `script_full_vi.md`.

## Slide 1. Tiêu đề

*PDF trang 1 · khoảng 0:25*

Xin chào thầy cô và các bạn. Tôi là Nguyễn Hữu Phương. Đề tài của tôi là giảm thiểu gợi ý không mong muốn với bảo đảm thống kê, bằng kiểm soát rủi ro conformal. Nội dung dựa trên bài báo tại RecSys 2025 của Giovanni De Toni và các cộng sự; slide được phỏng theo bài nói của chính tác giả.

## Slide 2. Vấn đề

*PDF trang 2–3 · khoảng 0:35*

Hệ gợi ý đôi khi đẩy nội dung có hại đến người dùng. Ví dụ, báo cáo này cho thấy TikTok đưa video về rối loạn ăn uống và tự gây hại đến người dùng trẻ. Nền tảng có nút "Không quan tâm", nhưng nhiều người không biết đến nó, hoặc bấm rồi mà chẳng thấy thay đổi mấy.

**[bấm]** Tác giả ví nó với nút xin sang đường: ta bấm, và không bao giờ chắc là nó có tác dụng.

## Slide 3. Câu hỏi nghiên cứu

*PDF trang 4 · khoảng 0:20*

Như vậy, các công cụ hiện có ít người biết, hiệu quả hạn chế, và không có bảo đảm lý thuyết. Câu hỏi là: làm sao giảm gợi ý không mong muốn *một cách có chứng minh*, khi chỉ có phản hồi *nhị phân*, tức là người dùng báo cáo video hoặc không?

## Slide 4. Dữ liệu thực tế cho thấy gì?

*PDF trang 5–6 · khoảng 0:40*

Các tác giả phân tích KuaiRand, dữ liệu từ Kuaishou, một nền tảng Trung Quốc tương tự TikTok, với khoảng 27 nghìn người dùng. Khoảng 2,6% video được chiếu lại cho người đã từng xem. Mỗi dòng cho biết lần xem đầu và lần xem thứ hai: dấu tích xanh là không báo cáo, dấu chéo đỏ là có báo cáo.

**[bấm]** Hãy nhìn hai dòng cuối. Những video này đã bị báo cáo nhưng vẫn được chiếu lại. Tỉ lệ rất nhỏ, khoảng 0,1% số lượt xem lại, nhưng nó có xảy ra.

## Slide 5. Hệ gợi ý có kiểm soát rủi ro

*PDF trang 7–9 · khoảng 0:40*

Ta bắt đầu từ hệ gợi ý hai bước. Mỗi video được chấm điểm, ta giữ những video đạt ngưỡng lambda, rồi xếp hạng lại và hiển thị k video đầu.

**[bấm]** Rủi ro là tỉ lệ video bị người dùng đánh dấu trong danh sách gợi ý. Ở đây 2 trên 8 video bị đánh dấu, nên rủi ro là một phần tư.

**[bấm]** Vậy câu hỏi kỹ thuật là: chọn lambda thế nào để rủi ro kỳ vọng không vượt quá mức alpha, mà chất lượng gợi ý vẫn tốt nhất có thể?

## Slide 6. Hiệu chỉnh ngưỡng

*PDF trang 10–12 · khoảng 0:40*

Lời giải là kiểm soát rủi ro conformal. Ta chỉ cần một hàm chấm điểm và một tập hiệu chỉnh, tức là dữ liệu cũ được để riêng ra. Đường cong này chỉ để minh họa. Lambda càng tăng, ta lọc càng nhiều, nên rủi ro càng giảm.

**[bấm]** Người dùng chọn alpha, là đường màu đỏ. Ta lấy lambda tại điểm hai đường cắt nhau, ở đây là 0,72.

**[bấm]** Có một điều kiện quan trọng: rủi ro phải giảm đơn điệu theo lambda. Xin mọi người nhớ điều kiện này.

## Slide 7. Bảo đảm lý thuyết

*PDF trang 13 · khoảng 0:25*

Đây là công thức. Lambda mũ là ngưỡng nhỏ nhất mà rủi ro đo được, cộng một khoản dự phòng nhỏ theo cỡ mẫu, vẫn không vượt quá alpha. Khi đó, với mọi alpha, rủi ro kỳ vọng của người dùng mới không vượt quá alpha. Điều này cần dữ liệu mới giống dữ liệu hiệu chỉnh, và chỉ đúng *về trung bình*, không phải cho từng người.

## Slide 8. Vì sao chỉ loại bỏ là chưa đủ?

*PDF trang 14–16 · khoảng 0:35*

Nhưng lọc có tác dụng phụ. Với lambda bằng 0,3, trong 20 video ta còn 10.

**[bấm]** Với 0,5 thì chỉ còn đúng một. Người dùng quá khắt khe sẽ nhận một danh sách gần như trống.

**[bấm]** Vì vậy các tác giả không chỉ *loại bỏ* video rủi ro, mà *thay thế* chúng bằng video an toàn: những video người dùng đã xem và có lẽ đã thích.

## Slide 9. Kết quả chính

*PDF trang 17–18 · khoảng 0:40*

Đây là kết quả với bốn mô hình và hai chiến lược. Ở biểu đồ bên trái, trục ngang là mức giảm người dùng mong muốn, trục dọc là mức giảm thực tế. Các đường bám khá sát đường chéo lý tưởng, nên kiểm soát rủi ro có hiệu quả với cả hai chiến lược.

**[bấm]** Khác biệt nằm ở hai biểu đồ còn lại. Khi giảm 100%, Remove trả về danh sách trống, còn Replace vẫn giữ được khoảng 9 trên 20 video. Chất lượng xếp hạng cũng giảm từ từ hơn: nDCG còn khoảng 0,26 thay vì về 0.

## Slide 10. Hạn chế

*PDF trang 19 · khoảng 0:20*

Tác giả nêu bốn hạn chế. Tôi chỉ nhấn mạnh hai hạn chế cuối: chỉ có một ngưỡng chung cho mọi người, và bảo đảm chỉ đúng về trung bình. Phần thực nghiệm của tôi đo xem hai hạn chế này lớn đến đâu.

## Slide 11. Thực nghiệm của tôi (1): bảo đảm có được giữ không?

*PDF trang 20 · khoảng 0:50*

Từ đây là phần của tôi. Trước hết, tôi chạy lại 15 cấu hình của tác giả: 12 cấu hình trùng hoàn toàn, 3 cấu hình còn lại chỉ lệch ở một mức alpha. Vậy kết quả tái lập được.

Nhưng tái lập được con số chưa có nghĩa là bảo đảm được giữ. Tôi chia lại dữ liệu 200 lần và nhìn số liệu thô. Trên hình, điểm nằm trên đường đứt là rủi ro vượt alpha. Với quy trình gốc, đường đỏ, Replace vượt alpha ở 10 trên 24 mức. Lý do là bước hiệu chỉnh xếp hạng theo một thứ tự, còn bước kiểm tra theo thứ tự khác. Khi dùng cùng một thứ tự, đường xanh, không mức nào bị vượt. Chia dữ liệu theo người dùng, đúng như định lý giả định, cũng vậy.

Tôi cũng thử trên Yambda, dữ liệu nghe nhạc của Yandex Music có nút "không thích". Ở đó Replace không giữ được bảo đảm, vì bài đã nghe lại vẫn bị không thích.

Kết luận: trên KuaiRand, bảo đảm được giữ khi bước hiệu chỉnh thỏa đúng điều kiện.

## Slide 12. Thực nghiệm của tôi (2): tốn bao nhiêu, và ai chịu?

*PDF trang 21 · khoảng 0:45*

Câu hỏi tiếp theo: bảo đảm này tốn bao nhiêu, và ai chịu? Giảm một nửa rủi ro làm nDCG giảm từ 0,607 xuống 0,403, tức mất khoảng một phần ba. Với Remove, danh sách của 99% người dùng bị thay đổi, trong khi chỉ 3,3% người dùng thật sự có video bị báo cáo.

Trên hình, đường đứt là alpha. Nhóm hay báo cáo, đường trên, vẫn chịu rủi ro gấp 2,8 lần alpha, còn nhóm ít báo cáo vẫn bị lọc dù vốn đã ở dưới alpha.

Nguyên nhân nằm ở điểm rủi ro: AUC chỉ 0,586, gần với đoán ngẫu nhiên. Nói gọn, bộ lọc không biết ai hay báo cáo, cũng không biết video nào sẽ bị báo cáo.

## Slide 13. Cải tiến: học điểm rủi ro từ các báo cáo

*PDF trang 22 · khoảng 0:40*

Từ đó tôi thử một cải tiến: học điểm rủi ro từ chính các báo cáo. Bài báo dùng điểm của LightGCL, vốn không được huấn luyện trên nhãn báo cáo.

Bên trái là dữ liệu: mỗi lượt tương tác trong tập huấn luyện là một mẫu, nhãn là có bị báo cáo hay không. Ở giữa là mô hình: cây tăng cường, tức gradient-boosted trees, cộng dần các cây quyết định nhỏ, mỗi cây sửa lỗi của các cây trước, để dự đoán người dùng có báo cáo video hay không. Đầu vào là tỉ lệ báo cáo, số tương tác và tỉ lệ thời gian xem, của người dùng và của video. Bên phải là kết quả: xác suất bị báo cáo, đổi dấu thành điểm rủi ro.

Chỉ có điểm rủi ro thay đổi; ngưỡng, bước lọc và bảo đảm giữ nguyên, vì kiểm soát rủi ro conformal dùng được với mọi điểm số.

## Slide 14. Kết quả của cải tiến

*PDF trang 23 · khoảng 0:40*

Đây là kết quả. Đường xanh lá là cây tăng cường, đường xanh dương là LightGCL. Ở cùng mức giảm 50%, nDCG tăng từ 0,403 lên 0,592, gần bằng mức chưa lọc là 0,607. Để tránh một video bị báo cáo, bộ lọc chỉ phải thay 35 video thay vì 311. Rủi ro của nhóm hay báo cáo giảm từ 2,8 xuống 1,4 lần alpha, và không mức alpha nào bị vượt. Trên Yambda, dữ liệu nghe nhạc, nDCG tăng từ 0,370 lên 0,529.

## Slide 15. Giới hạn của cải tiến

*PDF trang 24 · khoảng 0:35*

Nhưng cải tiến này có ba giới hạn, ứng với ba biểu đồ. Một, khi các điều kiện của định lý được thỏa, bộ lọc chặt hơn với mọi điểm số: mức cải thiện có bảo đảm là từ 0,237 lên 0,399, chứ không phải từ 0,403 lên 0,592. Hai, khi mô hình chỉ học từ quá khứ, trên Yambda mức cải thiện chỉ còn khoảng một phần ba, và một phép đếm đơn giản cũng đạt mức đó. Ba, điểm rủi ro mới dễ bị tác động: chỉ cần 28 tài khoản, tức 0,5%, cùng báo cáo một video, video đó bị lọc ở 66% số lần xuất hiện với người khác.

## Slide 16. Kết luận

*PDF trang 25 · khoảng 0:30*

Tóm lại, có ba ý. Bài báo cho một bộ lọc đặt sau hệ gợi ý, chỉ cần tín hiệu có hoặc không, giữ rủi ro trung bình không vượt alpha. Thực nghiệm của tôi cho thấy bảo đảm được giữ khi hiệu chỉnh đúng điều kiện, nhưng chi phí cao và phân bố không đều. Cây tăng cường huấn luyện trên nhãn báo cáo giảm được phần lớn chi phí đó. Điều còn mở là bảo đảm vẫn chỉ đúng về trung bình, và điểm rủi ro mới dễ bị tác động khi nhiều tài khoản cùng báo cáo.

## Slide 17. Cảm ơn

*PDF trang 26 · khoảng 0:10*

Xin cảm ơn thầy cô và các bạn đã lắng nghe. Tôi rất sẵn lòng trả lời câu hỏi.

## Phụ lục (mục lục và A1–A10)

*PDF trang 27–37 · không trình bày, chỉ mở khi được hỏi. Trang 27 là mục lục của phụ lục.*

- **A1 (trang 28), tái lập:** bảng 15 cấu hình; 12 cấu hình trùng hoàn toàn về ngưỡng, rủi ro và độ dài danh sách.
- **A2 (trang 29), bảo đảm trên KuaiRand:** quy trình gốc, Replace vượt alpha ở 10/24 mức; cùng thứ tự xếp hạng hoặc chia theo người dùng thì 0/24; bỏ khoản dự phòng thì 14/24.
- **A3 (trang 30), Remove và Replace ở mức giảm 50%:** nDCG của tác giả và nDCG tính lại cho bốn mô hình.
- **A4 (trang 31), vì sao chi phí cao:** AUC và số mục phải lọc cho mỗi báo cáo tránh được; ba trong bốn mô hình không hơn rõ điểm ngẫu nhiên.
- **A5 (trang 32), Yambda:** giới thiệu bộ dữ liệu và bảng số mức alpha bị vượt. Danh sách chỉ gồm bài nghe lại vẫn có rủi ro 0,527%, gấp 3,6 lần alpha nhỏ nhất, nên Replace không giữ được bảo đảm với nhạc.
- **A6 (trang 33), cách huấn luyện điểm rủi ro:** mẫu và nhãn, công thức tỉ lệ co (m = 100 cho người dùng, 20 cho mục), sáu đặc trưng, đếm chéo năm phần để đặc trưng không chứa nhãn của chính nó, cấu hình cây tăng cường.
- **A7 (trang 34), cải tiến, chất lượng và chi phí:** tích hai tỉ lệ báo cáo, không cần huấn luyện, đạt nDCG 0,590 so với 0,592 của cây tăng cường; khi thỏa điều kiện của định lý là 0,399 so với 0,237.
- **A8 (trang 35), cải tiến theo nhóm:** nhóm hay báo cáo từ 2,8 xuống 1,4 lần alpha; trên Yambda nhóm này bị lọc quá mức (còn 5,9 bài).
- **A9 (trang 36), chia theo thời gian:** 0,404 lên 0,457, so với 0,370 lên 0,529 khi chia ngẫu nhiên; bảo đảm giữ ở cả 24 mức.
- **A10 (trang 37), báo cáo phối hợp:** 28 tài khoản (0,5%) cùng báo cáo 100 video thì các video này bị lọc ở 65,9% số lần xuất hiện với người khác, so với 6,9%.