# analysis — chạy lại thực nghiệm

Thư mục này chứa toàn bộ mã sinh số liệu, bảng và hình cho Mục 5–9 của báo cáo.
Mọi lượt xe, thời gian chờ và thời gian phục vụ đều là **dữ liệu mô phỏng**. Quy mô nhu cầu được hiệu chỉnh từ số liệu công bố, các tham số còn lại là giả định.

## Cài đặt

Cần Python 3.9 trở lên và bốn gói:

```bash
python3 -m venv .venv
.venv/bin/pip install numpy scipy matplotlib pillow
```

`scipy` dùng cho bước ghép ca (`r3_analysis.py`). `pillow` dùng để đọc ảnh Google Maps (`gmaps.py`, được `run_analysis.py` gọi lại).

Bộ phiên bản đã chạy thử: Python 3.9.6, numpy 2.0.2, scipy 1.13.1, matplotlib 3.9.4, Pillow 11.3.0.

## Chạy

Chạy **từ thư mục gốc repo**, vì mã import theo dạng gói `FinalProject.analysis.*`. Nếu không dùng `.venv` thì thay `.venv/bin/python` bằng `python3`.

| Bước | Lệnh | Thời gian | Việc làm |
|---|---|---|---|
| 1 | `.venv/bin/python -m unittest FinalProject.analysis.test_simulate -v` | ~1 giây | Ba kiểm tra hồi quy cho việc đổi số kênh đúng ranh giới giờ |
| 2 | `.venv/bin/python -m FinalProject.analysis.run_analysis` | ~1 phút | Phân tích chính, Mục 5–6 |
| 3 | `.venv/bin/python -m FinalProject.analysis.r3_analysis` | ~40 giây | Ghép ca và đánh giá A0/A1/A2, Mục 7–9 |
| 4 | `.venv/bin/python -m FinalProject.analysis.review_checks` | ~1 phút | Lặp lại 30 lần, tách hai nguyên nhân, A2 khi chỉ xe đã chờ mới trả trước (Bảng `r3_replications.tex`, Mục 8.1) |

Chạy bước 3 sau bước 2, vì `r3_analysis.py` dùng lại tham số và hàm mô phỏng của `run_analysis.py`.

Sau khi chạy, biên dịch lại báo cáo để số mới vào PDF (xem [../README.md](../README.md)).

### Bước tùy chọn

- `.venv/bin/python -m FinalProject.analysis.gmaps`: đọc lại 14 ảnh "Giờ đông khách" trong `data/gmaps/` (2 trạm × 7 ngày), ghi `data/gmaps_popular_times.csv` và in tỷ trọng theo giờ.
- `.venv/bin/python -m FinalProject.analysis.extension_analysis`: phần mở rộng (định vị, kịch bản, học máy). Phần này **không có trong báo cáo**; đầu ra `ext_*` chưa sinh lại với bộ mô phỏng đã sửa.

## Các file mã

| File | Nội dung |
|---|---|
| `simulate.py` | Mô phỏng sự kiện rời rạc: xe đến, xếp hàng, bơm, thanh toán; số kênh đổi theo giờ; khách bỏ đi khi hàng quá dài |
| `queueing.py` | Công thức M/M/c (Erlang C) để đối chiếu với mô phỏng |
| `run_analysis.py` | Tham số chung và phân tích chính |
| `r3_analysis.py` | Ghép lịch ca bằng quy hoạch nguyên (MILP), so sánh ba phương án, độ nhạy và sự cố |
| `gmaps.py` | Đọc chiều cao cột từ ảnh chụp Google Maps |
| `extension_analysis.py` | Phần mở rộng, không dùng trong báo cáo |
| `review_checks.py` | Kiểm tra bổ sung sau rà soát: lặp lại 30 lần, tách nguyên nhân, A2 chỉ cho xe đã chờ |
| `test_simulate.py` | Kiểm tra hồi quy cho `simulate.py` |

## Mỗi lệnh làm gì và ghi ra đâu

**`run_analysis.py`** chạy lần lượt các bước sau. Số trong ngoặc là số bước trong log.

- [0] Hiệu chỉnh quy mô nhu cầu từ số liệu Hà Nội.
- [1] Sinh dữ liệu AS-IS 20 ngày.
- [2] Kiểm định mô phỏng với Erlang C; [2b] kiểm tra hội tụ; [2c] kiểm tra giả định một pha hay hai pha (bơm + thanh toán).
- [3] Tải AS-IS theo giờ.
- [4] Tối ưu số kênh theo giờ.
- [5] So sánh A0/A1/A2.
- [6] Độ nhạy theo nhu cầu, [6b] theo E[S], [6c] theo CV và ngưỡng bỏ đi; [6d] đối chiếu với Google Maps.
- [7] Rủi ro thiếu người.
- [8] Xuất hình.

