# Giảm hàng chờ giờ cao điểm tại cửa hàng xăng dầu nội thành Hà Nội

Dự án cuối kỳ môn Khoa học Dịch vụ (INT3501), Nhóm 8.

Đề tài hỏi một câu đơn giản: chỉ đổi số nhân viên bơm theo từng giờ, không thêm giờ công, thì hàng chờ giờ cao điểm có đạt ngưỡng chấp nhận không. Câu trả lời của nhóm là có. Cửa hàng không thiếu người, mà người có mặt sai giờ.

Mọi lượt xe, thời gian chờ và thời gian phục vụ dưới đây là dữ liệu mô phỏng. Quy mô nhu cầu được hiệu chỉnh từ số liệu công bố của Hà Nội. Các tham số còn lại là giả định, nêu rõ trong báo cáo.

## Sản phẩm nộp

| Sản phẩm | File |
|---|---|
| Báo cáo | [Nhom08_…_BaoCao.pdf](<FinalProject/Nhom08_GIẢM HÀNG CHỜ GIỜ CAO ĐIỂM TẠI CỬA HÀNG XĂNG DẦU NỘI THÀNH HÀ NỘI_BaoCao.pdf>) |
| Slide thuyết trình (16 trang) | [Giảm hàng chờ giờ cao điểm.pdf](<FinalProject/Giảm hàng chờ giờ cao điểm.pdf>) |
<!-- | Sơ đồ BPMN AS-IS, 300 dpi | [bpmn_asis_300dpi.png](FinalProject/figures/bpmn_asis_300dpi.png) | -->
<!-- | Sơ đồ BPMN TO-BE, 300 dpi | [bpmn_tobe_300dpi.png](FinalProject/figures/bpmn_tobe_300dpi.png) | -->

## Kết quả chính

Lịch ca theo giờ (A1) đưa giờ 17–19 về dưới ngưỡng mà không tốn thêm giờ công. Lịch hiện tại (A0) có 6,2% xe chờ quá 5 phút trong giờ 17–19, vượt ngưỡng 5%. A1 hạ con số này xuống 0,5% với cùng 96 giờ trả lương mỗi ngày. A2 thêm trả tiền trước qua ứng dụng, nên cần ít người hơn, còn 80 giờ.

| Chỉ số | Ngưỡng | A0 · hiện tại | A1 · lịch theo giờ | A2 · trả trước |
|---|---|---|---|---|
| Giờ trả lương mỗi ngày (giờ) | – | 96 | 96 | 80 |
| Chi phí nhân lực và công nghệ (triệu đồng/ngày) | – | 5,6 | 5,6 | 4,9 |
| Thời gian chờ trung bình, cả ngày (phút) | ≤ 2 | 0,6 | 0,4 | 0,4 |
| Xe chờ quá 5 phút, giờ 17–19 (%) | ≤ 5 | 6,2 | 0,5 | 0,1 |
| Khách bỏ đi, giờ 17–19 (%) | ≤ 1 | 2,3 | 0,2 | 0,1 |

Nguồn: mô phỏng 20 ngày, bảng so sánh ở Mục 8 của báo cáo. Ngưỡng do nhóm đặt. Chi phí công nghệ của A2 là giả định 250.000 đồng mỗi ngày.

## Quy trình hiện tại (AS-IS)

![BPMN AS-IS](FinalProject/figures/bpmn_asis_300dpi.png)

Sơ đồ AS-IS chỉ ra chỗ khách phải chờ và chỗ quy trình hay lỗi. Khách chờ ở hàng xe trước trụ, và bỏ đi khi hàng có từ 20 xe. Khi khách trả bằng QR mà ngân hàng không báo có kịp, nhân viên phải thu lại bằng tiền mặt. Ba mốc $a_i$, $b_i$, $d_i$ trên sơ đồ là các thời điểm cần ghi lại để đo thời gian chờ và thời gian phục vụ (Hình 2 trong báo cáo).

## Nhu cầu và điểm nghẽn

![Lượt xe theo giờ so với Google Maps](FinalProject/figures/r2_gmaps.png)

