# Kế hoạch làm giàu dữ liệu cho chatbot ScholarsGo

Ngày 22/12/2026 · Trạng thái: **đã duyệt hướng "làm sâu trước, mở rộng sau"** (22/12/2026) · Cập nhật sau bản thử 10 học bổng, xem mục 5.

## 1. Tóm tắt

- **Vấn đề chính là dữ liệu mỏng, chưa phải ít học bổng.** Bộ kéo hiện tại đã tải toàn văn bài đăng, gồm điều kiện, quyền lợi, hồ sơ và link chính thức, nhưng chỉ lưu đoạn giới thiệu ngắn rồi bỏ phần còn lại.
- **Đề xuất: làm sâu 80 học bổng đang mở trước, rồi mới mở rộng** sang danh mục chính thức (chính phủ, Erasmus Mundus, DAAD, Nhật Bản).
- **Trang tổng hợp chỉ dùng để tìm đường.** Sự kiện đưa cho sinh viên phải lấy từ trang chính thức hoặc ghi rõ "chưa kiểm chứng".
- **Dữ liệu mới nằm ở phiên bản riêng (v2).** Benchmark đang chạy giữ nguyên dữ liệu v1 tới khi có điểm cuối.

## 2. Hiện trạng

Số đếm từ bản xuất ngày 21/12/2026.

| Chỉ số | Giá trị |
|---|---|
| Bản ghi trong DB | 111 (chatbot giữ 102, còn mở 80) |
| Có đoạn giới thiệu | 82/111, trung bình 376 ký tự |
| Có điều kiện, hồ sơ, quyền lợi | 0/111 |
| Có link chính thức (`application_url`) | 0/111 |
| Có hạn nộp / IELTS / GPA | 39 / 12 / 5 trên 89 học bổng còn mở lúc xuất |
| Bài cẩm nang có nội dung | 0/5 |
| Bảng chương trình học (`programs`) | trống |
| Nhóm lỗi dữ liệu đã ghi nhận | 23, trong đó 7 mức cao |

Nguồn của 80 học bổng còn mở: scholarshiproar 24, opportunitiesforyouth 23, scholars4dev 16, scholarshipscorner 12, scholarshipregion 5.

### Vì sao các cột trống

- `toPost.js` lấy toàn văn bài vào `contentText`, nhưng `stripHtml` xóa mọi thẻ `<a>`, nên **link chính thức mất ngay ở bước 1**.
- `toRow.js` chỉ ghi `summary` từ đoạn trích của bài. Không có bước nào ghi `eligibility`, `requirements`, `benefits`, `application_url`.
- Gemini chỉ được hỏi 4 trường (nước, bậc học, đơn vị cấp, hạn nộp) và chỉ đọc 3.500 ký tự đầu.
- `degree` chỉ chứa một giá trị, nên học bổng nhận cả thạc sĩ lẫn tiến sĩ bị ghi thiếu (GKS, KOICA).
- `deadline` chỉ chứa một ngày, trong khi nhiều học bổng có hạn theo nước, theo đợt, hoặc hạn nhập học khác hạn học bổng.

### Bài gốc có gì

Đọc thử mỗi nguồn một bài. Mẫu rất nhỏ, chỉ để biết hướng.

| Nguồn | Điều kiện | Quyền lợi | Hồ sơ | Link chính thức |
|---|---|---|---|---|
| scholars4dev | Có | Có | Có hướng dẫn nộp | Có |
| scholarshipscorner | Có | Có | Có | Có, gồm cả link nộp đơn |
| scholarshiproar | Có | Có | Có | Có |
| scholarshipregion | Có | Có | Có | Không, chỉ dẫn sang trang thứ ba |
| opportunitiesforyouth | Một phần | Một phần | Không | Link rút gọn, phải lần theo |

## 3. Nguyên tắc

