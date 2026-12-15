# 01 — Ca sử dụng

## 1. Tác nhân

- **Người nghiên cứu** (tác nhân chính): sinh viên hoặc người nghiên cứu ảnh y tế và AI, dùng app trên điện thoại
  Android. Mọi ca sử dụng dưới đây do tác nhân này khởi động.
- **Quy trình ML ngoại tuyến** (hệ thống ngoài): chạy trên máy có GPU, tạo các gói kết quả thí nghiệm (dự đoán, chỉ số,
  checksum) mà backend nạp và phục vụ. Không tương tác qua app.

Backend trên máy tính của nhóm là một phần của hệ thống, không phải tác nhân.

## 2. Biểu đồ UC tổng quát

```mermaid
flowchart LR
  U((Người nghiên cứu))
  ML[[Quy trình ML ngoại tuyến]]
  subgraph APP[Cardiac MRI Workspace]
    UC01([UC-01 Mở tổng quan nghiên cứu])
    UC02([UC-02 Duyệt danh sách ca])
    UC03([UC-03 Xem MRI từng lát])
    UC04([UC-04 Xem lớp dự đoán và ground truth])
    UC05([UC-05 Khảo sát lỗi phân vùng])
    UC06([UC-06 Xem mô hình 3D])
    UC07([UC-07 Từ lát 2D sang 3D])
    UC08([UC-08 Từ 3D về lát 2D])
    UC09([UC-09 Xem điểm lỗi 3D])
    UC10([UC-10 So sánh thí nghiệm])
    UC11([UC-11 Xem xu hướng theo lượng dữ liệu])
    UC12([UC-12 Điều tra ca bất thường])
    UC13([UC-13 Rà soát dự đoán])
    UC14([UC-14 Sửa mask bằng bút])
    UC15([UC-15 Tạo finding])
    UC16([UC-16 Mở ca chỉ suy luận])
    UC18([UC-18 Quản lý finding])
  end
  U --- UC01 & UC02 & UC03 & UC04 & UC05 & UC06 & UC07 & UC08 & UC09
  U --- UC10 & UC11 & UC12 & UC13 & UC14 & UC15 & UC16 & UC18
  ML -. gói kết quả .-> APP
```

Quan hệ giữa các ca sử dụng:

```mermaid
flowchart LR
  UC02([UC-02]) -->|mở ca| UC03([UC-03])
  UC12([UC-12]) -. include .-> UC03
  UC04([UC-04]) -. extend .-> UC03
  UC05([UC-05]) -. "extend (có GT)" .-> UC03
  UC16([UC-16]) -. "extend (không GT)" .-> UC03
  UC07([UC-07]) -. include .-> UC06([UC-06])
  UC06 -. extend .-> UC03
  UC08([UC-08]) -. extend .-> UC06
  UC09([UC-09]) -. "extend (có GT)" .-> UC06
  UC13([UC-13]) -. extend .-> UC03
  UC14([UC-14]) -. extend .-> UC13
  UC15([UC-15]) -. extend .-> UC13
  UC10([UC-10]) -->|mở ca| UC03
  UC11([UC-11]) -->|mở ca| UC03
  UC18([UC-18]) -->|mở lại bằng chứng| UC13
```

## 3. Danh sách ca sử dụng

