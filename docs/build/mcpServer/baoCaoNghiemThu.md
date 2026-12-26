# Báo cáo nghiệm thu MCP server ScholarsGo

Ngày 26/12/2026 · nghiệm thu trên nhánh `feat/mcpServer`, gốc `595dfdcb`; code đã vào `dev` qua PR #117. Spec: `spec.md` cùng thư mục. Test nghiệm thu do Tester viết ở commit `53dac1f7`, không đổi từ đó.

> Báo cáo này ghi lại lần nghiệm thu trên nhánh `feat/mcpServer` (commit `c79841b9`). Sau đó nhánh được gom với các nhánh chatbot khác và gộp code mới của nhóm: `backend/` và `frontend/` nay là `ScholarGo-api/` và `ScholarGo-ui/`, và test nghiệm thu được cập nhật đường dẫn (mốc mới `b8b3c553`). Mã commit, tên thư mục và số test bên dưới là của thời điểm nghiệm thu. Riêng vòng sửa 6 (mục 7) làm sau khi MCP server đã vào `dev`, trên nhánh `fix/mcpDeadlineNote`; kết quả thử qua tunnel cố định (mục 8) cũng ghi trên nhánh đó. Nhánh `fix/mcpDeadlineNote` đã push ngày 26/12/2026, chưa mở PR vào `dev`.

## Kết quả

- 26/26 tiêu chí đạt, sau 5 vòng sửa. Lúc nghiệm thu còn hai việc chưa ai thử vì cần tài khoản của chủ dự án: thêm URL vào giao diện Claude (thuộc AC-18) và mở Claude Desktop (thuộc AC-26). Việc đầu chủ dự án đã làm ngày 26/12 trên Claude web (mục 8); Claude Desktop vẫn chưa ai thử.
- Sau nghiệm thu, lần thử bằng Claude thật dẫn tới vòng sửa 6 với một tiêu chí mới, AC-27 (dòng nhắc bản chưa rõ hạn khi tìm theo khoảng hạn): đạt, nâng tổng số lên 27/27. Chi tiết ở mục 7.
- Ngày 26/12 MCP server được thử qua tunnel cố định trên tên miền của chủ dự án: Tester chấm đạt mọi mục, và chủ dự án thêm URL vào Claude web, 25 lượt gọi công cụ đều thành công (16 `searchScholarships`, 9 `getScholarship`). Lần thử cũng lộ vài chỗ chưa tốt và còn phần chưa thử: mục 8.
- Review toàn bộ diff tìm ra 1 lỗi blocking mà test không bắt được (thẻ báo còn hạn cho bậc học đã hết hạn). Lỗi đã sửa ở vòng 5; lượt đọc lại không còn lỗi blocking.
- Cách xếp hạng mặc định là `tfidf`. `embed` không đạt quy tắc ở spec 4.6.

| Vòng sửa | Sửa gì |
|---|---|
| 1 | Tên chung của nhiều học bổng trả thẳng một bản; tên nước tiếng Việt không nhận ra bị báo "0 học bổng"; ghi chú nói quá |
| 2 | Tên chỉ là ngành ("học bổng y khoa") hoặc kèm sai nước ra thẳng một học bổng |
| 3 | Tên viết tắt ngắn ("SI", "nus") và tên kèm nước gõ không dấu không tìm thấy |
| 4 | Chữ chỉ bậc học thu cả nhóm thành một bản ("học bổng thạc sĩ DAAD"); chữ chung gõ không dấu không tìm thấy |
| 5 | Sau review: thẻ báo còn hạn cho bậc đã hết hạn; chữ viết tắt chỉ trùng chữ cái đầu; bậc trong tên khác bậc của học bổng; dòng dữ liệu hỏng; lọc liên hệ trong tên |
| 6 | Sau khi thử bằng Claude thật: tìm theo khoảng hạn bỏ bản chưa rõ hạn mà không nhắc. Nay ghi chú nêu số bản đó, cách xem và khi nào nên dừng |

## 1. Tiêu chí và bằng chứng

"Thật": server chạy bằng `.env.mcp` trên Postgres của chatbot (cổng 5433), gọi bằng MCP client. "Test": test nghiệm thu với Postgres tạm (cổng 5434). Tester kiểm chứng lần cuối ở `de2d8fb4`; phần tunnel thử ở `774e06fc`, từ đó `http_server.py`, `quota.py`, `limits.py` không đổi.