Đầu ra:

- `../tables/tab_*.tex`: bảng chèn thẳng vào báo cáo.
- `../figures/fig_*.png`, `../figures/r2_*.png`.
- `data/requests_asis_simulated.csv`, `data/lambda_by_hour.csv`, `data/comparison.csv`, `data/run_log.txt`.

**`r3_analysis.py`** chạy: [1] số kênh cần theo giờ; [2] ghép ca (ca 8 tiếng có 30 phút nghỉ, tối đa 4 ca 4 tiếng); [2b] lịch riêng cho từng trạm theo Google Maps; [3] so sánh 20 ngày; [5]–[8] lượng xe thay đổi, thiếu một người ca chiều, độ nhạy E[S], CV và ngưỡng bỏ đi.

Đầu ra:

- `../tables/r3_comparison.tex`, `../tables/r3_channels.tex`.
- `../figures/r3_*.pdf`.
- `data/r3_shift_plan.csv`, `data/r3_results.csv`, `data/r3_run_log.txt`.

Log đầy đủ của mỗi lần chạy nằm trong `data/run_log.txt` và `data/r3_run_log.txt`. Đây là chỗ đầu tiên nên xem khi số trong báo cáo khác số vừa chạy.

**Không sửa tay** các bảng trong `../tables/`; sửa tham số rồi chạy lại.

## Tham số chính

Tất cả nằm ở đầu `run_analysis.py`. Đổi ở đó rồi chạy lại bước 2 và 3.

| Tham số | Giá trị | Ý nghĩa |
|---|---|---|
| `DAYS` | 20 | Số ngày mô phỏng cho so sánh chính |
| `SEED` | 20260117 | Seed ngẫu nhiên; độ nhạy dùng seed riêng, 30 ngày |
| `OPEN_HOUR`, `HOURS` | 6, 16 | Cửa sổ phân tích 06:00–22:00 |
| `SERVERS_ASIS` | 6 mỗi giờ | Số nhân viên bơm hiện tại (A0) |
| `C_MAX` | 8 | Số vòi, tức số kênh tối đa |
| `SERVICE_ASIS` | ô tô 4,0; xe máy 1,5 phút | Thời gian ở trụ AS-IS |
| `PAY_SHARE` | 0,20 | Pha thanh toán chiếm 20% thời gian ở trụ; A2 bỏ pha này |
| `CV_SERVICE` | 0,8 | Hệ số biến thiên của thời gian phục vụ |
| `BALK_QUEUE` | 20 | Hàng có từ 20 xe thì khách mới đến bỏ đi |
| `TARGET_WQ_MEAN`, `TARGET_T`, `TARGET_TAIL` | 2 phút; 5 phút; 5% | Ngưỡng đạt: chờ trung bình ≤ 2 phút, tỷ lệ chờ quá 5 phút ≤ 5% |
| `TECH_COST_DAY` | 250.000 đ | Chi phí ứng dụng trả trước và QR mỗi ngày (giả định) |

## Kết quả có lặp lại được không

- **`run_analysis.py`:** cùng seed thì bảng `.tex` và file `.csv` ra giống hệt bản đã commit (đã kiểm tra với bộ phiên bản ở trên). File `.png` có thể khác từng byte do khác bản matplotlib, nhưng nội dung hình không đổi.
- **`r3_analysis.py`:** bài ghép ca có nhiều lịch cùng tối ưu (cùng số giờ trả lương). Bản scipy khác có thể chọn một lịch khác, nên vài chỉ số lệch nhỏ. Ví dụ với scipy 1.13.1, tỷ lệ xe phải chờ của A2 là 40,2% thay vì 40,7%. Giờ trả lương trong bảng so sánh (A0 96, A1 96, A2 80) và kết luận không đổi.

## Ngoài phạm vi thư mục này

Hai sơ đồ BPMN (Hình 2 và Hình 8) không sinh bằng Python. Chúng được vẽ bằng TikZ trong `../role_1.tex` và `../role_3.tex`. Bản PNG 300 dpi nằm ở `../figures/bpmn_asis_300dpi.png` và `../figures/bpmn_tobe_300dpi.png`.
