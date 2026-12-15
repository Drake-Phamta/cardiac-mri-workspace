# 03 — Yêu cầu phi chức năng

Thiết bị mục tiêu: **Samsung Galaxy A17, Android 16**, app chỉ chạy **màn hình dọc** (`mobile/app.json`). Backend chạy
trên máy tính của nhóm (Windows), điện thoại nối qua cáp USB. Các con số dưới đây đã đo trên bản thử nghiệm
(`docs/RESULTS.md` mục 2); bản APK gộp cuối cùng còn phải đo lại, nên các dòng đó ghi "Một phần".

## 1. Hiệu năng

| ID | Yêu cầu | Cách kiểm | Người phụ trách | Mức | Trạng thái |
|---|---|---|---|---|---|
| NFR-PERF-001 | Chuyển sang lát đã cache: p95 ≤ 200 ms qua 30 bước; không tải cả khối 3D mỗi cử chỉ (tải từng lát PNG) | Kịch bản A9 / L4 trên điện thoại (nhấn giữ số lát ở panel dưới SCR-03), log mạng theo cử chỉ; bản thử nghiệm p95 98,72 ms | Phạm Tuấn Anh | MUST | Một phần: chờ đo trên APK gộp |
| NFR-PERF-002 | Xoay / zoom 3D: FPS trung vị ≥ 20, không khựng > 500 ms | Đo FPS trên điện thoại; bản thử nghiệm lưới L0 đạt 59,88 FPS | Vũ Hùng Anh | MUST | Một phần: chờ đo SCR-05 đầy đủ (hai lớp, điểm lỗi, "Cut") trên APK gộp |
| NFR-PERF-003 | Nét bút phản hồi ≤ 100 ms trên máy, không mất mẫu nào đã vẽ | Test không mất mẫu (tự động); app ghi một dòng `CMW_STROKE` cho mỗi nét (từ lúc chạm tới khung đầu tiên có nét, từng lần di ngón, khoảng giữa các khung, số nét đã có và số lát đang mở; không ghi mã ca, mã run hay toạ độ) và `mobile/scripts/stroke-timing-report.mjs` tính p50 / p95 / max theo số nét đã có trên lát và theo số lát đang mở rồi kết luận p95 ≤ 100 ms; test `v4_stroke_cost` giữ rằng chi phí một lần di ngón không phụ thuộc số lát đã bước qua (cùng số lần so sánh cả lát khi có 1 và 25 lát đang mở; trạng thái giữ lại bằng kết quả so sánh đầy đủ sau 220 thao tác ngẫu nhiên; một lần di ngón sau 20 lần bước lát không lâu hơn 2 lần so với sau 0 lần); bản thử nghiệm tối đa 30,48 ms; phiên 2026-11-15 (vòng 5) đo từ bên ngoài app chưa xác nhận được (nét đầu trên lát 166–212 ms, gồm 40–100 ms độ trễ lệnh bơm) và thấy chi phí mỗi khung tăng 16 → 39 ms sau 30 nét; phiên 2026-11-15 (vòng 6, APK `integration/final-3`) đo bằng `CMW_STROKE`: vẽ ngay trên lát mở sẵn p50 39,06 / p95 58,69 ms (đạt) nhưng sau 3 lần bước lát ~113 ms, sau 6 lần ~204 ms, và 30 nét trên lát tới bằng nút Previous slice p50 549,34 / p95 553,04 ms (không đạt) | Nguyễn Gia Đức Trung | MUST | Một phần: nguyên nhân chi phí tăng theo số lát đã bước qua đã tìm ra và sửa (mỗi lần di ngón phiên cọ so sánh cả từng lát đã mở với bản nguồn, 331 776 byte một lát chưa sửa; nay trạng thái mỗi lát được giữ tới khi lát bị ghi); chờ một phiên điện thoại với APK mới để xác nhận p95 ≤ 100 ms sau ≥ 6 lần bước lát; nét đầu tiên trên mỗi lát mới (~196–207 ms ở vòng 6) chưa có nguyên nhân đã chứng minh, cũng chờ phiên đó |
| NFR-PERF-004 | Yêu cầu bất đồng bộ trả lời trong 2 s, giao diện không đứng | — | Cả nhóm | MUST | Hướng phát triển |

## 2. Khả dụng