| Mã | Kết quả | Bằng chứng |
|---|---|---|
| AC-1 | đạt | Thật, stdio: đủ 3 công cụ, đều `readOnlyHint = true`; stdout chỉ có thông điệp MCP (test) |
| AC-2 | đạt | 128 tổ hợp lọc khớp phép đếm độc lập trên dữ liệu gốc; `UK`, `Anh`, `United Kingdom` đều ra 154 bản (36 đúng nước) |
| AC-3 | đạt | 369 bản đang bật = 195 open, 106 unknown, 58 closed, 10 reopening; tìm không lọc ra 301 = 195 + 106; 13 bản tắt không xem được; hạn đúng hôm nay vẫn mở (test) |
| AC-4 | đạt | Test; đối chiếu `unknownCriteria` với cột gốc trên dữ liệu thật |
| AC-5 | đạt | 369/369 tên đầy đủ ra đúng bản ở 4 kiểu gõ; tên chung ra `candidates`; Fulbright, MEXT báo không tìm thấy; 10.423 cụm lấy từ tiêu đề: 0 ra nhầm bản |
| AC-6 | đạt | 369 bản × 4 hồ sơ: cột trống luôn là `unknown`, 0 sai |
| AC-7 | đạt | 213 ca chung với backend, file chuẩn sinh từ code backend bằng Node; test xanh |
| AC-8 | đạt | 369 bản: link nguồn, ngày cập nhật khớp gốc; `deadline = null` luôn kèm câu nói rõ |
| AC-9 | đạt | Test hợp đồng; `git diff 595dfdcb -- contracts/` trống |
| AC-10 | đạt | Test; 10 hồ sơ chạy lại qua công cụ thật ra đúng top 5 đã khóa (10/10) |
| AC-11 | đạt | Test; thật: điểm giảm dần, không bản nào có `fail`, không quá 3 lý do (thực tế thấy tối đa 1) |
| AC-12 | đạt | Test; thật: 265 đến 301 ứng viên vẫn `rankedBy = score` |
| AC-13 | đạt | Tắt `ai/` giữa phiên: lượt sau trả trong 0,2 giây, `rankedBy = deadline`, có lời báo |
| AC-14 | đạt | `/health` báo false rồi true; chưa sẵn sàng thì `/v1/rank` trả 503; đúng revision `614241f6`; chạy pytest với `HF_HOME` trống không tải gì |
| AC-15 | đạt | MacBook M2 8 GB, 25/12/2026, 2 lô × 200 mục: maximum resident set size 929 MiB, peak memory footprint 1,15 GiB. Không nạp bge-m3 |
| AC-16 | đạt | Trang có 125 dòng cho 10 hồ sơ (9 đến 16 dòng mỗi hồ sơ), chưa ô nào chọn sẵn, không có tên phương án, xuất được file |
| AC-17 | đạt | Tester tự tính lại 40 ô, khớp `report.py`; mặc định `tfidf` đúng quy tắc. Nhãn do AI gán (mục 2) |
| AC-18 | đạt | Cả 3 công cụ qua HTTP cục bộ và qua quick tunnel, không khóa (tunnel mở 93 giây rồi tắt). Sau nghiệm thu, ngày 26/12 (mục 8): cả 3 công cụ qua tunnel cố định bằng MCP client; chủ dự án thêm URL vào Claude web, 25 lượt gọi `searchScholarships` và `getScholarship` đều thành công. Chưa thử: `recommendScholarships` gọi từ Claude web |
| AC-19 | đạt | Cổng 8010 và 8001 chỉ nghe 127.0.0.1; qua tunnel `/`, `/health`, `/v1/rank`, `/docs` đều 404; tắt tunnel thì URL trả 530 |
| AC-20 | đạt | Ghi, xóa, truncate, drop, tạo bảng đều bị Postgres từ chối (thử trên 5434); trên 5433 role chỉ SELECT được `v2.scholarships`; thiếu `MCP_DATABASE_URL` thì dừng với mã 1 |
| AC-21 | đạt | Đúng 30 lượt / IP và 120 lượt / phút thì bị chặn, đợi 57 giây gọi lại được; body 70.000 byte trả 413; batch trả 400 |
| AC-22 | đạt | 40 lượt cùng lúc từ 160.79.104.10: 24 chạy, 16 nhận "thử lại sau", không bị chặn theo IP; test đo không quá 4 lượt chạy cùng lúc |
| AC-23 | đạt | Giá trị đánh dấu gửi qua tunnel và 38 lượt sai ở vòng cuối: 0 lần xuất hiện trong log của MCP, `ai/` và cloudflared |
| AC-24 | đạt | Test chèn lệnh ở tiêu đề, tóm tắt, điều kiện, ghi chú hạn; `dataNotice` có mặt ở cả ba công cụ |
| AC-25 | đạt | `chatbot/`: ruff sạch, 2525 test đạt, 87 bỏ qua (test cũ cần `DATABASE_URL`); `ai/`: ruff sạch, 104 đạt; không đổi gì ngoài `chatbot/`, `ai/`, `docs/build/mcpServer/` |
| AC-26 | đạt | README có ba cách nối, cách bật / tắt và đường đi của dữ liệu; lệnh stdio chạy được. Chưa thử: mở Claude Desktop |
| AC-27 | đạt | Thêm ở vòng sửa 6, bằng chứng ở mục 7. Thật: thạc sĩ ở Đức, hạn tới 30/04/2027 ra 103 bản, ghi chú nêu 6 bản ghi đúng nước và 11 bản khu vực chưa rõ hạn; quét 140 tổ hợp lọc, số trong ghi chú đều khớp phép đếm đối chiếu |

## 2. precision@5

10 hồ sơ giả, 125 dòng nhãn (68 phù hợp, 57 không). Cấu hình bốn phương án khóa ở commit `9d258984`, trước khi có nhãn.

| Hồ sơ | mock | tfidf | embed | Phương án 0 (luật backend) |
|---|---|---|---|---|
| p01 data science, thạc sĩ | 0,8 | 0,8 | 0,8 | 0,6 |
| p02 public health, Anh | 0,8 | 0,6 | 0,8 | 0,8 |
| p03 computer science, Nhật | 0,6 | 0,6 | 0,6 | 0,8 |
| p04 mechanical engineering, Đức | 0,2 | 0,2 | 0,4 | 0,0 |
| p05 economics, tiến sĩ | 0,4 | 0,4 | 0,0 | 0,8 |
| p06 business administration, Úc | 0,8 | 0,8 | 0,8 | 1,0 |
| p07 international law, Pháp | 0,4 | 0,8 | 0,8 | 0,4 |
| p08 environmental science, Hà Lan | 0,2 | 0,6 | 1,0 | 1,0 |
| p09 biotechnology, Hàn Quốc | 0,6 | 0,6 | 0,6 | 0,8 |
| p10 education, thạc sĩ | 0,8 | 0,8 | 0,4 | 0,4 |
| **Trung bình** | **0,56** | **0,62** | **0,62** | **0,66** |

- Quy tắc: `embed` thành mặc định khi trung bình hơn phương án 0 ít nhất 0,1 và không hồ sơ nào kém quá 0,2. Thực tế `embed` kém 0,04 về trung bình và kém 0,8 ở p05, nên mặc định là `tfidf`.
- Nhãn do AI (Claude) gán, chủ dự án chấp nhận dùng nguyên bản, chưa soát từng dòng. Khoảng 19 dòng là ngành gần chứ không trùng. Đổi một nhãn thì trung bình đổi 0,02.
- Quy tắc "Erasmus Mundus ghi Europe là đúng nước" ảnh hưởng lớn: bỏ quy tắc này thì `tfidf` còn 0,40, `embed` 0,32, phương án 0 vẫn 0,66. Mặc định không đổi.
- Chỉ 31/284 học bổng trong ảnh chụp có tóm tắt, không bản nào có ngành, nên cả bốn phương án gần như chỉ chấm tiêu đề. Bảng này dùng để chọn mặc định, không phải thước đo chất lượng ngoài thực tế.

