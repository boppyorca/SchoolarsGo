# MCP server của ScholarsGo: spec

Ngày viết: 2026-12-25. Nhánh: `feat/mcpServer`, gốc `595dfdcb`. Trạng thái: **đã duyệt 2026-12-25**, Q1 và Q2 theo mặc định.

## 1. Mục tiêu

Người dùng trò chuyện với Claude; Claude gọi ba công cụ chỉ đọc để tra học bổng thật trong dữ liệu ScholarsGo. Server không gọi LLM. Chạy được theo hai cách: stdio trên máy này và Streamable HTTP qua quick tunnel của Cloudflare. Hạn: 1 tuần.

Thứ tự làm, dừng ở đâu cũng dùng được:

1. Công cụ 1 và 2 chạy stdio
2. Xếp hạng `tfidf` và công cụ 3
3. `embed` và bảng đo
4. HTTP qua tunnel

## 2. Ngoài phạm vi

- Sửa `backend/`, `frontend/`, `contracts/`, chatbot web. Việc cần nhóm làm thì ghi vào `docs/build/mcpServer/viecChoNhom.md`.
- Đọc hồ sơ tài khoản ScholarsGo, đăng nhập, OAuth, đưa lên production.
- Bảng `programs` (chương trình học), Qdrant, cẩm nang.
- Tự cài phần mềm, tự tạo role hay đổi dữ liệu Postgres, gán nhãn thay chủ dự án.

## 3. Hiện trạng đã kiểm tra

Số liệu lấy từ `chatbot/eval/v2Facts.json` (chụp 2026-12-24); chưa đọc Postgres vì Docker đang tắt.

| Điều đã thấy | Ảnh hưởng |
|---|---|
| Bản v2 có 382 học bổng: 194 còn hạn, 115 không có ngày hạn, 73 đã đóng | Luật "còn mở" hiện có giữ 309 bản (194 + 115) |
| Trong 115 bản không có ngày hạn, có bản ghi "kỳ gần nhất đã đóng" | Luật SQL coi là mở nhưng thực tế chưa nộp được. Phải dùng thêm trạng thái của `facts_of` |
| Trong 309 bản: 15 có GPA tối thiểu, 30 có IELTS tối thiểu, 81 không ghi bậc học | Phần lớn tiêu chí GPA / IELTS sẽ là "chưa rõ" |
| Bản chép local không có cột `degree_source`, `eligible_nationalities`, `max_age` | Quốc tịch và tuổi luôn "chưa rõ"; bậc học cần quyết định Q1 |
| 41 bản ghi nhiều bậc trong một cột (`Bachelor, Master`) | Luật backend so bằng một giá trị, cần tách trước khi so |
| 115/309 bản ghi nước là `Europe` | Lọc theo nước cụ thể sẽ sót các bản này nếu không xử lý riêng |
| Code dựng v2 không điền `summary`, `field_of_study` cho học bổng mới | `text` gửi đi xếp hạng của các bản này có thể chỉ là tiêu đề, nên chất lượng xếp hạng bị giới hạn |
| Hợp đồng nhận tối đa 200 mục mỗi lần gọi | 309 ứng viên phải chia lô; điểm không được phụ thuộc lô |
| Quick tunnel không hỗ trợ SSE, tối đa 200 request cùng lúc, URL đổi mỗi lần tạo ([Cloudflare](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)) | HTTP phải trả JSON một lần, không giữ phiên |
| Claude gọi connector từ hạ tầng Anthropic, có lựa chọn không đăng nhập, bắt buộc cổng 443 ([Claude](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)) | URL `https://….trycloudflare.com/mcp` dùng được |
| `cloudflared` 2026.10.7 đã cài; chưa có model e5 trong máy | Phần `embed` cần tải model một lần |
| `.gitignore` gốc bỏ qua mọi thư mục `build/`, gồm cả `docs/build/` | Commit file ở đây phải dùng `git add -f` đúng đường dẫn |

Chưa tìm được tài liệu nêu giới hạn thời gian và kích thước kết quả mỗi lượt gọi công cụ của Claude; các trần ở mục 4.5 là lựa chọn của spec này.

## 4. Thiết kế