| ID | Yêu cầu | Cách kiểm | Người phụ trách | Mức | Trạng thái |
|---|---|---|---|---|---|
| NFR-USAB-001 | Mọi thao tác chính làm được bằng cảm ứng trên thiết bị mục tiêu, màn hình dọc | Render harness (tự động) và một phiên dùng thử ghi lại trên điện thoại | Phạm Tuấn Anh | MUST | Một phần: chưa ghi phiên dùng thử trên APK gộp |
| NFR-USAB-002 | Cử chỉ vẽ không bao giờ gây điều hướng; thao tác làm mất dữ liệu (rời màn hình khi chưa lưu, Reset, Cancel) phải hỏi xác nhận | Test bộ điều khiển cử chỉ, render smoke | Phạm Tuấn Anh | MUST | Đã có |
| NFR-USAB-003 | Tính năng cần GT nói rõ khi không dùng được; chú giải và chỉ số không dựa vào màu đơn thuần (có hình, chữ) | Test và render smoke | Phạm Tuấn Anh | MUST | Đã có |
| NFR-USAB-004 | Vùng chạm ≥ 48 dp (`MIN_TOUCH`); phần nhìn thấy thấp hơn được nới vùng chạm (`hitSlopFor`), nhãn ngắn có bề ngang tối thiểu; không có điểm chạm nhỏ cho thao tác sửa | `test/render/touch_targets.mjs` đo từ style các thành phần dùng chung và khung app; render smoke đo SCR-02, SCR-03, SCR-04 (T5) và SCR-06, SCR-08 (V4P11) | Phạm Tuấn Anh | MUST | Một phần: SCR-01, SCR-05, SCR-07 chưa được đo trên `main`; chưa đo trên điện thoại |
| NFR-USAB-005 | Luồng demo chính chạy thành công 5 lần liền trên thiết bị mục tiêu | Chạy trên điện thoại, ghi kèm bản build | Cả nhóm | MUST | Chưa có |
| NFR-USAB-006 | Dùng được ở bề ngang màn hình từ 320 dp đến 480 dp (384 dp là mặc định của Galaxy A17) và cỡ chữ hệ thống đến 1,3: không chữ nào bị cắt, không số nào xuống dòng, không nút nào bị đẩy ra khỏi mép; nhãn một dòng trong ô cố định (tên tab, tên công cụ, thẻ) chỉ phóng chữ tới 1,15 lần | Phiên thiết bị 2026-11-15 (vòng 4: 6 màn × 3 độ rộng và 4 màn ở cỡ chữ 1,3, thấy 11 lỗi; vòng 5 còn thấy SCR-03 ở 320 dp + cỡ chữ 1,3 và chip "TP 546" ở SCR-04); phiên 2026-11-15 (vòng 6, APK `integration/final-3`): ở 384 và 480 dp (cỡ chữ 1,0 và 1,3) không còn chỗ cắt hay chồng; còn SCR-04 ở 320 dp (tiêu đề "Error Insp…", và dòng phụ "CASE_0029…" ở cỡ chữ 1,3), SCR-05 ở 320 dp + cỡ chữ 1,3 (các hàng lớp đè lên lưới công cụ) và tab thứ ba của SCR-02 chạm mép phải lúc nghỉ ở 320 dp; phiên 2026-11-15 (vòng 7, APK `integration/final-4`): SCR-05 ở 320 dp + cỡ chữ 1,3 và tab thứ ba của SCR-02 đạt, nhưng SCR-04 ở 320 dp vẫn bị cắt (tiêu đề "Error Insp…" ở cỡ chữ 1,0, "Error In…" và "CASE_0029.." ở 1,3) dù mã đã khai báo `adjustsFontSizeToFit`, vì Android không co chữ theo thuộc tính đó (dump giao diện vẫn báo đủ chữ, chỉ ảnh chụp thấy dấu "…"), nên header nổi được sửa để tự đo bề rộng chữ bằng một bản chữ ẩn (`onTextLayout`) và tự chọn cỡ chữ; phiên 2026-11-15 (vòng 8, APK `integration/final-5`): log trên điện thoại cho thấy `onTextLayout` chạy và đo đúng, nhưng SCR-04 vẫn "Error Insp…" vì SCR-04 dùng header thường, không phải header nổi, nên nay mọi header đều chỉ phóng chữ tới 1,15 lần và tự đo, co chữ cho vừa; vòng 8 với bản sửa lần ba (APK `integration/final-5` b4c4a55): ảnh chụp cho thấy SCR-04 ghi đủ "Error Inspector" và "CASE_0029 · Raw" ở 320 dp với cỡ chữ 1,0 và 1,3, SCR-03 đủ "CASE_0029" và "DINOv2 100 %" ở 320 dp cỡ chữ 1,3, SCR-03, SCR-04 và SCR-06 ở 384 dp không đổi, và video lúc mở SCR-04 không còn khung nào có "…", mã run hay header xô lệch; render smoke kiểm thuộc tính bố cục (một dòng, giới hạn phóng chữ, chữ header tự đo và co cho vừa qua bản chữ ẩn, kể cả header thường của SCR-04 khi mở qua khung app, hàng tab cuộn ngang và khoảng cách tab theo bề ngang, ô số đủ rộng cho cỡ chữ 1,3) và test `v1_bar_title`, `v1_fit_font_size` và `v1_tab_gap` tính trên số đo của điện thoại, không đo được khung hình thật | Phạm Tuấn Anh | SHOULD | Một phần: khung app, SCR-02, SCR-03 (kể cả 320 dp ở cỡ chữ 1,3: số lát và mã ca), SCR-04 đã sửa (kể cả tiêu đề và dòng phụ của header tự đo và co chữ cho vừa ở 320 dp, sửa lần ba sau vòng 8, tab thứ ba của SCR-02 không còn chạm mép); SCR-01, SCR-05 – SCR-08 chờ nhánh của từng người gộp (SCR-05 ở 320 dp + 1,3 đã sửa ở nhánh V2); cần một phiên điện thoại kiểm lại |

