# Test nghiệm thu MCP server

Tiêu chí: `docs/build/mcpServer/spec.md` mục 5. Test viết trước khi có code và không đổi trong lúc làm (AC-25). Mã AC nằm trong tên test. Phần của dịch vụ xếp hạng ở `ai/tests/acceptance`.

## Chạy

```bash
cd chatbot && uv run pytest -q tests/acceptance      # khoảng 2–3 phút
uv run pytest -q tests/acceptance -k ac3             # một tiêu chí
cd ai && uv run pytest -q tests/acceptance
```

Nhanh hơn: phần không cần Docker chạy song song với phần cần Docker. Từ gốc repo:

```bash
(cd ai && uv run pytest -q tests/acceptance) &
(cd chatbot && uv run pytest -q tests/acceptance/test_ac_eligibility.py) &
(cd chatbot && uv run pytest -q -rs tests/acceptance --ignore tests/acceptance/test_ac_eligibility.py) &
wait
```

Không chia nhỏ phần thứ ba để chạy song song: các test đó dùng chung một container, và có test khóa bảng hoặc đo thời gian. Khi đang sửa một phần thì chạy riêng file của phần đó.

- Cần Docker đang bật và đã có image `postgres:16.16-alpine`. Thiếu thì các test cần Postgres **skip**. Skip không phải pass: khi kiểm chứng phải chạy với `-rs` và không còn dòng skip nào vì Docker.
- Postgres tạm: container `sgmcp-acceptance-pg`, `127.0.0.1:5434`, 128 MB, dữ liệu trong bộ nhớ, tự xóa. Cổng và tên ghi cứng trong `postgres.py`, có kiểm `cluster_name` trước khi ghi. Test không đọc `DATABASE_URL` và không nối cổng 5433.
- Chỉ chạy một lượt mỗi lúc: hai lượt cùng lúc tranh nhau container.
- Test tính theo ngày hiện tại ở Việt Nam. Chạy vắt qua 0 giờ thì chạy lại.

| File | Tiêu chí |
|---|---|
| `test_ac_stdio.py` | AC-1 đến AC-6, AC-8, AC-21 (phần áp cho stdio) |
| `test_ac_eligibility.py` | AC-7 (không cần Docker) |
| `test_ac_recommend.py` | AC-11 đến AC-13 |
| `test_ac_http.py` | AC-18, AC-19 (phần cục bộ), AC-21, AC-22 |
| `test_ac_reader.py` | AC-20 |
| `test_ac_privacy.py` | AC-23, AC-24 |
| `test_ac_deadline_note.py` | AC-27 |
| `ai/tests/acceptance` | AC-9, AC-10, AC-14 (phần không cần model), AC-16 (10 hồ sơ), AC-17 (công thức), AC-23 (log của `ai/`) |

## Giao diện ngoài spec

Spec không ghi những điểm này nên test phải tự chọn. Muốn đổi thì báo Planner để sửa test, không lách.

**AC-7**

- `chatbot/scripts/eligibilityGolden.mjs` in file chuẩn ra stdout, không in gì khác. Test chạy nó trong `ScholarGo-api/` bằng `node --import ./register.js --experimental-test-module-mocks <script>`. Không cần `node_modules` nếu giả lập hai model `scholarship` và `profile`.
- `chatbot/tests/fixtures/eligibilityGolden.json` là đúng kết quả đó:

  ```json
  {
    "sources": { "ScholarGo-api/src/services/eligibility/eligibility.service.js": "<sha256 của file>" },
    "casesSha256": "<sha256 của eligibilityCases.json>",
    "results": { "<id của ca>": "giá trị luật trả về" }
  }
  ```

  `sources` có ít nhất: `services/eligibility/eligibility.service.js`, `constants/eligibility.js`, `constants/recommend.js`, `utils/eligibility/eligibility.js`, `utils/helpers.js`.
- Bản Python ở `chatbot.mcp.eligibility`: `evaluate(profile, scholarship, today)`, `to_gpa4(value, scale)`, `to_ielts(type, score)`. Tham số và tên cột như backend, `today` là chuỗi `YYYY-MM-DD`. Mỗi check được có thêm trường (nhãn).
- Bộ ca `eligibilityCases.json`: mỗi ca có `id`, `note`, `rule`. `evaluate` dùng `profile`, `scholarship`, `today`; `toGpa4` dùng `value`, `scale`; `toIelts` dùng `type`, `score`.

**Server**

- Chỉ đọc cấu hình từ biến môi trường. Không tự nạp `.env.mcp`: chạy bằng `uv run --env-file .env.mcp`, như các lệnh khác của chatbot. Tự nạp thì test có thể vô tình nối Postgres thật.
- Thiếu hoặc rỗng `MCP_DATABASE_URL`, hay `RANK_URL` ngoài loopback: dừng với mã khác 0, stderr nêu tên biến, stdout rỗng.
- `unknownCriteria` nằm trong từng học bổng của công cụ 1, giá trị `gpa` / `ielts`.
- Nhãn `đạt` / `thiếu` / `chưa rõ` là giá trị của một trường trong check, tên trường tùy chọn.
- `notes` của công cụ 2 khi có `profile`: nhắc tới "quốc tịch" và "tuổi" để giải thích `overall`.
- `webText` nằm trong `scholarship`. Khối chữ của kết quả là JSON cùng cấu trúc với `structuredContent`, nếu không thì không được chứa chữ cào từ web.
- Không tìm thấy: thông báo có cụm "không tìm thấy", không kèm `scholarship` hay `candidates`.
- Vượt trần số lượt hoặc hàng chờ: lỗi có cụm "thử lại". Mọi thông báo lỗi dài tối đa 500 ký tự.
- Log mỗi lượt gọi có tên công cụ, kể cả lượt bị từ chối.
- Body quá 64 KB trả 413; đường dẫn khác `/mcp` trả 404.
- Trần 40.000 ký tự tính tổng khối chữ và `structuredContent` (spec 4.7).