## 3. Cách nối vào Claude

Chi tiết ở `chatbot/README.md`, mục "MCP server". Thay `/duong/dan/…` bằng đường dẫn trên máy:

```bash
# Claude Code
claude mcp add scholarsgo -- uv run --directory /duong/dan/chatbot --env-file .env.mcp python -m chatbot.cli mcp

# Dịch vụ xếp hạng cho công cụ gợi ý (để chạy ở một cửa sổ riêng)
cd /duong/dan/ai && uv run --no-sync --env-file ../chatbot/.env.mcp uvicorn app.main:create_app_from_env --factory --host 127.0.0.1 --port 8001
```

Claude Desktop: Settings → Developer → Edit Config, thêm khối dưới rồi mở lại app.

```json
{ "mcpServers": { "scholarsgo": {
  "command": "/duong/dan/uv",
  "args": ["run", "--directory", "/duong/dan/chatbot", "--env-file", ".env.mcp", "python", "-m", "chatbot.cli", "mcp"]
} } }
```

Qua URL (Claude trên web, điện thoại), chạy trong `chatbot/`, mỗi lệnh một cửa sổ:

```bash
uv run --env-file .env.mcp python -m chatbot.cli mcp --http --port 8010
cloudflared tunnel --url http://127.0.0.1:8010 --http-host-header 127.0.0.1:8010
```

Lấy địa chỉ `https://….trycloudflare.com` mà `cloudflared` in ra, thêm `/mcp` vào cuối, rồi dán vào Claude: Settings → Connectors → Add custom connector, không cần đăng nhập.

- Không bật `ai/` thì công cụ gợi ý vẫn trả lời, xếp theo hạn nộp và nói rõ như vậy.
- URL không có khóa và đổi sau mỗi lần bật: ai có địa chỉ cũng gọi được (chỉ đọc học bổng). Dùng xong thì Ctrl+C ở cả hai cửa sổ và gỡ connector.
- Dữ liệu người dùng đi qua Claude (Anthropic) và Cloudflare trước khi tới máy này. Server không lưu, log không ghi tham số hay IP.
- Role `mcp_reader` có 5 kết nối, mỗi tiến trình MCP dùng tới 4: chạy cùng lúc Claude Desktop, Claude Code và bản HTTP thì lúc đông có lượt báo "thử lại sau".
- Có tên miền riêng trên Cloudflare thì dựng được tunnel cố định, địa chỉ không đổi giữa các lần bật: cách dựng và kết quả thử ở mục 8.

## 4. Lỗi minor còn lại

Không lỗi nào dưới đây chặn nghiệm thu. Mục có chữ "dữ liệu thật" là gặp được với dữ liệu hiện tại.

**Hạn nộp trên thẻ**

1. Gates Cambridge (dữ liệu thật): thẻ báo "còn nhận hồ sơ; hạn 06/01/2027" mà không có LƯU Ý, trong khi phạm vi của mốc ghi "một số khóa đã đóng ngày 08/12/2026". LƯU Ý chỉ bật khi có từ hai mốc. Sửa ở dữ liệu là đủ (`viecChoNhom.md`).
2. RTP Úc (dữ liệu thật): hai mốc chỉ là của khoa Y, Đại học Melbourne, nhưng thẻ hiện 31/01/2027 như hạn chung.
3. 5 bản chưa mở nhận đơn vẫn ghi "còn nhận hồ sơ" (dữ liệu thật): Nitori (mở từ 17/02/2027), IMARC, IMAgein, ARURCOHE, Sophia New Student. Ngày mở chỉ thấy ở `getScholarship`.
4. Hỏi "Emile Boutmy thạc sĩ" bằng tên mà không kèm hồ sơ: thẻ vẫn hiện 13/01/2027 với LƯU Ý chung, vì bậc nêu trong tên chưa được dùng cho thẻ.
5. Chưa bản thật nào mắc: phạm vi ghi "đại học và sau đại học" hoặc "ứng viên có bằng cử nhân" có thể bị đọc thiếu hoặc thừa bậc Đại học, làm thẻ ẩn nhầm hạn còn hiệu lực; hạn nộp vào trường riêng theo bậc chưa được xét.

**Tìm theo tên**

6. "tiến sỹ", "thạc sỹ", "nghiên cứu sinh" không được hiểu là bậc học (dữ liệu thật): "leeds tiến sỹ" ra thẳng học bổng thạc sĩ của Leeds, "NTU thạc sỹ" ra thẳng bản tiến sĩ.
7. "AIT" ra một lựa chọn là ARES kèm lời báo chưa chắc, trong khi học bổng do AIT cấp có tên AIT ở đơn vị cấp chứ không ở tiêu đề. "nus", "hkpfs" cũng thành một lựa chọn cần xác nhận, vì chỉ trùng chữ cái đầu.
8. Không tìm thấy dù có trong dữ liệu: "học bổng chính phủ Hungary / Thái Lan / Ba Lan / Đan Mạch / New Zealand" (gõ tên tiếng Anh thì ra), "ICDF", "SISGP", "học bổng Viện Thụy Điển", "Đề án 89 Úc", và tên kèm chữ không dấu ngoài tên ("han nop", "dieu kien").
9. "học bổng thạc sĩ KAIST" ra 2 trong 4 bản KAIST; "JAPAN STUDY SUPPORT Scholarships Nhật Bản" ra một lựa chọn sai (học bổng này đã đóng).
10. Ra thẳng dù chưa chắc: "play" (RE_PLAY), và 11 cụm trùng phần đầu tiêu đề như "jasso cho sinh viên". Ngành viết tiếng Anh ("computer science") ra một lựa chọn kèm lời báo chưa chắc thay vì "không tìm thấy".

**Dữ liệu và xếp hạng**