## 3. Bảo mật và riêng tư

Chi tiết từng biện pháp và nơi trong mã: [08_bao-mat-rieng-tu.md](08_bao-mat-rieng-tu.md).

| ID | Yêu cầu | Cách kiểm | Người phụ trách | Mức | Trạng thái |
|---|---|---|---|---|---|
| NFR-SEC-001 | Không cần và không lưu thông tin định danh bệnh nhân; chỉ mã ca ẩn danh và siêu dữ liệu kỹ thuật | Test backend, fixture | Cả nhóm | MUST | Đã có |
| NFR-SEC-002 | Kênh truyền an toàn: `http://` chỉ tới host loopback (`localhost`, địa chỉ `127.…`, `[::1]`), tức backend trên máy tính qua cáp USB và `adb reverse`; host khác phải dùng `https://` | Test cấu hình (`normalizeBaseUrl` từ chối với mã `CONFIG_CLEARTEXT_REMOTE`), CI thử `prepare.mjs` với `http://` tới host lạ | Cả nhóm | MUST | Đã có |
| NFR-SEC-003 | Log không chứa ảnh, mask, bí mật hay địa chỉ client | Test log backend; uvicorn chạy với `--no-access-log` | Cả nhóm | MUST | Đã có |
| NFR-SEC-004 | Không có bí mật trong git hay trong app; dữ liệu bệnh nhân ở ngoài repo | CI chặn file ảnh y tế, checkpoint, secret, file > 10 MB, IP nội bộ; `tools/secret_scan.py` quét nội dung mọi dòng thêm vào và bundle app đã xuất tìm khoá riêng, token | Cả nhóm | MUST | Đã có |
| NFR-SEC-005 | Nhập liệu chỉ nhận siêu dữ liệu trong danh sách cho phép; trường định danh lạ bị từ chối | Test Contract 1 | Nguyễn Gia Đức Trung | MUST | Đã có |
| NFR-SEC-006 | Che màn hình sau 5 phút ở nền hoặc 10 phút không chạm; nút "Clear cached images" | Test đồng hồ phiên, render smoke | Phạm Tuấn Anh | MUST | Đã có |
| NFR-SEC-007 | Privacy mode ở SCR-03 / SCR-04 / SCR-06 (các màn hình hiện ảnh MRI), bật mặc định, bật / tắt bằng khiên trên header: chụp, quay, chiếu màn hình ra màu đen, ảnh xem trước trong danh sách app gần đây bị ẩn | Test, cần APK build từ mã này | Phạm Tuấn Anh | MUST | Đã có |
| NFR-SEC-008 | Cache chỉ trong bộ nhớ, giới hạn kích thước, khoá theo phiên bản / checksum / biến thể | Test cache | Phạm Tuấn Anh | MUST | Đã có |
| NFR-SEC-009 | WebView 3D ẩn danh: không cache, không DOM storage, không cookie, không truy cập file, chỉ nhận hình học voxel; rời màn hình thì giải phóng bộ nhớ GPU | Test viewer, render smoke | Vũ Hùng Anh | MUST | Đã có |
| NFR-SEC-010 | Kiểm tra chữ tự do (ghi chú, lý do gắn cờ) trên điện thoại khi gõ: tối đa 500 ký tự (quá thì không gửi), cảnh báo khi giống thông tin cá nhân; cảnh báo không chặn, nút đổi thành "Create anyway" / "Flag anyway" | Test `checkNote`, render smoke | Nguyễn Gia Đức Trung | MUST | Đã có |
| NFR-SEC-011 | Mọi lần ghi của review (tạo, đổi trạng thái, đẩy một lát, lưu) gắn với bí danh dự án (`project-reviewer` mặc định), không bao giờ lưu email; finding không ghi người tạo | Test backend | Nguyễn Gia Đức Trung | MUST | Đã có |
| NFR-SEC-012 | Sheet "About this data" (SCR-01, SCR-07) ghi rõ nguồn dữ liệu, điều khoản, mã ca giả danh và "chỉ dùng cho nghiên cứu", bằng chữ thường, không có phiên bản hay mã thí nghiệm | Test "About this data", render smoke | Bế Quốc Khánh | MUST | Đã có |
| NFR-SEC-013 | Backend không mở ra ngoài: chỉ nghe `127.0.0.1`, giới hạn thân request 1 MiB, tắt trang tài liệu, không CORS, không liệt kê thư mục | Test transport, ghi kiểm tra cổng trên máy | Nguyễn Gia Đức Trung | MUST | Một phần: chưa ghi kiểm tra backend chỉ nghe 127.0.0.1 |