| ID | Ca sử dụng | Màn hình | Người phụ trách | Mức | Trạng thái |
|---|---|---|---|---|---|
| UC-01 | Mở tổng quan nghiên cứu | SCR-01 | Bế Quốc Khánh | MUST | Đã có |
| UC-02 | Duyệt danh sách ca | SCR-02 | Phạm Tuấn Anh | MUST | Đã có |
| UC-03 | Xem MRI từng lát | SCR-03 | Phạm Tuấn Anh | MUST | Đã có |
| UC-04 | Xem lớp dự đoán và ground truth | SCR-03 | Phạm Tuấn Anh | MUST | Đã có |
| UC-05 | Khảo sát lỗi phân vùng | SCR-04 | Phạm Tuấn Anh | MUST | Đã có |
| UC-06 | Xem mô hình 3D | SCR-05 | Vũ Hùng Anh | MUST | Đã có |
| UC-07 | Từ lát 2D sang 3D | SCR-03, SCR-04 → SCR-05 | Vũ Hùng Anh | MUST | Đã có |
| UC-08 | Từ 3D về lát 2D | SCR-05 → SCR-03 | Vũ Hùng Anh | MUST | Đã có |
| UC-09 | Xem điểm lỗi 3D | SCR-05 | Vũ Hùng Anh | MUST | Đã có |
| UC-10 | So sánh thí nghiệm | SCR-07 | Bế Quốc Khánh | MUST | Đã có |
| UC-11 | Xem xu hướng theo lượng dữ liệu (25 / 50 / 100 %) | SCR-07 | Bế Quốc Khánh | MUST | Đã có (phần UNet: hướng phát triển) |
| UC-12 | Điều tra ca bất thường | SCR-01, SCR-02 → SCR-03, SCR-04 | Phạm Tuấn Anh | MUST | Đã có |
| UC-13 | Rà soát dự đoán | SCR-06 | Nguyễn Gia Đức Trung | MUST | Đã có |
| UC-14 | Sửa mask bằng bút | SCR-06 | Nguyễn Gia Đức Trung | MUST | Đã có |
| UC-15 | Tạo finding | SCR-06 → SCR-08 | Nguyễn Gia Đức Trung | MUST | Đã có |
| UC-16 | Mở ca chỉ suy luận | SCR-02 … SCR-06 | Phạm Tuấn Anh | MUST | Một phần: chưa có test màn hình SCR-06, SCR-08 trên ca không GT |
| UC-17 | Yêu cầu chạy phân tích mới | — | Cả nhóm | SHOULD | Hướng phát triển |
| UC-18 | Quản lý finding | SCR-08 | Nguyễn Gia Đức Trung | SHOULD | Đã có |

## 4. Mô tả ngắn

**UC-01 Mở tổng quan nghiên cứu.** Tiền điều kiện: backend có study `STUDY_LA_001` (hoặc app ở chế độ FIXTURE).
Luồng chính: mở tab Study (màn hình gốc); app hiện tên bộ dữ liệu và nguồn, dải ba ô "Cases" / "Findings" /
"Resolved", số ca theo chế độ, ba dòng "Median Dice · UNet vs DINOv2" (hai số của mỗi cặp chỉ hiện *khi server nói cặp
đó so sánh được*, không thì ghi "Not compared") và danh sách "Lowest Dice" của một thí nghiệm: 3 ca do server chọn, mở
sẵn DINOv2 ở tỉ lệ dữ liệu lớn nhất, đổi thí nghiệm bằng hàng "Experiment". Từ đây mở danh sách ca (ô "Cases"), danh
sách finding (ô "Findings"), so sánh một cặp (dòng Median Dice) hoặc một ca Dice thấp (SCR-03). "About this data" mở
trang nguồn dữ liệu; mã, phiên bản và luật chọn ca nằm trong sheet Details. Thay thế: dữ liệu thật chưa có UNet nên cả
ba dòng ghi "Not compared" kèm câu "No UNet vs DINOv2 pair is judged comparable yet.".

**UC-02 Duyệt danh sách ca.** Luồng chính: mở tab Cases; app liệt kê ca theo thứ tự server, mỗi dòng có mã ẩn danh;
ca không phải Evaluation có thẻ tên chế độ ("Inference & review"). Danh sách mở sẵn Dice của một thí nghiệm ("Dice of":
DINOv2 ở tỉ lệ dữ liệu lớn nhất server liệt kê, Raw trước Processed): mỗi ca có Dice của server, hoặc một chữ ("No GT",
"Run failed", "Not in this experiment"), không bao giờ là 0, và thẻ "Outlier n/3" do server chọn. Người dùng tìm theo mã,
lọc theo chế độ (trên trang đã tải), chọn thí nghiệm khác hoặc "None (no Dice)", xếp "Worst first". Chạm một ca để mở
SCR-03 với run và biến thể của thí nghiệm đó. Thay thế: mã gõ vào không có trong trang đã tải thì có dòng "Open <ID>
directly".