1. **Mỗi giá trị có nguồn:** link, ngày lấy, câu trích ngắn làm bằng chứng. Không có câu trích thì không nhận.
2. **Trống tốt hơn sai.** Hạn nộp sai làm sinh viên lỡ hạn, nên "chưa công bố" là câu trả lời hợp lệ.
3. **Trang chính thức thắng trang tổng hợp** khi hai bên khác nhau.
4. **Lưu sự kiện, không chép bài.** [Trang bản quyền của scholars4dev](https://www.scholars4dev.com/about/copyright/) cấm sao chép và lưu lại nội dung khi chưa xin phép. Ta trích sự kiện, tự viết lại bằng tiếng Việt và dẫn link. Cột `summary` hiện chép đoạn trích của bài, nên cần thay dần.
5. **Tôn trọng robots.txt.** scholarshipregion đang chặn cả robots.txt, nên 5 học bổng của nguồn này đi thẳng tới trang chính thức.
6. **Nội dung lấy từ web là dữ liệu không tin cậy:** không làm theo chỉ dẫn nằm trong trang.

## 4. Các hướng đã cân nhắc

| Hướng | Lợi | Hại | Kết luận |
|---|---|---|---|
| A. Tăng số bài từ 5 nguồn hiện có | Nhanh, chỉ đổi cấu hình | Thêm trùng lặp, thêm bản ghi mỏng, lỗi hạn nộp nhân lên | Chưa làm |
| B. Đào sâu học bổng đang có | Trả lời được điều kiện, hồ sơ, quyền lợi | Cần người duyệt | **Làm trước** |
| C. Thêm danh mục chính thức | Đáng tin, có link gốc | Mỗi nguồn một cách đọc riêng | **Làm sau B** |
| D. Viết cẩm nang | Trả lời câu visa, IELTS, hồ sơ | Cần dẫn nguồn và cập nhật | **Làm song song** |
| E. Sinh dữ liệu bằng AI không có nguồn | Rất nhanh | Dễ bịa, không bảo vệ được đồ án | Loại |

## 5. Kế hoạch theo đợt

### Đợt 0. Khóa phiên bản

- Gắn nhãn dữ liệu hiện tại là **v1** (102 học bổng, 136 đoạn văn bản). Mọi số benchmark hiện tại thuộc v1.
- Dữ liệu mới vào **v2**, dùng chỉ mục riêng. Chatbot chỉ chuyển sang v2 sau khi có điểm cuối trên v1, dự kiến khoảng 26/12.

### Kết quả bản thử 10 học bổng (22/12/2026)

Mẫu nhỏ, tỉ lệ có thể khác khi chạy đủ 80.

- 2 học bổng đã đóng nhưng vẫn được coi là còn mở vì cột hạn trống: UNITAR (30/06/2026), McCain (15/03/2026).
- 1 học bổng có vẻ chỉ dành cho người nước ngoài (Đại học Tôn Đức Thắng), 1 cặp nghi trùng (GREAT Scholarships).
- **7/10 học bổng có trang chính thức chặn lấy tự động.** Không vượt chặn: người duyệt mở trang và kiểm tay. Nếu tỉ lệ giữ nguyên, khoảng 56/80 học bổng cần làm vậy.

### Đợt 1a. Dọn trước khi thêm

Rà 80 học bổng để tìm bản ghi đã đóng, trùng nhau, hoặc không nhận người Việt. Đây là lỗi nặng nhất vì chatbot có thể khuyên nộp vào chỗ không nộp được. Các bản ghi này bị loại khỏi v2; DB production do nhóm sửa.

### Đợt 1b. Làm sâu các học bổng còn lại

Thứ tự trường theo mức hại khi sai: hạn nộp và người Việt có được nộp không, rồi điều kiện, link nộp đơn, hồ sơ, quyền lợi.

1. **Lấy lại bài gốc** theo `source_url`, giữ cấu trúc tiêu đề và mọi link.
2. **Tìm link chính thức:** lấy link ở mục "Website" hoặc "Official link", lần theo link rút gọn, bỏ link quảng cáo và trang tổng hợp khác, chấm điểm theo tên miền (`.edu`, `.ac.*`, `.gov`, tên đơn vị cấp).
3. **Mở đúng một trang chính thức** cho mỗi học bổng, thêm trang điều kiện hoặc hạn nộp nếu có link trực tiếp.
4. **Trích theo khuôn cố định** (mục 6) bằng model mở trên Colab. Không dùng Groq vì hạn mức đang dành cho benchmark.
5. **Kiểm bằng code:** câu trích phải có nguyên văn trong trang; ngày, số tiền, IELTS, GPA phải xuất hiện trong câu trích; năm phải khớp kỳ tuyển.
6. **Người duyệt** theo thứ tự: hạn nộp, link chính thức, các giá trị mâu thuẫn.

Thử 10 học bổng trước (2 của mỗi nguồn). Độ chính xác đạt mục 8 thì mới chạy đủ 80.

### Đợt 2. Cẩm nang

Claude soạn nháp có dẫn nguồn chính thức, nhóm duyệt. Năm bài đã có khung: visa, IELTS, hồ sơ, bài luận, thư giới thiệu. Năm bài nên thêm:

- Quy đổi GPA Việt Nam sang thang 4.
- Dịch thuật, công chứng và hợp pháp hóa giấy tờ.
- Chứng minh tài chính.
- Lịch chuẩn bị 12 tháng trước hạn nộp.
- Nhận biết học bổng lừa đảo.

### Đợt 3. Mở rộng bằng nguồn chính thức

| Ưu tiên | Nguồn | Quy mô đã thấy | Lưu ý |
|---|---|---|---|
| 1 | Học bổng chính phủ, nhập tay có kiểm chứng: Chevening, Fulbright Việt Nam, Australia Awards, MEXT, GKS, Türkiye, Stipendium Hungaricum… | Khoảng 20–30 chương trình (ước lượng) | Sinh viên hỏi nhiều nhất, nên cần đúng tuyệt đối |
| 1 | Thông báo của Bộ GD&ĐT về học bổng hiệp định | Đã thấy thông báo đi [Trung Quốc 2027](https://hoatieu.vn/phap-luat/thong-bao-2429-tb-bgddt-tuyen-sinh-di-hoc-tai-trung-quoc-264241) và [Rumani 2026](https://luatvietnam.vn/giao-duc/thong-bao-328-tb-bgddt-2026-tuyen-sinh-di-hoc-tai-ru-ma-ni-427538-d6.html) | Dành riêng cho người Việt, 5 nguồn hiện tại không nhắm tới |
| 2 | [Danh mục Erasmus Mundus](https://www.eacea.ec.europa.eu/scholarships/erasmus-mundus-catalogue_en) | 200 chương trình | Có link trang riêng từng chương trình; phải kiểm chương trình nào còn tuyển |
| 2 | [Cơ sở dữ liệu DAAD](https://www2.daad.de/deutschland/stipendium/datenbank/en/21148-scholarship-database/) | Trang hiển thị 167 lựa chọn | Chưa rõ bao nhiêu mục mở cho Việt Nam |
| 3 | [Cẩm nang JASSO 2026–2027](https://www.studyinjapan.go.jp/en/assets/pdf/scholarship_pamphlet_en.pdf) | Khoảng 83 quỹ tư nhân, 23 địa phương | Nhiều quỹ chỉ nhận người đã ở Nhật, cần gắn nhãn |
| 3 | [Campus Bourses](https://www.campusfrance.org/en/bursaries-foreign-students) (Pháp) | Chưa rõ | Lọc được theo quốc tịch |

Trước khi lấy tự động từ mỗi nguồn, đọc điều khoản sử dụng. Nguồn không cho thì chỉ nhập tay và dẫn link.

### Đợt 4. Chương trình học (`programs`)

Chỉ làm cho học bổng đã có link chính thức được duyệt ở Đợt 1. Đây là Phần 4 của thiết kế chatbot.

## 6. Khuôn dữ liệu v2

| Trường | Ghi chú |
|---|---|
| `degrees` | Nhiều giá trị: cử nhân, thạc sĩ, tiến sĩ |
| `deadlines` | Danh sách mốc: loại (nhập học, học bổng, giấy tờ), ngày, áp dụng cho ai |
| `deadlineStatus` | Đã công bố, chưa công bố, hoặc tùy nước |
| `eligibility`, `requirements`, `benefits` | Gạch đầu dòng tiếng Việt, tự viết lại |
| `eligibleForVietnam` | Có, không, hoặc chưa rõ, kèm câu trích |
| `minIelts`, `minGpa`, `amount`, `fields` | Chỉ điền khi trang nói rõ |
| `applicationUrl`, `officialUrl` | Trang nộp đơn và trang thông tin chính thức |
| `cycle` | Kỳ tuyển, để không lẫn số liệu năm cũ |
| `evidence` | Với từng trường: link, câu trích ngắn, ngày lấy, cách lấy |
| `reviewStatus` | Máy trích, đã duyệt, hoặc bị loại |

**Nơi lưu:** bắt đầu ở Postgres của chatbot trên laptop, không đụng DB production. Khi dữ liệu đạt chất lượng, mở PR riêng để nhóm đưa vào Supabase, nhờ đó trang chi tiết học bổng cũng có mục Quyền lợi và nút Nộp hồ sơ. Lúc đó cần sửa cả bộ kéo, nếu không học bổng mới lại mỏng như cũ.

## 7. Thay đổi ở phần tìm kiếm

- Mỗi học bổng tăng từ 1–2 lên khoảng 4–5 đoạn văn bản: thông tin chính, điều kiện, hồ sơ, quyền lợi, cách nộp. 80 học bổng sẽ có khoảng 320–400 đoạn (ước lượng).
- Câu hỏi về hạn, IELTS, GPA vẫn ưu tiên tra bảng. Câu hỏi về điều kiện, hồ sơ, quyền lợi dùng tìm kiếm văn bản.
- Câu trả lời dùng dữ liệu chưa duyệt phải có nhãn "chưa kiểm chứng".

## 8. Cách đo

| Chỉ số trên 80 học bổng đang mở | Hiện tại | Mục tiêu |
|---|---|---|
| Có link chính thức đã duyệt | 0% | ≥ 90% |
| Có đủ điều kiện, quyền lợi, hồ sơ | 0% | ≥ 80% |
| Có hạn nộp hoặc trạng thái hạn rõ ràng | Chưa đủ | 100% |
| Giá trị máy trích đúng, kiểm tay 20 học bổng | Chưa đo | ≥ 95%, riêng hạn nộp 100% |
| Lỗi mức cao trong bảng lỗi dữ liệu | 7 | 0 |

**Đo tác động lên chatbot:**
- Chạy lại nhóm dev trên v1 và v2 để kiểm tra điểm cũ có giảm khi có thêm nhiều đoạn văn bản.
- Soạn thêm khoảng 50 câu về điều kiện, hồ sơ, quyền lợi và cẩm nang, chia dev/test như cũ.
- Rà lại đáp án các câu "không có dữ liệu" và "thiếu trường", vì v2 có thể đã có câu trả lời.
- Không so trực tiếp điểm v2 trên bộ câu mới với điểm v1 trên bộ câu cũ.

Mọi con số trước và sau được ghi vào `scholarsgoChatbotEvidence.docx`. Lượt trích trên Colab có ảnh chụp kèm ghi chú.

## 9. Lịch dự kiến

| Thời gian | Việc | Phụ thuộc |
|---|---|---|
| 23/12 | Đợt 0, thử 10 học bổng, soạn nháp 5 bài cẩm nang | Kế hoạch được duyệt |
| 24–25/12 | Trích đủ 80 học bổng, người duyệt | Bản thử đạt độ chính xác |
| Từ khoảng 26/12 | Nạp v2, đo v1 so với v2 | Có điểm cuối trên v1, còn lượt Groq |
| Tuần 28/12 | Đợt 3 ưu tiên 1, 5 bài cẩm nang thêm | Đợt 1 xong |
| Đầu tháng 1/2027 | Đợt 3 ưu tiên 2, bắt đầu Đợt 4 | Kết quả đo v2 |

**Công duyệt của nhóm:** ước khoảng 3–5 phút mỗi học bổng, tức 4–7 giờ cho 80 học bổng. Chia 3 người thì mỗi người khoảng 1,5–2,5 giờ. Bản thử cho thấy phần kiểm tay có thể lớn hơn; tính lại khi có kết quả trích.

## 10. Rủi ro

| Rủi ro | Cách giảm |
|---|---|
| Model trích sai hạn nộp | Bắt buộc câu trích, kiểm bằng code, người duyệt 100% hạn nộp |
| Trang trường đổi link hoặc hạn | Lưu ngày lấy và mã băm, kiểm lại hàng tuần với học bổng sắp hết hạn |
| Thêm dữ liệu làm tìm kiếm kém đi | Đo v1 so với v2 trước khi chuyển, quay lại v1 được |
| Nhóm không đủ thời gian duyệt | Duyệt hạn nộp và link trước, phần còn lại gắn nhãn "chưa kiểm chứng" |
| Vi phạm điều khoản nguồn | Chỉ lưu sự kiện và link, bỏ nguồn cấm lấy tự động |
| Hết hạn mức Groq khi đo lại | Phần tìm kiếm không cần Groq; phần câu trả lời chia ra nhiều ngày |

## 11. Việc cần quyết

1. **Thứ tự:** làm sâu trước rồi mở rộng. *Đề xuất: đồng ý.*
2. **Nơi lưu:** laptop trước, Supabase sau qua PR của nhóm. *Đề xuất: đồng ý.*
3. **Người duyệt dữ liệu:** cần ít nhất một người trong nhóm. *Chưa có tên.*

## 12. Căn cứ và phần chưa kiểm

- Số hiện trạng: `docs/dataIssues.md`, `docs/evidence/`, bản xuất 21/12/2026.
- Nguyên nhân cột trống: đọc code `backend/src/ingestion/` trên nhánh `dev`, commit `98264e6`.
- Đã gọi thử một bài mỗi nguồn và lấy thử 4 trang học bổng trong lúc khảo sát. Không ghi vào DB.
- **Chưa kiểm:** điều khoản sử dụng của 4 trang tổng hợp còn lại, EACEA, DAAD, JASSO và Campus France; số học bổng DAAD và Campus Bourses mở cho người Việt; model nào chạy tốt trên GPU Colab.