```
Claude Desktop / Code ── stdio ──┐
                                 ├─ MCP server (chatbot/chatbot/mcp) ── SELECT ── Postgres 127.0.0.1:5433, schema v2
Claude qua URL ─ cloudflared ─ HTTP 127.0.0.1:8010/mcp ─┘        └── POST /v1/rank ── ai/ 127.0.0.1:8001
```

### 4.1 So với kiến trúc đề xuất

Giữ nguyên: MCP nằm trong `chatbot/`, xếp hạng nằm trong `ai/`, hợp đồng `contracts/rank` không đổi. Bốn điểm làm rõ:

- **SDK:** `mcp>=2.4,<3` (bản chính thức, hiện là 2.4.1). HTTP chạy `stateless_http=True`, `json_response=True` vì quick tunnel không hỗ trợ SSE.
- **`embed` chạy bằng ONNX** (`onnxruntime` + `tokenizers`, file `onnx/model.onnx` của `intfloat/multilingual-e5-small`, ghim revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`), không kéo PyTorch vào `ai/`. Hai thư viện này là nhóm tùy chọn, chỉ cài khi dùng `embed`.
- **IDF của `tfidf` cố định** trong một file dựng sẵn, không tính theo từng lô. Nếu tính theo lô thì cùng một học bổng có điểm khác nhau và không gộp được 309 ứng viên.
- **Cấu hình riêng** ở `chatbot/.env.mcp`, không dùng chung `.env` của chatbot, để tiến trình công khai không cầm khóa Groq hay tài khoản Postgres có quyền ghi. Hiện git **chưa** bỏ qua file này: Builder thêm vào `chatbot/.gitignore` trước khi chủ dự án điền, và thêm `ai/.gitignore` cho ảnh chụp dữ liệu.

### 4.2 Lệnh và cấu hình

| Lệnh (trong `chatbot/`) | Việc |
|---|---|
| `python -m chatbot.cli mcp` | chạy stdio |
| `python -m chatbot.cli mcp --http --port 8010` | chạy HTTP, chỉ nghe `127.0.0.1`, đường dẫn `/mcp` |

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `MCP_DATABASE_URL` | bắt buộc | kết nối bằng role `mcp_reader` |
| `DATA_VERSION` | `v2` trong file mẫu | bản dữ liệu |
| `RANK_URL` | `http://127.0.0.1:8001` | chỉ nhận địa chỉ loopback |
| `RANK_KEY` | bắt buộc cho công cụ 3 | khóa nội bộ giữa MCP và `ai/` |

### 4.3 Ba công cụ

Tên trường là hợp đồng để Tester viết test trước. Mọi công cụ khai báo `readOnlyHint`.

**`searchScholarships`**
- Vào: `country`, `degree` (`Bachelor` / `Master` / `PhD`), `gpa` + `gpaScale` (4 / 5 / 10 / 100, mặc định 4), `ielts`, `deadlineFrom`, `deadlineTo` (YYYY-MM-DD), `limit` (1–10, mặc định 5). Tất cả tùy chọn.
- Ra: `{ total, items[], notes[], dataNotice }`.
- `gpa`, `ielts` là điểm của người hỏi: bỏ bản yêu cầu cao hơn; bản không ghi yêu cầu vẫn giữ, xếp sau và ghi trong `unknownCriteria`.
- Có `deadlineFrom` / `deadlineTo` thì chỉ trả bản có mốc hạn trong khoảng đó. Bản chưa rõ hạn (`state = "unknown"`) vì thế không nằm trong `items`; có bản như vậy khớp mọi điều kiện còn lại thì `notes` nêu số bản và cách xem (mục 4.7, vòng sửa 6).

**`getScholarship`**
- Vào: `id` hoặc `name` (đúng một trong hai); `profile` tùy chọn: `gpa`, `gpaScale`, `certificates[{type, score}]`, `targetDegree`.
- Ra: `{ scholarship, eligibility?, candidates?, notes[], dataNotice }`. `eligibility = { overall, checks[{criterion, status, need, have}] }`, `status` ∈ `pass` / `fail` / `unknown`, kèm nhãn `đạt` / `thiếu` / `chưa rõ`.
- Tên khớp nhiều học bổng thì trả `candidates` (tối đa 5) để Claude hỏi lại, không tự chọn. Học bổng đã đóng vẫn xem được, `state` ghi rõ.

**`recommendScholarships`**
- Vào: `field` (bắt buộc), `targetDegree`, `targetCountry`, `gpa`, `gpaScale`, `certificates`, `limit` (1–10, mặc định 5).
- Ra: `{ items[{ …thẻ học bổng, score, reasons[≤3], checks[] }], rankedBy, model, notes[], dataNotice }`.
- `ai/` tắt, quá giờ hoặc trả sai: vẫn trả danh sách đã lọc, xếp theo hạn gần nhất, `rankedBy = "deadline"` và có câu báo trong `notes`.

**Thẻ học bổng** (mọi công cụ): `id`, `title`, `provider`, `country`, `countryMatch` (`exact` / `region`), `degree`, `state` (`open` / `unknown` / `reopening` / `closed`), `deadline` (YYYY-MM-DD hoặc `null`), `deadlineText`, `sourceUrl` (tuyệt đối, http/https), `dataUpdatedAt`. Không có ngày hạn thì `deadline = null` và `deadlineText` nói rõ là chưa rõ, không để trống. `getScholarship` có thêm `webText` gồm các đoạn cào từ web.

### 4.4 Luật dữ liệu

- **Còn mở** = `OPEN_SQL` **và** trạng thái `facts_of` là `open` hoặc `unknown`. Công cụ 1 và 3 bỏ `closed` và `reopening`. Ngày tính theo giờ Việt Nam.
- **Nước:** dùng `regions.py`. Bản ghi đúng nước xếp trước; bản chỉ ghi khu vực (`Europe`, `International`) thêm vào khi còn chỗ, `countryMatch = "region"`.
- **Điều kiện:** chép `evaluate()` và bảng quy đổi của backend sang Python, xét đủ 5 tiêu chí. Cột nhiều bậc được tách trước khi so: có bậc mục tiêu thì `pass`.
- **Đối chiếu:** một script Node chạy `eligibility.service.js` thật (model giả lập) trên bộ ca chung, ghi kết quả chuẩn ra file; test Python so từng ca. File chuẩn lưu mã băm của các file luật bên backend, luật đổi thì test báo.
- **Gợi ý:** lọc còn mở → lọc nước mục tiêu → bỏ bản có tiêu chí `fail` → `/v1/rank` theo lô 200 → gộp theo `score`, bằng điểm thì theo `id`.

### 4.5 An toàn khi công khai

| Mục | Trần |
|---|---|
| Body HTTP | 64 KB |
| Mỗi chuỗi đầu vào | 200 ký tự; tối đa 5 chứng chỉ |
| Kết quả | 10 học bổng; toàn bộ kết quả tối đa 40.000 ký tự |
| Thời gian một lượt | 10 giây; câu SQL 3 giây; `/v1/rank` 5 giây |
| Chạy cùng lúc | 4 lượt, thêm 20 lượt chờ, chờ tối đa 5 giây |
| Trần chung | 120 lượt / phút cho toàn server |
| Theo IP (`CF-Connecting-IP`) | 30 lượt / phút; bỏ qua với dải IP Anthropic công bố, vì nhiều người dùng chung |

- Vượt trần trả lỗi ngắn, có gợi ý thử lại sau; server không treo, không sập.
- **Postgres:** role `mcp_reader`, chỉ `SELECT` trên `v2.scholarships`, giao dịch mặc định chỉ đọc, tối đa 5 kết nối. Lệnh tạo role viết sẵn ở `docs/build/mcpServer/mcpReader.sql` cho chủ dự án chạy.
- **Riêng tư:** log chỉ có tên công cụ, mã kết quả, thời gian. Không ghi tham số, kể cả trong thông báo lỗi kiểm đầu vào và traceback. Dữ liệu vẫn đi qua Claude và Cloudflare; README phải nói rõ.
- **Chữ cào từ web:** đi qua các bộ lọc sẵn có (`source_guard`, `contacts`), chỉ nằm trong trường dữ liệu và được đánh dấu là nội dung chưa kiểm chứng; `dataNotice` nói đó là dữ liệu, không phải chỉ dẫn. Bộ lọc theo mẫu câu có thể sót, nên không coi là chốt chặn duy nhất.
- **Tunnel:** `cloudflared tunnel --url http://127.0.0.1:8010 --http-host-header 127.0.0.1:8010`. Giữ kiểm tra `Host` của SDK thay vì tắt nó. Không đụng ngrok và chatbot đang chạy ở cổng 8002.

### 4.6 Đo xếp hạng

- 10 hồ sơ giả ở `ai/experiments/profiles.json`. Ảnh chụp học bổng (tiêu đề, tóm tắt) nằm ở thư mục bị git bỏ qua; chỉ commit id, nhãn và kết quả.
- Chốt cấu hình cả bốn phương án **trước** khi gán nhãn. Bốn phương án nhận cùng tập ứng viên của công cụ 3.
- Phương án 0 chạy đúng `RecommendService` của backend bằng Node, model giả lập đọc từ ảnh chụp. Cột nhiều bậc được đổi thành bậc mục tiêu nếu có chứa nó.
- Bảng gán nhãn là một trang HTML: gộp top 5 của bốn phương án, xáo thứ tự, không hiện phương án nào đưa ra, tối đa 20 dòng mỗi hồ sơ. Chủ dự án chọn phù hợp / không phù hợp rồi tải file kết quả về.
- precision@5 = số bản phù hợp trong 5 bản đầu / 5; ít hơn 5 kết quả vẫn chia cho 5.
- `embed` thành mặc định khi trung bình hơn phương án 0 ít nhất 0,1 **và** không hồ sơ nào kém quá 0,2. Không đạt thì `tfidf` là mặc định và báo đúng số đo.
- Đổi cấu hình sau khi có nhãn thì phải bổ sung nhãn cho bản mới lọt top 5 và ghi rõ trong báo cáo.

### 4.7 Làm rõ khi viết test (Planner chốt 2026-12-25)

- `overall` là `unknown` khi quốc tịch và tuổi chưa có dữ liệu, dù ba tiêu chí còn lại đều đạt. `notes` của `getScholarship` giải thích điều này.
- Trần 40.000 ký tự tính cho **tổng** khối chữ và `structuredContent` của một kết quả.
- Thiếu `RANK_KEY`: server vẫn chạy, công cụ 3 lùi về xếp theo hạn như khi `ai/` tắt.
- Học bổng bị tắt (`is_active = false`): công cụ 2 trả "không tìm thấy". Bản quá hạn vẫn xem được.
- `countryMatch` là `null` khi không hỏi nước. `total` đếm mọi bản khớp, gồm bản khu vực.
- Link nguồn lấy link http/https hợp lệ đầu tiên trong `source_url`, `public_url`, `application_url`. Không có link nào hợp lệ thì công cụ 1 và 3 bỏ bản đó, công cụ 2 trả "không tìm thấy".
- Trần số lượt (theo phút, theo IP) chỉ áp cho HTTP và chỉ đếm lượt gọi công cụ. Trần thời gian, kích thước và số lượt cùng lúc áp cho cả stdio.
- Một lô `/v1/rank` hỏng thì cả danh sách xếp theo hạn. Hỏi nước ngoài châu Âu chỉ kèm bản `International`.
- Sau phần 1: lọc theo bậc thì bản không ghi bậc vẫn giữ, xếp sau và có ghi chú. `min_gpa` / `min_ielts` bằng 0 coi như không ghi. `provider` dài hơn 80 ký tự là đoạn mô tả nên trả `null`. Phạm vi và ghi chú của mốc hạn chỉ nằm trong `webText.deadlines`. Tham số lạ bị từ chối.
- Sau vòng sửa 1: không nhận ra tên nước thì `items` rỗng, công cụ 1 trả `total = null` và ghi chú nói rõ chưa tìm gì, thay vì báo 0 học bổng. Tên chung của nhiều học bổng luôn trả `candidates`.
- Sau vòng sửa 2 đến 4 (tìm theo tên): chữ chung (bậc học, đối tượng, mức hỗ trợ) và tên nước không được thu một nhóm nhiều bản thành một bản trả thẳng; gõ không dấu, chữ hoa hay chữ thường cho cùng kết quả; tên chỉ là ngành hoặc kèm sai nước thì "không tìm thấy".
- Sau review (vòng sửa 5): thẻ của bản đang mở mà có mốc hạn học bổng đã qua, hoặc các mốc có phạm vi khác nhau, thì `deadlineText` có câu `LƯU Ý` do code viết, và công cụ 1, 3 thêm một dòng `notes`. Khi người gọi nêu bậc, mốc ghi rõ cho bậc đó đã qua và mọi mốc còn lại đều ghi rõ cho bậc khác, thì `deadline = null` dù `state = open` và `deadlineText` nói mốc của bậc đó đã qua. Phạm vi không nêu bậc hoặc đọc không chắc thì chỉ dùng câu chung; học bổng vẫn ở trong danh sách. Phạm vi của mốc vẫn chỉ nằm trong `webText.deadlines`.
- Sau review: tên chỉ khớp theo chữ cái đầu của tiêu đề, hoặc nêu bậc khác bậc dữ liệu ghi, thì trả `candidates` (kể cả khi chỉ có một bản) kèm ghi chú. Dòng dữ liệu có mốc hạn hỏng bị bỏ qua, log chỉ ghi id và loại lỗi. `dataNotice` nêu cả `title`, `provider`, `country`, `degree` là chữ từ web.
- Sau lần thử bằng Claude thật (vòng sửa 6, chủ dự án duyệt 2026-12-26): lọc theo khoảng hạn làm bản chưa rõ hạn biến mất mà kết quả không nhắc, nên Claude trả lời như thể không còn học bổng nào ở nước được hỏi. Từ vòng này, khi có `deadlineFrom` hoặc `deadlineTo` và có bản `state = "unknown"` khớp mọi điều kiện còn lại (nước, bậc, GPA, IELTS), `notes` của công cụ 1 có đúng một dòng chứa cụm `chưa rõ hạn` và tên tham số `deadlineFrom`: dòng đó nêu số bản bị để ngoài danh sách và dặn gọi lại không kèm khoảng hạn để xem. Có hỏi nước thì nêu riêng `N bản ghi đúng nước` và `M bản chỉ ghi khu vực` (đếm như ghi chú về nước); không hỏi nước thì nêu `N học bổng`. Dòng này có cả khi `items` rỗng. Không lọc theo hạn, hoặc không có bản nào như vậy, thì không có dòng này. `total`, `items` và thứ tự xếp không đổi. Bản có mốc hạn nằm ngoài khoảng không được đếm vào dòng này. Cách đếm theo đúng cách lọc ở mục 4.3: bản không ghi bậc, GPA hay IELTS vẫn được đếm như trong `items`, nên dòng nhắc nói các bản đó không trái điều kiện nào khác và dặn đừng nói là đủ điều kiện. Bản không có link nguồn hợp lệ không được đếm; không nhận ra tên nước thì không có dòng này. Bản có hạn xếp trước và mỗi lượt trả tối đa 10 bản, nên gọi lại có thể không thấy đủ: dòng nhắc dặn gọi lại với `limit = 10`, chỉ gọi thêm khi còn thu hẹp được (thêm nước, rồi thêm bậc), không thì nói thẳng với người dùng là còn bản công cụ chưa hiện được. Công cụ chưa có cách liệt kê riêng bản chưa rõ hạn.
- Giao diện chi tiết test dựa vào: `chatbot/tests/acceptance/README.md`, mục "Giao diện ngoài spec".

## 5. Tiêu chí nghiệm thu

Kết quả từng tiêu chí: pass / fail / not_tested, kèm bằng chứng. Test bị bỏ qua (skip) không tính là pass.

### Phần 1: công cụ 1 và 2, stdio

| Mã | Tiêu chí |
|---|---|
| AC-1 | MCP client thật nối qua stdio, liệt kê đúng công cụ của phần đang làm, mọi công cụ có `readOnlyHint`; stdout chỉ có thông điệp MCP |
| AC-2 | `searchScholarships` lọc đúng theo từng bộ lọc và khi kết hợp; `UK`, `Anh` và `United Kingdom` cho cùng kết quả |
| AC-3 | Công cụ 1 không trả bản đã đóng, bị tắt, quá hạn hay `reopening`; hạn đúng hôm nay (giờ VN) vẫn là còn mở |
| AC-4 | Bản không ghi GPA / IELTS không bị loại, xếp sau bản có ghi và đạt, có tên trong `unknownCriteria` |
| AC-5 | `getScholarship` xem được theo `id` và theo tên; tên mơ hồ trả `candidates`; không có thì báo không tìm thấy, không trả bản gần giống |
| AC-6 | Xét điều kiện trả đủ đạt / thiếu / chưa rõ; thiếu dữ liệu ở học bổng hoặc ở người hỏi luôn là `unknown`, không bao giờ là `fail` |
| AC-7 | Bản Python cho cùng `overall` và từng `check` với backend trên toàn bộ bộ ca chung, gồm ca biên về quy đổi GPA, TOEFL, TOEIC, làm tròn và tuổi; luật backend đổi thì test báo |
| AC-8 | Mọi học bổng trong mọi kết quả có `sourceUrl` tuyệt đối, `dataUpdatedAt` và `deadline`, hoặc `deadline = null` kèm `deadlineText` nói rõ |

### Phần 2: `tfidf` và công cụ 3

| Mã | Tiêu chí |
|---|---|
| AC-9 | `RANK_MODEL=tfidf` khớp cấu trúc `contracts/rank`; test hợp đồng cũ vẫn qua; `git diff 595dfdcb -- contracts/` trống |
| AC-10 | Cùng một học bổng có cùng điểm dù nằm ở lô nào; chạy lại cho cùng kết quả; điểm trong 0–1 |
| AC-11 | `recommendScholarships` không trả bản có tiêu chí `fail`, giữ bản `unknown`, xếp giảm dần theo điểm, tối đa 3 lý do mỗi bản |
| AC-12 | Hơn 200 ứng viên vẫn được chấm hết và gộp đúng thứ tự |
| AC-13 | Tắt `ai/`, trả chậm hoặc trả sai: công cụ 3 vẫn trả lời trong trần thời gian với `rankedBy = "deadline"` và lời báo |

### Phần 3: `embed` và bảng đo

| Mã | Tiêu chí |
|---|---|
| AC-14 | `RANK_MODEL=embed` khớp hợp đồng, đúng revision đã ghim; `/health.ready` là `false` khi đang nạp; test thường không tải model |
| AC-15 | Đo và ghi lại RAM đỉnh của `ai/` khi chạy `embed`; không nạp bge-m3 |
| AC-16 | Trang gán nhãn có đủ 10 hồ sơ, che tên phương án, xuất được file; không có nhãn nào điền sẵn |
| AC-17 | Báo cáo precision@5 của `mock`, `tfidf`, `embed`, phương án 0 theo từng hồ sơ và trung bình, dựng lại được từ file nhãn; mặc định chọn đúng quy tắc 4.6. **Chưa có nhãn thì là not_tested**, không tính là vòng sửa hỏng |

### Phần 4: HTTP và an toàn

| Mã | Tiêu chí |
|---|---|
| AC-18 | MCP client thật gọi được cả ba công cụ qua HTTP cục bộ và qua URL quick tunnel, không cần khóa |
| AC-19 | Server MCP và `ai/` chỉ nghe loopback; tunnel chỉ trỏ tới cổng 8010; qua URL tunnel không tới được route nào ngoài `/mcp` |
| AC-20 | Role `mcp_reader` đọc được `v2.scholarships`; ghi, xóa, tạo bảng và đọc bảng khác đều bị Postgres từ chối; server dừng ngay nếu thiếu `MCP_DATABASE_URL` |
| AC-21 | Từng trần ở mục 4.5 được thử vượt: trả lỗi gọn, không lộ chi tiết nội bộ, server vẫn phục vụ lượt sau |
| AC-22 | 40 lượt gọi cùng lúc từ một IP trong dải Anthropic: không quá 4 lượt chạy cùng lúc, lượt thừa chờ hoặc bị từ chối đúng luật, không bị chặn theo IP |
| AC-23 | Gọi cả ba công cụ với giá trị đánh dấu, gồm đầu vào sai và lỗi giữa chừng: log của MCP và `ai/` không chứa giá trị nào trong số đó |
| AC-24 | Dữ liệu có lệnh chèn ở tiêu đề, tóm tắt, điều kiện và ghi chú hạn: các mẫu lệnh trong bộ test không xuất hiện ngoài trường đánh dấu là chữ từ web; `dataNotice` luôn có mặt |

### Chung

| Mã | Tiêu chí |
|---|---|
| AC-25 | `ruff check`, `ruff format --check`, `pytest` qua ở cả `chatbot/` và `ai/`; không có thay đổi ngoài `chatbot/`, `ai/`, `docs/build/mcpServer/`; test nghiệm thu không đổi từ commit của Tester |
| AC-26 | README có cách nối Claude Desktop, Claude Code và URL, cách bật / tắt, và dữ liệu đi qua đâu |

### Vòng sửa 6: dòng nhắc bản chưa rõ hạn

| Mã | Tiêu chí |
|---|---|
| AC-27 | `searchScholarships` có `deadlineFrom` hoặc `deadlineTo`: bản chưa rõ hạn khớp mọi điều kiện còn lại không nằm trong `items` nhưng được đếm trong đúng một dòng `notes` theo mục 4.7 (tách bản ghi đúng nước và bản khu vực khi có hỏi nước), kể cả khi `items` rỗng. Bản bị loại vì nước, bậc, GPA hay IELTS, bản đã đóng, và bản có hạn ngoài khoảng không được đếm. Không lọc theo hạn hoặc không có bản nào như vậy thì không có dòng đó |

## 6. Giả định

1. Dữ liệu phục vụ là bản v2. Không nạp, cập nhật hay sửa dữ liệu; `dataUpdatedAt` cho thấy dữ liệu cũ tới đâu.
2. Test cần Postgres thật dùng một container dùng một lần (`127.0.0.1:5434`, RAM 128 MB, dữ liệu trong bộ nhớ, tự xóa), tách hẳn Postgres của chatbot.
3. Model e5 được tải một lần từ Hugging Face khi tới phần 3.
4. Công cụ không hỏi quốc tịch và năm sinh, vì dữ liệu local chưa có cột để so.
5. Claude truyền ngành học bằng tiếng Anh khi được mô tả công cụ hướng dẫn; `tfidf` không hiểu nghĩa giữa hai ngôn ngữ.
6. Nhãn do AI (Claude) gán trên 10 hồ sơ giả; chủ dự án chấp nhận dùng nguyên bản, chưa soát từng dòng. Khoảng 19 trong 125 dòng là ngành gần chứ không trùng nên precision@5 còn nhiễu; báo cáo phải nói rõ cả hai điều. Quy tắc đã dùng khi gán:
   - Erasmus Mundus ghi "Europe" là đúng nước khi nước muốn học ở châu Âu (18 dòng phù hợp ở p02, p04, p07, p08).
   - Quỹ Nhật đòi đang học sẵn ở Nhật vẫn phù hợp nếu đúng ngành và bậc.
   - Điều kiện ngoài ngành, bậc, nước (chỉ cho giảng viên, chỉ cho nữ, cần kinh nghiệm) không làm mất điểm.
   - Hạn nộp vào trường đã qua không làm mất điểm.
7. Tunnel chỉ bật trong lúc kiểm chứng hoặc demo, tắt ngay sau đó.

## 7. Chủ dự án đã quyết

| # | Câu hỏi | Quyết định |
|---|---|---|
| Q1 | Bậc học trong bản v2 có đủ tin để báo "thiếu" không? Bản local không lưu nguồn của giá trị này | **Có.** Người tìm Bachelor sẽ không thấy học bổng chỉ dành cho Master. Rủi ro: bậc học giữ từ v1 mà sai thì loại nhầm. Chọn "không" thì các bản đó là "chưa rõ" và vẫn được gợi ý |
| Q2 | Nước mục tiêu ở công cụ 3 là bộ lọc hay chỉ cộng điểm? | **Bộ lọc**, kèm bản chỉ ghi khu vực và có đánh dấu |

## 8. Việc chủ dự án cần làm

| Khi nào | Việc |
|---|---|
| Trước khi kiểm chứng phần 1 | Bật Docker và Postgres của chatbot; chạy `mcpReader.sql`, đặt mật khẩu cho role; điền `chatbot/.env.mcp` |
| Phần 3 | Gán nhãn, tối đa 200 dòng |
| Phần 3 | Có thể cần tắt chatbot ở cổng 8002 trong lúc đo `embed`, vì máy chỉ có 8 GB RAM |
| Phần 4 | Thêm URL tạm vào Claude để thử từ tài khoản thật |
