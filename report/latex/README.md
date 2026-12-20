# Báo cáo LaTeX

Cấu trúc: mỗi chương là một thư mục; mỗi section và subsection là một file riêng.

```
main.tex                 # khung chính, thông tin trang bìa, bật/tắt dàn ý
preamble.tex             # gói và macro (\cauhoi, \tomtatchuong, \ychinh, \dany, \todo)
frontmatter/             # trang bìa, mở đầu, bảng thuật ngữ
chapters/chN_xxx/
  chapter.tex            # \chapter + \input các section
  sN_M_xxx.tex           # một section
  sN_M_xxx/ssN_M_K.tex   # các subsection của section đó
backmatter/              # kết luận, tài liệu tham khảo, phụ lục
figures/  tables/        # hình và bảng (mỗi hình/bảng một file)
```

Biên dịch: `tectonic main.tex` (hoặc `xelatex main.tex` hai lần). Khi nộp, đổi `\showoutlinetrue` thành `\showoutlinefalse` trong `main.tex` để ẩn các khối dàn ý.