11. Quốc tịch và tuổi luôn là "chưa rõ" vì bản dữ liệu local thiếu cột; 87 bản không ghi bậc; `provider` của vài bản là mảnh câu.
12. `embed` xếp kém khi ngành viết tiếng Việt (mô tả công cụ đã yêu cầu Claude gửi tiếng Anh); lần chấm đầu của `embed` sát trần 5 giây, cần chạy lệnh làm nóng sau khi bật `ai/`.
13. `rank_snapshot.py` giữ một thẻ cho mỗi học bổng, mà câu về hạn giờ phụ thuộc bậc của hồ sơ. Chỉ ảnh hưởng khi dựng lại trang gán nhãn.

**Vận hành và an toàn**

14. Role `mcp_reader` còn quyền TEMP mặc định của Postgres (tạo được bảng tạm nếu có mật khẩu của role).
15. Giới hạn 5 kết nối của role: 2 tiến trình MCP cùng bị gọi dồn thì 13/72 lượt báo "thử lại", 3 tiến trình thì 42/108; gọi lại là được.
16. URL công khai không khóa: ai có địa chỉ cũng dùng hết được trần chung 120 lượt / phút; một máy có cả IPv4 và IPv6 được 60 lượt / phút; nhiều request gửi body nhỏ giọt có thể chiếm chỗ vài giây (mới là nghi ngờ, chưa thử).
17. Client đời cũ ngắt giữa chừng thì lượt gọi chạy nốt tối đa 15 giây; kết nối gửi header dở dang không có hạn giờ; câu SQL chỉ có hạn giờ ở phía Postgres.
18. Nếu mọi dòng dữ liệu đều hỏng thì công cụ báo "không có học bổng" thay vì báo lỗi; hỏng một phần thì tổng số thiếu mà không có ghi chú. Hiện không dòng nào hỏng.
19. Bộ lọc tên có thể sửa nhầm tiêu đề kiểu "Booking.com …" hoặc mở đầu bằng "Học bổng:". Hiện 0 bản bị ảnh hưởng.
20. `id` chứa ký tự NUL báo "chưa đọc được dữ liệu" thay vì đầu vào sai; tìm theo tên với 200 ký tự cố ý mất tới 0,63 giây CPU.
21. Test nghiệm thu tính "hôm nay" một lần lúc bắt đầu: lượt chạy đi qua 0 giờ thì một test đỏ giả.

**Dòng nhắc bản chưa rõ hạn (vòng sửa 6)**

22. Gọi lại không kèm khoảng hạn không phải lúc nào cũng thấy bản chưa rõ hạn (dữ liệu thật), vì bản có hạn xếp trước và mỗi lượt trả tối đa 10 bản. Số bản ghi đúng nước thấy được khi gọi lại với `limit = 10`: thạc sĩ ở Đức 6/6, ở Mỹ 3/3, ở Hàn 9/12, ở Nhật 5/28, ở Anh 0/13; mọi bậc ở Nhật 0/29, ở Anh 0/14; không hỏi nước 0/106. Dòng nhắc báo trước điều này và dặn Claude nói thẳng với người dùng. Muốn hết thì cần cách liệt kê riêng (mục 5, điểm 9). Ở lượt thử đòi kể tên các bản chưa rõ hạn ở Anh, Claude dừng mà không gọi lại lần nào (mục 7).
23. Bản còn mở có mốc hạn nằm ngoài khoảng được hỏi và còn một đợt chưa công bố ngày thì vắng mặt mà không được đếm, vì dòng nhắc chỉ đếm `state = "unknown"` (dữ liệu thật: Eiffel, mốc 06/01/2027; British Council Women in STEM, mốc 30/04/2027).
24. `recommend.py` còn ghi cứng số 10 thay vì dùng `MAX_LIMIT` như `inputs.py` và `search.py`. Chú thích của `_undated_note` trong `search.py` ghi Claude "kết luận là không có", điều chưa lượt thử nào cho thấy.

**Qua URL công khai (mục 8)**

25. Request có header `Origin` không phải loopback bị trả 403, kể cả khi `Origin` là chính địa chỉ công khai: server nghe ở loopback nên SDK tự bật kiểm tra này (`http_server.py`, hàm `build_app`). Claude web không bị chặn; client có gửi `Origin`, thường là client chạy trong trang web, thì bị chặn.

## 5. Điều cần chủ dự án quyết định

1. **Thử trong Claude:** ngày 26/12 đã thử bằng Claude Code thật qua stdio và HTTP nội bộ (mục 7), và chủ dự án đã thêm URL vào Claude web, gọi được hai trong ba công cụ (mục 8). Còn chưa ai thử: `recommendScholarships` gọi từ Claude web, và mở Claude Desktop.
2. **Push và PR:** MCP server đã vào `dev` qua PR #117 ngày 26/12. Nhánh `fix/mcpDeadlineNote` (vòng sửa 6 và mục 8) đã push ngày 26/12 nhưng chưa mở PR: cần quyết có mở PR vào `dev` hay không. Lúc push, `dev` đã có thêm 2 commit sau điểm tách nhánh; gộp thử không xung đột. Nhánh `feat/mcpServer` không push: nội dung nghiệm thu của nó đã vào `dev`, còn bản chép hai commit của vòng sửa 6 chỉ nằm trên máy chạy demo.
3. **Dữ liệu rồi đo lại:** bổ sung tóm tắt và ngành cho học bổng, sau đó chụp lại và đo lại bốn cách xếp hạng (đã thống nhất làm sau). Các việc khác cho nhóm nằm ở `viecChoNhom.md`.
4. **Nhãn precision@5:** nhãn do AI gán. Cần quyết có soát lại trước khi dùng số đo cho việc khác ngoài chọn mặc định hay không.
5. **Luật backend (phương án 0):** đang cao nhất (0,66) nhưng quy tắc chỉ cho chọn giữa `embed` và `tfidf`. Đề nghị giữ `tfidf` và xét lại sau khi đo lại.
6. **Role `mcp_reader`:** để nguyên quyền TEMP và giới hạn 5 kết nối, hay nâng giới hạn nếu muốn chạy nhiều bản cùng lúc.
7. **Lỗi minor:** có mở việc sửa tiếp không. Đáng làm trước: mục 6 ("tiến sỹ"), mục 4 (bậc trong tên), mục 3 (ngày mở nhận đơn).
8. **Phép kiểm hạn theo bậc của Tester:** ba script nằm ở thư mục tạm của phiên Tester, mất khi máy khởi động lại. Cần quyết có giữ lại để dò dữ liệu sau lần nạp tới hay không.
9. **Xem riêng bản chưa rõ hạn:** có thêm cho `searchScholarships` một cách chỉ liệt kê bản chưa rõ hạn hay không. Hiện Claude nêu được số bản. Với nước có nhiều bản có hạn (Anh, Nhật) thì một lượt tìm không lấy được tên; dò nhiều lượt thì được (với câu nhắc đầu, Claude gọi 15 lượt và kể đúng 12 tên ở Anh), nhưng câu nhắc hiện tại dặn Claude dừng nên người dùng không nhận được tên nào (mục 7). Việc này đổi giao diện công cụ nên cần duyệt.
10. **Tunnel cố định:** địa chỉ không đổi giữa các lần bật và không có khóa (mục 8). Cần quyết giữ cách dùng theo giả định 7 của spec (chỉ bật lúc kiểm chứng hoặc demo), hay thêm xác thực nếu muốn bật lâu hơn.