**AC-27**

- Dòng nhắc là một phần tử của `notes`, có đủ ba cụm `chưa rõ hạn`, `deadlineFrom`, `gọi lại`. Không dòng nào khác có cả hai cụm đầu. Chữ hoa hay thường đều được, trừ `deadlineFrom`.
- Có hỏi nước: dòng đó có `N bản ghi đúng nước` và `M bản chỉ ghi khu vực`, viết bằng chữ số, luôn đủ cả hai kể cả khi một số bằng 0. Không hỏi nước: có `N học bổng`, không có chữ "đúng nước".
- Số đếm là mọi bản khớp, không phụ thuộc `limit`.
- Được đếm: mọi bản `state = "unknown"`, gồm bản chỉ có hạn nộp đơn vào trường và bản có đợt trước đã qua mà đợt sau chưa công bố ngày. Lọc theo bậc thì bản không ghi bậc cũng được đếm, như trong `items`. Bản không có link nguồn hợp lệ thì không, vì gọi lại cũng không thấy.
- Không nhận ra tên nước (`total = null`) thì không có dòng này.
- Dữ liệu của file này không nằm trong `ROWS` của `seed.py`: bản khu vực chưa rõ hạn khớp mọi nước châu Âu nên làm đổi kết quả của test khác. File tự thêm lúc bắt đầu và xóa khi xong.

**AC-14, AC-17 (trong `ai/`)**

- Tên model và revision đã ghim nằm trong code ở `ai/app`. `onnxruntime` và `tokenizers` cùng nằm trong một nhóm tùy chọn.
- `RANK_MODEL=embed` mà chưa có model: server vẫn chạy, `/health` trả `ready: false`.
- `experiments/profiles.json` là mảng 10 hồ sơ, mỗi hồ sơ có `id`.
- `python experiments/report.py --top5 F --labels F` in JSON `{ precision: {phương án: {hồ sơ: số}}, mean: {phương án: số}, default }`. Phương án: `mock`, `tfidf`, `embed`, `rules` (phương án 0). `top5`: `{phương án: {hồ sơ: [id]}}`. `labels`: `{hồ sơ: {id: true/false}}`. Có id chưa gán nhãn thì mã thoát khác 0, stderr nêu id đó.

## Kiểm tay

Ghi kết quả pass / fail / not_tested kèm bằng chứng (lệnh, kết quả, ảnh). Không có điều kiện để thử thì là not_tested.

| Mã | Cách kiểm |
|---|---|
| AC-9 | `git diff 595dfdcb -- contracts/rank/` trống (có test, nhưng skip khi clone nông) |
| AC-13 | Chạy với `ai/` thật: gọi công cụ 3, tắt `ai/`, gọi lại. Lần hai có `rankedBy = "deadline"` và lời báo |
| AC-14 | Cài nhóm tùy chọn, tải model, chạy `RANK_MODEL=embed`. Hỏi `/health` liên tục từ lúc bật: `false` rồi `true`. Gửi `contracts/rank/rankRequest.json`, so cấu trúc với `rankResponse.json`. Đối chiếu revision của thư mục đã tải. Đổi `HF_HOME` sang thư mục trống, chạy trọn `uv run pytest`: thư mục vẫn trống |
| AC-15 | `/usr/bin/time -l` với `ai/` ở chế độ `embed`, gửi 2 lô 200 mục, đọc `maximum resident set size`. Ghi máy, ngày, số mục. Trước đó xem RAM còn trống; `ps` không có tiến trình nào nạp bge-m3 |
| AC-16 | Mở trang bằng trình duyệt: đủ 10 hồ sơ, tối đa 20 dòng mỗi hồ sơ, chưa ô nào được chọn. Tìm `mock`, `tfidf`, `embed`, `rules`, `phương án` trong mã nguồn trang: không có. Chọn vài dòng, xuất file, đưa vào `report.py` |
| AC-17 | Cần nhãn do chủ dự án gán. Chạy lại `report.py` từ file nhãn đã commit, so từng số với báo cáo. Chưa có nhãn: not_tested |
| AC-18 | Bật tunnel theo mục 4.5 của spec, gọi cả ba công cụ bằng `mcp.Client("https://….trycloudflare.com/mcp")`, rồi thêm URL vào Claude và hỏi thử |
| AC-19 | `lsof -nP -iTCP:8010 -iTCP:8001 -sTCP:LISTEN`: chỉ `127.0.0.1`. Qua URL tunnel: `/`, `/health`, `/v1/rank`, `/docs` đều 404. Lệnh `cloudflared` chỉ có một `--url`, trỏ cổng 8010. Tắt tunnel, URL không còn trả lời |
| AC-21 | Vượt 120 lượt / phút, đợi 60 giây, gọi lại phải được (test không đợi) |
| AC-23 | Sau khi thử qua tunnel, tìm giá trị đánh dấu trong log của MCP, `ai/` và `cloudflared` |
| AC-25 | Chạy lệnh kiểm tra ở cả hai thư mục. Phạm vi thay đổi chỉ xét trên nhánh `feat/mcpServer`: `git diff --stat 595dfdcb c79841b9` chỉ có `chatbot/`, `ai/`, `docs/build/mcpServer/` (sau khi gộp với việc khác thì không xét). `git diff <mốc gần nhất của Tester> -- chatbot/tests/acceptance ai/tests/acceptance` trống |
| AC-26 | Làm theo README từ đầu với Claude Desktop, Claude Code và URL; đọc phần dữ liệu đi qua Claude và Cloudflare |
