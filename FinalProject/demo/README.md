# demo — trang localhost minh họa cách tính

Trang web chạy trên máy, cho kéo thả tham số và xem từng bước tính của báo cáo.
Server gọi lại đúng mã trong `../analysis/`, không viết lại công thức.

## Chạy

Từ thư mục gốc repo (cần `numpy` và `scipy`, xem [../analysis/README.md](../analysis/README.md)):

```bash
.venv/bin/python -m FinalProject.demo.server            # http://localhost:8000
.venv/bin/python -m FinalProject.demo.server --port 8080
```

## Trang có gì

| Phần | Kéo thả được | Mã dùng lại |
|---|---|---|
| Thanh bên | Mọi tham số: nhu cầu, thời gian phục vụ, ngưỡng, chi phí, mô phỏng | `run_analysis.py` |
| Bước 1 | Tỷ trọng lượt xe từng giờ | `run_analysis.py` |
| Bước 2 | Số nhân viên A0 từng giờ | `queueing.py` |
| Bước 3 | Chọn giờ và phương án, xem Erlang C thay số từng bước | `queueing.py` |
| Bước 4 | Lịch ca tối ưu của A1, A2 | `r3_analysis.shift_plan` |
| Bước 5 | Mô phỏng 20 ngày, tự chạy lại sau khi thả chuột | `simulate.py` |

Thanh "Tỷ lệ khách trả trước (A2)" không có trong báo cáo. Báo cáo giả định 100%, cũng là giá trị mặc định ở đây.

Với tham số mặc định, trang cho đúng số của báo cáo: 96 / 96 / 80 giờ trả lương, xe chờ quá 5 phút giờ 17–19 là 6,2% / 0,5% / 0,1%.