## 6. Kiểm tra cuối của Planner

Chạy trên code của commit `1dd1bc65`; các commit sau đó chỉ đổi tài liệu.

- `chatbot/`: `ruff check`, `ruff format --check` sạch; pytest 2525 đạt, 87 bỏ qua (chạy tách: 2234 ngoài nghiệm thu, 291 nghiệm thu).
- `ai/`: ruff sạch; pytest 104 đạt, 0 bỏ qua (chạy với `--no-sync` để giữ nhóm tùy chọn `embed`).
- `git diff 53dac1f7 -- chatbot/tests/acceptance ai/tests/acceptance` trống; `contracts/`, `backend/`, `frontend/` không đổi so với `595dfdcb`.
- Server thật qua stdio và HTTP cục bộ: cả ba công cụ trả lời; chỉ nghe 127.0.0.1; `/`, `/health`, `/docs`, `/v1/rank`, `/mcp/` trả 404; 33 thẻ đã xem đều có link nguồn, hạn và ngày cập nhật; log không có chữ người dùng nhập.
- Quét 369 học bổng thật qua bước dựng thẻ với 4 lựa chọn bậc: 0 lỗi; 301 thẻ đang mở, 15 thẻ mang LƯU Ý về mốc hạn.

## 7. Vòng sửa 6: dòng nhắc bản chưa rõ hạn (26/12/2026)

Nhánh `fix/mcpDeadlineNote`, tách từ `dev` ở `7d3d92c9`.

**Vì sao.** Ngày 26/12 Tester thử MCP server bằng Claude Code thật, qua stdio và HTTP nội bộ: 8 câu hỏi, 35 lượt gọi công cụ, không lượt nào lỗi. Lần thử lộ ra một chỗ hở. Hỏi "khoa học máy tính, thạc sĩ ở Đức, hạn tới hết 4/2027" thì Claude gọi `searchScholarships` kèm khoảng hạn; bản chưa rõ hạn không có mốc hạn nên bị loại mà kết quả không nhắc gì, và Claude trả lời như thể ở Đức không còn học bổng nào khác. Công cụ tìm kiếm trả ra 301 bản (195 còn hạn, 106 chưa rõ hạn), nên hơn một phần ba số bản có thể bị để ngoài như vậy.

**Sửa gì** (spec 4.3, 4.7, AC-27). Khi có `deadlineFrom` hoặc `deadlineTo`, `notes` có thêm một dòng nêu số bản chưa rõ hạn bị để ngoài danh sách (có hỏi nước thì tách bản ghi đúng nước và bản chỉ ghi khu vực), cách xem và khi nào nên dừng. `total`, `items` và thứ tự xếp không đổi; không lọc theo hạn thì không có dòng này. Với câu hỏi trên, dòng đó là:

> Còn 6 bản ghi đúng nước, 11 bản chỉ ghi khu vực hoặc quốc tế không nằm trong danh sách này vì chưa rõ hạn. Chúng không trái điều kiện nào khác, nhưng có thể không ghi bậc hoặc điểm tối thiểu: đừng nói là đủ điều kiện. Muốn xem thì gọi lại với limit = 10, không kèm deadlineFrom, deadlineTo. Bản có hạn xếp trước nên có thể không thấy đủ: chỉ gọi thêm khi còn thu hẹp được (thêm nước, rồi thêm bậc), không thì nói thẳng với người dùng là còn bản công cụ chưa hiện được.

| Commit | Vai | Nội dung |
|---|---|---|
| `2529af98` | Planner | Spec: mục 4.3, 4.7 và AC-27 |
| `4ee7599a` | Tester | 7 test nghiệm thu, viết trước khi sửa code: 5 đỏ vì thiếu dòng nhắc, 2 test canh giữ xanh sẵn |
| `f3fd5039` | Builder | Dòng nhắc và 12 test đơn vị |
| `e38c5157` | Builder | Đổi câu nhắc sau review, hằng `MAX_LIMIT`, thêm 1 test đơn vị |

Reviewer đọc diff của `f3fd5039`: không lỗi blocking, phần đếm đúng AC-27. Câu nhắc đầu có ba chỗ yếu, đã sửa ở `e38c5157`: không nhắc `limit` (mặc định 5 chỉ thấy 2 trong 6 bản của Đức), không nói khi nào nên dừng, và gọi các bản này là "khớp các điều kiện khác" trong khi phần lớn không ghi GPA hay IELTS tối thiểu.

**Bằng chứng**

- Test: AC-27 7/7; cả bộ nghiệm thu 298 đạt, 0 bỏ qua; test nghiệm thu không đổi từ `4ee7599a`. Tester thử 30 cách làm sai, test bắt được cả 30.
- Dữ liệu thật, MCP client qua stdio (ở `f3fd5039` thêm cả HTTP nội bộ):