## 4. Bảo trì và truy vết

| ID | Yêu cầu | Cách kiểm | Người phụ trách | Mức | Trạng thái |
|---|---|---|---|---|---|
| NFR-MAINT-001 | Ranh giới module rõ: mỗi người một thư mục màn hình; file `.mjs` quyết định, file `.js` chỉ vẽ; bảng route backend cố định | Test G8, test bảng route | Phạm Tuấn Anh | MUST | Đã có |
| NFR-MAINT-002 | Hợp đồng API và quy ước hình học định nghĩa một lần, hai phía cùng kiểm theo một bộ fixture | Test hợp đồng hai phía; fixture hình học chuẩn qua mã backend (`test_mesh_conformance`) và qua trang 3D của app (`v2_geometry`) | Vũ Hùng Anh | MUST | Đã có |
| NFR-MAINT-003 | Module quan trọng có test tự động chạy trong CI | `.github/workflows/guardrails.yml` | Cả nhóm | MUST | Đã có |
| NFR-AUDIT-001 | Mọi ID trong đặc tả có dòng trong ma trận; mọi MUST "Đã có" có test; mọi tham chiếu mã / test tồn tại | `tools/trace_check.py` trong CI (job `traceability`) | Phạm Tuấn Anh | MUST | Đã có |

## 5. Tin cậy và tái lập

| ID | Yêu cầu | Cách kiểm | Người phụ trách | Mức | Trạng thái |
|---|---|---|---|---|---|
| NFR-REL-001 | MRI, GT và dự đoán gốc bất biến; dữ liệu nguồn, dẫn xuất và do người tạo tách riêng; không có đường xoá reviewed mask, lịch sử hay finding | Test checksum, trigger SQLite | Nguyễn Gia Đức Trung | MUST | Đã có |
| NFR-REL-002 | Lỗi mạng hay khởi động lại không làm hỏng bản rà soát đã lưu (lưu nguyên tử, kiểm revision) | Test backend | Nguyễn Gia Đức Trung | MUST | Đã có |
| NFR-REL-003 | Siêu dữ liệu hình học đi kèm và được kiểm cùng mỗi sản phẩm; lệch phiên bản thì từ chối | Test lưới, hợp đồng | Vũ Hùng Anh | MUST | Đã có |
| NFR-REP-001 | Kết quả truy được cấu hình mô hình, split, tiền / hậu xử lý, seed, checkpoint (manifest gói Contract 2, `ml/records`) | Test Contract 2, test ML | Bế Quốc Khánh | MUST | Đã có |
| NFR-REP-002 | Chia dữ liệu theo ca, gộp ca có mask trùng, sàng lọc ảnh giống nhau (LASC 2018 không có bảng ca → bệnh nhân) | Test split | Bế Quốc Khánh | MUST | Đã có |
| NFR-REP-003 | Số đo hiện ra ghi rõ mức tổng hợp, quần thể đánh giá và N: dòng thí nghiệm ở SCR-07 ghi số ca ("5 of 5 cases"); sheet của thí nghiệm và mục "Run details" của sheet Details ghi đủ "COHORT level", quần thể, "N intended" và "N successful" | Test V3, render smoke | Bế Quốc Khánh | MUST | Đã có |
| NFR-REP-004 | Chỉ gọi là "so sánh được" khi cùng quần thể / split, cùng phiên bản đánh giá, biến thể rõ ràng, cùng loại mask tham chiếu và chính sách hình học | Test ML và backend | Bế Quốc Khánh | MUST | Đã có |