Lượt xe trong ngày lên xuống gấp đôi, còn cửa hàng giữ 6 nhân viên ở mọi giờ. Giờ đông nhất là 18–19, gấp đôi giờ vắng nhất. Nhóm đối chiếu giả định của mô hình (cột xanh nhạt) với biểu đồ "Giờ đông khách" của hai trạm trên Google Maps. Hai trạm thật xác nhận đỉnh chiều, nhưng không có đỉnh sáng như giả định. Vì chỉ có hai trạm, báo cáo vẫn dùng giả định làm đường cơ sở và dùng số Google Maps để kiểm lại (Mục 6.1).

![Hệ số tải theo giờ của lịch hiện tại](FinalProject/figures/r2_asis_load.png)

Với 6 người cố định, ba khung giờ cao điểm gần như không còn ai rảnh. Hệ số tải là tỷ lệ thời gian nhân viên bận, càng gần 1 thì hàng càng dài nhanh. Giờ 18–19 có hệ số tải gần 1, và theo công thức hàng đợi thì 64% xe phải chờ quá 5 phút. Trong khi đó, giờ trưa còn dư người (Mục 6.3).

## Giải pháp: số người theo giờ và lịch ca

![Số kênh mỗi giờ của ba phương án](FinalProject/figures/readme/r3_staffing.png)

A1 dời người từ giờ vắng sang giờ đông. Mỗi giờ, mô hình chọn số người ít nhất vẫn đạt cả ba ngưỡng chờ. Kết quả là 7 người ở giờ cao điểm và 4–5 người ở giờ vắng, thay cho 6 người suốt ngày (Mục 7.1).

![Lịch ca của A1 và giờ trả lương](FinalProject/figures/readme/r3_shifts.png)

Số người theo giờ sau đó được ghép thành ca làm thật. Mỗi ca dài 8 tiếng có 30 phút nghỉ, hoặc là ca ngắn 4 tiếng. Bài toán ghép ca chọn lịch có ít giờ trả lương nhất. Với A1, lịch tối ưu cần 96 giờ, bằng đúng lịch hiện tại (Mục 7.2).

## Quy trình mới (TO-BE)

![BPMN TO-BE](FinalProject/figures/bpmn_tobe_300dpi.png)

Ở A2, khách có mã đơn trả tiền trước khi bơm, nên không còn bước đếm và thối tiền ở trụ. Hóa đơn điện tử tự gửi về ứng dụng. Khách không có mã đơn vẫn được phục vụ như AS-IS. Mô hình giả định thời gian ở trụ giảm 20%, nên lợi ích thật phụ thuộc vào tỷ lệ khách chịu trả trước (Hình 8, Mục 7.3).

## Chạy lại thực nghiệm

Chạy từ thư mục gốc repo:

```bash
python3 -m venv .venv
.venv/bin/pip install numpy scipy matplotlib pillow
.venv/bin/python -m unittest FinalProject.analysis.test_simulate -v
.venv/bin/python -m FinalProject.analysis.run_analysis
.venv/bin/python -m FinalProject.analysis.r3_analysis
```

Chi tiết từng bước, đầu ra, tham số và mức lặp lại của kết quả nằm trong [FinalProject/analysis/README.md](FinalProject/analysis/README.md).

## Biên dịch báo cáo

```bash
cd FinalProject
mkdir -p build
tectonic --keep-logs --outdir build _main.tex
```

PDF ra ở `FinalProject/build/_main.pdf`. Muốn cập nhật bản nộp thì chép file này đè lên file báo cáo ở trên. Quy ước viết và giới hạn của mô hình nằm trong [FinalProject/README.md](FinalProject/README.md).

## Cấu trúc thư mục

```text
FinalProject/
├── _main.tex             # File chính: preamble, bìa, mục lục
├── _content.tex          # Thứ tự ghép ba phần
├── role_1.tex            # Mục 1–4: vấn đề, hệ thống dịch vụ, AS-IS
├── role_2.tex            # Mục 5–6: dữ liệu, mô phỏng, kiểm chứng, nguyên nhân
├── role_3.tex            # Mục 7–9: giải pháp, TO-BE, so sánh, đề xuất
├── reference.bib         # Tài liệu tham khảo
├── nguon_kiem_chung.md   # Ghi chú kiểm chứng từng nguồn
├── analysis/             # Mã Python sinh số liệu, bảng, hình
├── tables/               # Bảng do Python sinh, không sửa tay
├── figures/              # Hình của báo cáo; figures/readme/ là bản PNG cho README
└── build/                # PDF và file tạm, không commit
```