| Câu hỏi | `total` | Dòng nhắc | Gọi lại với `limit = 10` |
|---|---|---|---|
| Thạc sĩ ở Đức, hạn tới 30/04/2027 | 103, như trước khi sửa | 6 bản ghi đúng nước, 11 bản khu vực | thấy 6/6 (`limit` mặc định: 2/6) |
| Thạc sĩ ở Anh, hạn tới 31/03/2027 | 114 | 13 và 11 | thấy 0/13 |
| Không hỏi nước, hạn tới 30/04/2027 | 183 | 106 học bổng | thấy 0/106 |

- Quét 140 tổ hợp lọc: 130 có dòng nhắc và số nào cũng khớp phép đếm đối chiếu của Tester; 10 tổ hợp còn lại đúng là không có bản nào để nhắc. `items` rỗng (hạn từ năm 2030) vẫn có dòng nhắc. `total`, `items`, thứ tự và các ghi chú khác y hệt bản trước khi sửa (Builder so 18 lượt gọi, Tester so 5 lượt). Log của MCP và `ai/` không có tham số.
- Claude thật (Sonnet, `claude -p` với cấu hình MCP tạm, mỗi câu một lần):

| Câu | Câu nhắc đầu (`f3fd5039`) | Câu nhắc cuối (`e38c5157`) |
|---|---|---|
| Khoa học máy tính, thạc sĩ ở Đức, hạn tới hết 4/2027 | 7 lượt gọi. Đọc dòng nhắc, gọi lại, nêu 9 bản ghi đúng nước Đức, trong đó 6 bản chưa rõ hạn | 8 lượt gọi. Gọi lại, thấy đủ 6 bản, nêu "6 bản chưa rõ hạn" |
| Thạc sĩ ở Anh, hạn nộp tới hết tháng 3/2027 | 9 lượt gọi. Nêu đúng 13 bản chưa rõ hạn | 9 lượt gọi. Như cũ |
| Câu trên, thêm "kể tên các học bổng chưa rõ hạn" | 15 lượt gọi, 46 giây. Dò ra đủ 13 bản (6 bản từ một lượt tìm bậc tiến sĩ, 7 bản từ ba lượt `recommendScholarships` cùng nước) và kể đúng 12 tên, bỏ 1 bản bậc đại học | 8 lượt gọi, 33 giây. Cả 4 lượt tìm đều kèm khoảng hạn, không gọi lại lần nào; Claude đọc câu nhắc rồi nói thẳng là chưa kể tên được. Người dùng không nhận được tên nào |

  Ở cả ba câu, Claude không nói ai đủ điều kiện với các bản chưa rõ hạn và không coi các bản đó là chắc còn kịp; link, số tiền và ngày đều có trong kết quả công cụ. Ở `f3fd5039` còn một câu không hỏi nước (tiến sĩ, hạn trong tháng 2/2027): 2 lượt gọi, Claude nêu còn 60 học bổng chưa rõ hạn nộp.

  Trong 6 lượt Reviewer mở lại, Claude tự đặt `limit = 10` ở cả 21 lượt tìm, với câu nhắc đầu lẫn câu nhắc cuối, nên chưa có bằng chứng lời nhắc `limit` làm đổi cách gọi. Lời nhắc vẫn được giữ vì mặc định là 5.

**Đánh đổi của câu nhắc cuối.** Ít lượt gọi hơn và nói thật, nhưng ở câu đòi kể tên, người dùng nhận được 0 tên thay vì 12. Ở câu đó Claude cũng không gọi lại lần nào. Với Anh thì gọi lại vẫn thấy 0/13; nếu Claude làm vậy với Đức, Mỹ hay Hàn thì sẽ bỏ lỡ các bản mà một lượt gọi là thấy. Reviewer đề nghị thêm "ít nhất một lần rồi mới kết luận" vào lời dặn gọi lại; chưa làm, vì nếu có cách liệt kê riêng (mục 5, điểm 9) thì câu nhắc phải đổi theo.

**Chưa thử.** Mỗi câu chỉ hỏi Claude một lần, nên khác biệt giữa hai cột, kể cả khác biệt lớn (15 và 8 lượt gọi, 12 và 0 tên), có thể do ngẫu nhiên. Chưa hỏi Claude với nước mà gọi lại chỉ thấy được một phần (Hàn 9/12, Nhật 5/28). Giới hạn còn lại ở mục 4, điểm 22 đến 24.

**Kiểm tra cuối của Planner** (ở `e38c5157`, chạy tuần tự)

- `chatbot/`: `ruff check`, `ruff format --check` sạch; pytest 2588 đạt, 88 bỏ qua, gồm 298 test nghiệm thu (chạy riêng bộ nghiệm thu: 298 đạt, 0 bỏ qua).
- `ai/`: ruff sạch; pytest 104 đạt.
- Harness: 24/24 test của hook; `ciConventions.mjs` so với `upstream/dev` không có vi phạm mới.
- `git diff 4ee7599a..e38c5157 -- chatbot/tests/acceptance ai/tests/acceptance` trống. So với `dev`, nhánh chỉ đổi file trong `chatbot/` và `docs/build/mcpServer/`.
- Hai commit code được chép sang nhánh `feat/mcpServer` trên máy chạy demo (`3819bf37`, `cc00be1a`; bản chép chỉ nằm trên máy đó). Ở đó: ruff sạch, pytest 2538 đạt, 87 bỏ qua; gọi server qua stdio thì cả ba công cụ trả lời, dòng nhắc ra đúng ba con số ở bảng trên, log không có tham số.

## 8. Thử qua tunnel cố định (26/12/2026)

Chủ dự án có tên miền riêng trên Cloudflare và yêu cầu dựng tunnel cố định cho MCP server, để địa chỉ công khai không đổi sau mỗi lần bật như quick tunnel. Lần thử này không đổi code. Server chạy từ bản chép trên nhánh `feat/mcpServer` của máy chạy demo (mục 7): code trong `chatbot/chatbot/mcp/` và `ai/app/` giống `e38c5157`, chỉ khác một chú thích về đường dẫn. Tên miền, mã tunnel và file cấu hình của `cloudflared` nằm ngoài repo.