**UC-03 Xem MRI từng lát.** Tiền điều kiện: ca tồn tại. Luồng chính: nếu ca có nhiều run, người dùng chọn run; chọn
biến thể dự đoán Raw hoặc Processed (không có mặc định; lần sau trong phiên được chọn sẵn); chuyển lát bằng thanh trượt
(kéo), nút lát trước / lát sau (giữ để lặp), lùi / tiến 10 lát, Play / Pause (khoảng 5 lát mỗi giây); chụm hai ngón để
zoom, kéo một ngón để di ảnh, chạm đúp để zoom 2x hoặc về vừa khung; số lát đếm từ 1 ("Slice 45 / 88"), `z` nằm trong
sheet Details. Thay thế: ca chưa có run thì chỉ hiện MRI (và GT nếu có) kèm lý do. Lỗi: thiếu lát → trạng thái "không
có" với nút Refresh; dữ liệu sai (lát ngoài khoảng, sai kích thước, sai biến thể) → chặn kèm mã tham chiếu; mất kết nối
backend → lỗi khôi phục được với nút Retry.

**UC-04 Xem lớp dự đoán và ground truth.** Tiền điều kiện: đã chọn run và biến thể. Luồng chính: chip "Prediction" và
"Ground truth" (chỉ khi ca có GT) bật sẵn, chạm để tắt / bật; chọn kiểu vẽ "Fill" / "Outline" / "Both" trên ảnh; trong
sheet Tools chọn độ mờ 25 / 50 / 75 / 100 % và độ dày viền 1 / 2 / 3 px; đổi biến thể bằng "Raw" / "Processed" ở panel
dưới, không bao giờ tự đổi ngầm. Mask luôn khớp ảnh khi zoom / di.

**UC-05 Khảo sát lỗi phân vùng.** Tiền điều kiện: ca có GT và run thành công. Luồng chính: mở "Error inspector" trong
sheet Tools của SCR-03; app tô TP / FP / FN, hiện chỉ số của lát và của ca, danh sách lát tệ nhất theo thứ tự server;
người dùng bấm "Jump to the worst slice" hoặc chạm một lát để tới đó, chạm chip TP / FP / FN trên ảnh để ẩn / hiện một
lớp lỗi, xem dòng "Matches / Differs from the server". Thay thế: ca không có GT → lối vào bị khoá kèm lý do, SCR-04 báo
"Unavailable", không có biểu đồ "lỗi bằng 0".

**UC-06 Xem mô hình 3D.** Tiền điều kiện: run thành công có lưới đã dựng sẵn (ngoại tuyến). Luồng chính: mở SCR-05 (nếu
đường dẫn chưa nêu biến thể thì chọn "Raw" hoặc "Processed"); app hiện bề mặt dự đoán (đặc) và, nếu ca có GT, bề mặt GT
(mặc định trong suốt 30 %). Một ngón xoay, hai ngón chụm để zoom và di. Công cụ nằm trong chính trang 3D: nhóm "Views" (nhìn theo trục
voxel: +X, −X, +Y, −Y, +Z, −Z, và "Fit"), chip "Prediction" / "Ground truth" để ẩn / hiện từng lớp kèm độ mờ "30%" /
"60%" / "100%", nút "Cut" ẩn phần bề mặt phía trên lát đang chọn. Thay thế: không có lưới (run chưa xong, run
không có dự đoán của biến thể đã chọn, server chưa dựng lưới, FIXTURE) → bảng trạng thái nêu lý do, không có hình 3D; ca
không có GT → chỉ có bề mặt dự đoán, kèm một câu nói rõ.

**UC-07 Từ lát 2D sang 3D.** Luồng chính: từ SCR-03 ("3D view" trong sheet Tools) hoặc SCR-04 ("3D error view") mở SCR-05
tại lát đang xem; phần bề mặt nằm trong lát đó được tô sáng thành một dải và bảng dưới ghi "Slice 45 / 88". Chọn một điểm
trên bề mặt hay một điểm lỗi thì dải chuyển sang lát được chọn. Thay thế: đường dẫn không nêu lát thì chưa có dải, bảng
dưới ghi "Slice - / 88" tới khi người dùng chọn.