**Cách dựng.** Chủ dự án tự đăng nhập Cloudflare trong trình duyệt ở lệnh đầu; Planner chạy các lệnh còn lại.

```bash
cloudflared tunnel login
cloudflared tunnel create <tên tunnel>
cloudflared tunnel route dns <tên tunnel> <tên miền con>
# viết file cấu hình của cloudflared (hai luật, xem bên dưới) rồi kiểm
cloudflared tunnel ingress validate
cloudflared tunnel --no-autoupdate run <tên tunnel>
```

- File cấu hình chỉ có hai luật: tên miền con trỏ về cổng 8010 trên loopback, kèm `httpHostHeader` như ở lệnh quick tunnel của mục 3; luật cuối là `http_status:404`.
- `ai/` (`RANK_MODEL=tfidf`) và MCP server bật bằng lệnh ở mục 3, với môi trường tối thiểu để biến môi trường của phiên làm việc không theo vào tiến trình mở ra ngoài.
- Chứng chỉ HTTPS của tên miền có sẵn khi tunnel lên, không gặp lỗi SSL.

**Tester chấm.** MCP client của SDK gọi qua địa chỉ công khai, từ 19:58 đến 20:17. Hồ sơ giả: computer science, thạc sĩ ở Đức, GPA 8,5/10, IELTS 6,5, hạn từ 01/01/2027 tới 30/06/2027.

| Mục | Kết quả | Bằng chứng |
|---|---|---|
| Liệt kê công cụ | đạt | Đúng 3 công cụ, cả ba `readOnlyHint = true`, giống nhau ở 12 phiên |
| `searchScholarships`, mốc đối chiếu | đạt | Thạc sĩ ở Đức, hạn tới 30/04/2027: `total` 103, dòng nhắc nêu 6 bản ghi đúng nước và 11 bản khu vực, khớp mục 7 |
| `searchScholarships`, đủ hồ sơ | đạt | `total` 97; 10 thẻ đều còn mở, hạn trong khoảng hỏi, không bản nào đòi cao hơn hồ sơ. Không thẻ nào ghi đúng nước Đức, ghi chú có nói rõ |
| `getScholarship` theo id | đạt | Hai bản. Bản thứ nhất: bậc và IELTS đạt; GPA, quốc tịch, tuổi chưa rõ. Bản thứ hai có đủ ba nhãn: bậc và GPA đạt, IELTS thiếu, quốc tịch và tuổi chưa rõ |
| `getScholarship` theo tên đầy đủ | đạt | Ra đúng bản đó; bản không có hạn thì có câu nói rõ là chưa rõ |
| `recommendScholarships` | đạt | `rankedBy = score`, 10 bản, không bản nào có tiêu chí thiếu, nhiều nhất 1 lý do mỗi bản |
| Mọi kết quả | đạt | Đủ link nguồn, hạn nộp hoặc câu nói rõ, ngày cập nhật dữ liệu, `dataNotice` |
| Tunnel và HTTP nội bộ cho cùng dữ liệu | đạt | 30/30 phép so giống hệt từng ký tự, giữa các lần gọi và giữa hai đường |
| Đường ngoài `/mcp` | đạt | GET `/`, `/health`, `/docs`, `/v1/rank` và POST `/v1/rank` đều 404; `/mcp/`, `/openapi.json`, `/metrics` và ba đường `/.well-known/oauth-…` cũng 404; GET `/mcp` trả 405 |
| Cổng chỉ nghe loopback | đạt | Cổng của `ai/`, MCP server, Postgres và cổng số đo của `cloudflared`: nối từ địa chỉ mạng nội bộ của máy không được, nối từ loopback thì được |
| Log không ghi điều người dùng gửi | đạt | Gọi cả ba công cụ với giá trị đánh dấu, thêm hai lượt cố ý sai: 0 lần xuất hiện trong log của MCP, `ai/` và `cloudflared` |
| Tunnel | đạt | 4 kết nối, không rớt và không nối lại lần nào trong lúc thử, 0 lỗi request |

Thời gian từng lượt, tính bằng mili giây, đo ba lần từ chính máy chạy server sau khi WARP tắt:

| Lượt | Qua tunnel | HTTP nội bộ |
|---|---|---|
| Mở phiên, kiểu mặc định của SDK | 638 / 585 / 240 | 2 / 2 / 2 |
| Mở phiên, kiểu `initialize` | 1564 / 523 / 468 | 3 / 5 / 3 |
| Liệt kê công cụ, phiên mặc định | 648 / 620 / 1853 | 1 / 2 / 1 |
| Liệt kê công cụ, phiên `initialize` | 846 / 1096 / 1283 | 3 / 3 / 3 |
| Tìm, mốc đối chiếu | 222 / 357 / 201 | 76 / 57 / 98 |
| Tìm, đủ hồ sơ | 1137 / 230 / 232 | 63 / 111 / 76 |
| Chi tiết theo id, bản thứ nhất | 159 / 176 / 153 | 40 / 48 / 51 |
| Chi tiết theo id, bản thứ hai | 153 / 343 / 457 | 39 / 56 / 49 |
| Chi tiết theo tên | 563 / 1464 / 193 | 95 / 125 / 93 |
| Gợi ý | 667 / 367 / 315 | 171 / 210 / 209 |

Bảng này không dùng để đoán tốc độ Claude sẽ thấy: nó đo từ máy chạy server, đi ra Cloudflare rồi quay lại (xem điểm 4 bên dưới).

**Chủ dự án thử trong Claude web.** Chủ dự án thêm địa chỉ công khai vào Claude web và dùng thử. Log của server ghi 25 lượt gọi công cụ trong 15 giây, đi thành ba đợt 7, 9 và 9 lượt: 16 lượt `searchScholarships` và 9 lượt `getScholarship`, tất cả `code=ok`, không có cảnh báo hay lỗi. Server xử lý mỗi lượt từ 21 đến 839 mili giây, trung vị 58. Log không ghi ai gọi hay hỏi gì; chủ dự án xác nhận 25 lượt này là của mình.