**UC-08 Từ 3D về lát 2D.** Luồng chính: chạm nhanh một điểm trên bề mặt dự đoán hoặc GT; app lấy lát đã tạo ra mặt bị
chạm, ghi "Picked on the prediction" (hoặc "Picked on the ground truth") và "Slice 53 / 88"; bấm "Open in 2D" mở SCR-03 đúng
lát đó, cùng ca, run và biến thể; Back về SCR-05 thì dải ở lát đó. Thay thế: chạm vào nền, hoặc một lát nằm ngoài khối →
không chọn gì và "Open in 2D" bị khoá; số lát không bao giờ bị kéo về lát gần nhất trong khối.

**UC-09 Xem điểm lỗi 3D.** Tiền điều kiện: ca có GT và file hình học lỗi đã dựng (`build_cache`, cần scipy). Luồng chính:
mỗi vùng FN (chấm tròn xanh) và FP (ô vuông hồng) liên thông là một điểm trên mô hình, to hay nhỏ theo cỡ vùng; vùng có ít
voxel hơn 0,5 % vùng lớn nhất của ca bị ẩn mặc định, "Small regions (N)" cho hiện lại. Chạm một điểm → bảng dưới ghi
"Missed region (FN)" hoặc "Extra region (FP)", số voxel, dải lát và vị trí ("523 voxels · Slices 11–13 · Region 1 of 3"),
dải lát chuyển sang lát của voxel đánh dấu, "Open in 2D" mở lát đó. Hai nút ‹ › ("Previous error region" / "Next error
region") đi qua các vùng đang hiện, vùng lớn trước (FN và FP xếp chung theo số voxel). Thay thế: ca không GT, hoặc server
chưa có file lỗi → bề mặt vẫn hiện, một câu nói điểm lỗi không có.

**UC-10 So sánh thí nghiệm.** Luồng chính: mở tab Experiments (cả ma trận thí nghiệm) hoặc chạm một dòng Median Dice ở
SCR-01 (chỉ hai thí nghiệm của cặp đó). SCR-07 mở sẵn chỉ số Dice (hàng "Metric" đổi sang chỉ số khác server nêu) và
liệt kê các phép so sánh ("UNet vs DINOv2 · 25 %", …, "DINOv2 100 % · raw vs post-processed"), mỗi dòng có hiệu số
trung vị khi server nói so sánh được, không thì "Not compared". Chạm một dòng mở sheet với phán quyết, lý do và quần thể
chung của server. Với cặp so sánh được, mục "Per-case differences" vẽ hiệu số từng ca; chạm một chấm rồi "Open in UNet
25 %" hoặc "Open in DINOv2 25 %" để mở ca đó trong một run ở SCR-03. Thay thế: thô vs hậu xử lý khác biến thể nên
server ghi "không so sánh được" và app không vẽ hiệu số.

**UC-11 Xem xu hướng theo lượng dữ liệu.** Luồng chính: mở mục "Trend over 25 → 50 → 100 %" ở SCR-07 (đổi chỉ số bằng
hàng "Metric" nếu cần); với mỗi họ mô hình app vẽ từng ca, trung vị và khoảng q1–q3 của ba mức dữ liệu, chỉ nối các mức
bằng đường và dải khi server nói ba run so sánh được, không thì dòng của họ ghi "Not joined". Chạm dòng "UNet 25 → 50 →
100 %" để xem giá trị và lý do; chạm một thí nghiệm ở "Experiments" để xem sheet có danh sách ca, mỗi ca là một link mở
ca. Dữ liệu thật hiện có DINOv2; phần UNet nằm trong *Hướng phát triển*.

**UC-12 Điều tra ca bất thường.** Luồng chính: từ một dòng của danh sách "Lowest Dice · …" ở SCR-01 hoặc thẻ "Outlier
n/3" ở SCR-02, mở ca ở SCR-03 với run và biến thể của thí nghiệm đó; đi tiếp tới các lát tệ nhất ở SCR-04.

**UC-13 Rà soát dự đoán.** Tiền điều kiện: run thành công. Luồng chính: mở SCR-06 (chọn biến thể nếu đường dẫn chưa
có); review mới bắt đầu ở NOT_REVIEWED, còn run, mask nguồn và biến thể đó đã có review thì mở lại chính nó; chạm thẻ
trạng thái để mở sheet "Review"; người dùng chấp nhận ("Accept") hoặc gắn cờ ("Flag", bắt buộc ghi lý do 1–500 ký tự, lưu
cùng lần đổi trạng thái); mục "History" ghi ai (bí danh), làm gì, lúc nào, mới nhất trước; có thể tạo finding từ lát đang
xem ("New finding here"). Review đã "Accepted" chỉ gắn cờ được, sau khi app hỏi lại; review đã "Corrected" không đổi
trạng thái nữa.

**UC-14 Sửa mask bằng bút.** Luồng chính: chọn "Add" hoặc "Erase", cỡ bút 1 / 3 / 5 / 7 / 11 px (mặc định 5); một ngón
vẽ, chế độ "Pan" hoặc hai ngón để di và zoom ảnh; "Undo" / "Redo" / "Reset"; giữ "Source" để xem riêng mask nguồn; "Save"
hỏi "Save correction?" rồi tạo một phiên bản mask mới bất biến ("Saved · version N"). Quy tắc: dự đoán gốc không bao giờ
bị ghi đè; GT không bao giờ là nguồn để sửa. Rời màn hình khi còn nét chưa lưu, Reset và "Cancel edits" đều hỏi xác nhận.

**UC-15 Tạo finding.** Luồng chính: từ SCR-06 bấm "New finding here"; form ở SCR-08 đã điền ca, lát, biến thể và run (thí
nghiệm lấy từ run); người dùng chọn loại (thiếu vùng, thừa vùng, lệch biên, mảnh rời, khác), viết ghi chú (tối đa 500 ký
tự, cảnh báo nếu giống thông tin cá nhân, khi đó nút đổi thành "Create anyway"); bấm "Create finding". Tạo finding từ một
thí nghiệm hay cohort (không qua một ca), hoặc vẽ một vùng trên ảnh: *Hướng phát triển*.

**UC-16 Mở ca chỉ suy luận.** Tiền điều kiện: ca ở chế độ INFERENCE_REVIEW (không có GT). Luồng chính: xem MRI, dự
đoán, mô hình 3D dự đoán, rà soát và sửa như ca thường; không có lớp GT, Dice / IoU, bản đồ FP / FN, điểm lỗi 3D hay
xếp hạng độ chính xác. Bảng chế độ:

| Khả năng | EVALUATION | INFERENCE_REVIEW |
|---|---|---|
| Xem MRI, lớp dự đoán, mô hình 3D dự đoán | Có | Có |
| Lớp GT, Dice / IoU, bản đồ FP / FN, điểm lỗi 3D | Có | Không |
| Sửa bằng bút, rà soát, finding | Có | Có |
| Xếp hạng độ chính xác trong cohort | Có, khi server nói so sánh được | Không (dòng WITHHELD, không có số) |

**UC-17 Yêu cầu chạy phân tích mới.** Backend có endpoint nhưng luôn trả `RUN_NOT_DEPLOYABLE`; app không có lối vào.
Thuộc *Hướng phát triển*.

**UC-18 Quản lý finding.** Luồng chính: mở tab Findings; danh sách mới nhất trước, lọc bằng tab trạng thái và chip loại
(có đếm); chạm một dòng mở sheet của finding: "Open evidence" mở lại đúng ca / lát (hoặc SCR-07 nếu finding chỉ gắn thí
nghiệm); "Review / correct" mở SCR-06 của run đó; "Resolve" / "Reopen"; "Export PDF" in các finding đang hiện.