**Phần chưa tốt**

1. **WARP làm client trên chính máy này gọi hỏng.** Lúc bắt đầu thử, máy chạy server đang bật Cloudflare WARP. Khi đó việc phân giải tên trên máy chập chờn (resolver trả SERVFAIL, "Upstream request timed out") và mở một kết nối mới mất 5,6 đến 7 giây với cả Google. Client của Tester mở phiên qua tên miền hỏng 2/2 lần với lỗi `httpx2.ConnectError: [Errno 8] nodename nor servname provided, or not known`, trong khi qua HTTP nội bộ thì được. Hai phiên khác lúc WARP còn bật thì nối được nhưng chậm: mở phiên mất 7,85 giây (Planner, 19:55) và 5,73 giây (Tester, 20:06). WARP tắt lúc 20:08; sau đó Tester đo lại 3 lần, cách nhau hơn một phút, đạt cả 3. Mới thấy một lần tắt, chưa bật lại để so, nên WARP mới là nguyên nhân nhiều khả năng chứ chưa chắc chắn. Tunnel không rớt khi WARP đổi trạng thái.
2. **Server từ chối `Origin` lạ.** Request có header `Origin` không phải loopback nhận 403 "Invalid Origin header": thử với `https://claude.ai` và với chính địa chỉ công khai đều bị từ chối; không có `Origin` thì 200. Tài liệu connector của Anthropic kể việc kiểm `Origin` quá chặt là một nguyên nhân nối hỏng thường gặp, nhưng không nói Claude có gửi header này hay không. Thực tế Claude web không bị chặn: 25 lượt gọi ở trên đều qua. Client có gửi `Origin`, thường là client chạy trong trang web, thì bị chặn. Chưa sửa gì (mục 4, điểm 25).
3. **`http://` lúc thử không tự chuyển sang `https://`; nay có quy tắc chuyển hướng riêng cho tên miền con của MCP.** Trong lúc thử, request qua `http://` vẫn tới server (`/health` trả 404, GET `/mcp` trả 405), nên ai dán nhầm `http://` thì đoạn tới Cloudflare không mã hóa; lần kiểm lúc 20:50 vẫn vậy. Lúc 21:03 trợ lý AI của chủ dự án tạo trên Cloudflare một quy tắc chuyển hướng chỉ khớp tên miền con của MCP. Đo lại bằng curl lúc 21:11, không theo chuyển hướng: `http://` tới `/mcp` trả 308 với `Location` là đúng địa chỉ đó qua `https://`, ở cả GET lẫn POST (308 giữ nguyên phương thức); POST qua `https://` vẫn trả 200; trang chính và `www` qua `http://` vẫn trả 200, không bị quy tắc này chuyển hướng. Không bật "Always Use HTTPS" cho cả tên miền: theo kiểm tra của trợ lý đó, máy chủ web của trang chính tự chuyển `https://` về `http://` (301), bật lên sẽ thành vòng lặp và trang chính không mở được. Planner chưa kiểm lại được lý do này: với curl, trang chính trả một trang chờ xác minh (200, không có `Location`) ở cả `http://` lẫn `https://`, nên không thấy được trang phía sau. Quy tắc chuyển hướng cũng không che được lượt đầu: request gửi nhầm qua `http://` vẫn đi không mã hóa tới Cloudflare rồi mới nhận 308, nên địa chỉ dán vào Claude phải là `https://`.
4. **Đường từ máy này tới Cloudflare có lúc chậm.** Sau khi WARP tắt, 12/40 lần mở kết nối mới tới các địa chỉ Cloudflare của tên miền bị thêm 1 đến 2 giây, trong khi tới Google là 0/10. Vì vậy bảng thời gian có lượt vọt lên hơn 1 giây dù server chỉ mất 17 đến 198 mili giây. Theo tài liệu của Anthropic, Claude gọi từ hạ tầng của họ nên không đi qua đoạn mạng này; chưa đo được từ mạng khác.
5. **Địa chỉ cố định, không khóa.** Quick tunnel đổi địa chỉ mỗi lần bật; tunnel cố định thì không, và vẫn không có khóa: ai biết địa chỉ đều gọi được mỗi khi tunnel bật (chỉ đọc học bổng, trong các trần ở mục 4, điểm 16). Trong lúc thử có khoảng 13 request không phải của Tester hay Planner, đều nhận 404 hoặc 405, không lượt nào gọi công cụ. Theo trợ lý AI của chủ dự án, khoảng giờ (20:03 đến 20:14), loại đường (GET tới `/mcp` và `/health`, ứng với 405 và 404) và số lượng khớp với các lượt trợ lý đó tự kiểm từ trình duyệt và từ công cụ đọc web. Log không ghi IP nên không đối chiếu được từng request. Giả định 7 của spec vẫn giữ: tunnel chỉ bật lúc kiểm chứng hoặc demo (mục 5, điểm 10).

**Chưa thử.** `recommendScholarships` gọi từ Claude web (25 lượt gọi ở trên chỉ dùng hai công cụ kia); Claude Desktop; Claude trên điện thoại; tunnel sau khi máy ngủ rồi thức lại; nối từ một mạng khác. Cũng chưa ai xem lại câu trả lời của Claude web ở lượt thử trên: log chỉ ghi tên công cụ, kết quả và thời gian.

**Kiểm tra của Planner.** Trước khi giao Tester, Planner tự gọi cả ba công cụ bằng MCP client qua địa chỉ công khai: mốc đối chiếu ra 103 bản với dòng nhắc 6 và 11, gợi ý xếp theo điểm. Planner cũng tự thử lại và thấy khớp với Tester: đường ngoài `/mcp` trả 404, bốn cổng chỉ nghe loopback, `Origin` lạ bị 403, `http://` không chuyển hướng, log không chứa giá trị đã gửi, và Cloudflare không chặn theo tên client (thử 5 giá trị User-Agent). Hai dải địa chỉ mà tài liệu của Anthropic nêu cho connector đều nằm trong các dải `quota.py` coi là dùng chung. Không chạy lại bộ test vì code không đổi; số test ở mục 7.
