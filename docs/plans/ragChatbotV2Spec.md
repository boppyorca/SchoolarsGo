# Chatbot học bổng, phiên bản 2: SPEC

Trạng thái: **chờ chủ dự án duyệt** (soạn 23/12/2026). Nền: thiết kế gốc `ragChatbot.md`, kết quả bộ test 96 câu chạy một lần theo `eval/lockTest.json`.

Mục tiêu: sinh viên hỏi về học bổng, nhận câu trả lời **đúng và biết còn kịp nộp không**, rồi **làm được bước tiếp theo ngay tại đó**, kể cả khi laptop của nhóm tắt.

## 1. Hiện trạng (đã kiểm)

| Điều đã đo | Số | Nguồn |
|---|---|---|
| Bộ test 96 câu, dữ liệu v1 | Đạt 6/6 ngưỡng: độ đúng 89,1%, có nguồn 98,3%, hit@5 97,6% | `eval/results/check-testFinal.json` |
| Tốc độ trên laptop | Chữ đầu p50 1,5 giây, p95 2,9 giây | `testFinal` |
| Chi phí | 0,0002–0,0007 USD mỗi câu (chỉ 3 câu thử) | bảng `turn_metrics` |
| Test tự động | Express 482/482, FE 337/337, chatbot 864 qua, 1 bỏ qua | chạy trên máy 23/12 |
| Dữ liệu v2 | 215 học bổng còn mở (v1: 80), 84 có hạn nộp, 10 bài cẩm nang | `crawl/v2Build.json` |

**Đọc lại 21 câu bị gắn cờ trong bộ test** (điểm dưới tối đa, ý không có nguồn, hoặc lệch cờ từ chối). Một agent đọc cả 21 câu; mở lại 6 câu thì đều khớp.

| Nguyên nhân | Số câu | Ghi chú |
|---|---|---|
| Giám khảo hoặc đáp án chuẩn | 8 | Vd. hỏi hạn, trả đúng hạn, bị trừ vì thiếu bậc học |
| Bước viết câu trả lời | 6 | 2 câu bỏ sót hạn sớm hơn của trường, 1 câu không kết luận được còn kịp hay không, 1 câu bịa quyền lợi |
| Hiểu câu hỏi | 3 | |
| Dữ liệu | 2 | |
| Truy xuất | 2 | |

Trong 13 lỗi thật, 5 lỗi liên quan hạn nộp. **Không lỗi nào đưa sai ngày**; vấn đề là thiếu mốc sớm hơn hoặc không kết luận.

**Lỗi và chỗ thiếu thấy trong code:**

1. Bước trả lời không biết hôm nay là ngày nào (`chatbot/llm/prompt.py`), nên không nói được "còn kịp".
2. Không có code kiểm lại ngày, tiền, GPA trong câu trả lời.
3. Ô "cho phép dùng câu hỏi" lưu được nhưng Express không gửi `shareQuestion` (`chatAiTurn.service.js`, hàm `#payload`): câu trượt chưa bao giờ được lưu.
4. Bước trả lời không nhận hồ sơ, dù màn hình gợi ý câu "Mình có đủ điều kiện IELTS và GPA không?".
5. Trả lời xong chỉ mở được link nguồn. Link cao 16px ở màn 360px; số [n] trong câu không bấm được; ở 360px câu gợi ý bị che.
6. Mọi thứ chạy trên một laptop. Tắt máy thì về chế độ cơ bản.

Dùng thử `/chat` bằng dữ liệu minh họa ở 360px và 1280px: không tràn ngang, không lỗi console.

## 2. Học được từ sản phẩm khác

Xem ngày 23/12/2026, chỉ đọc trang công khai. **Chưa tự thử sản phẩm nào**; phần lớn là "hãng tự nói". Bảng 12 sản phẩm ở Phụ lục A.

| Ý | Bằng chứng | Trong repo đã có | Công sức |
|---|---|---|---|
| 1. Nút làm tiếp ngay dưới câu trả lời | ChatGPT College Planner biến hạn nộp thành việc trong lịch; EduAdvisor (Malaysia) cho lưu và nộp | API lưu, tạo đơn, trang so sánh, trang hạn nộp | Nhỏ–vừa |
| 2. Hạn nộp kèm nguồn và ngày kiểm tra | College Planner; Sophia có link kiểm chứng | Thẻ nguồn, `updatedAt` | Vừa |
| 3. Lối thoát khi không trả lời được | UEH chuyển tổng đài viên; IDP Navi chuyển tư vấn viên | Link trang chính thức | Nhỏ |
| 4. Xem lại câu sai, có người duyệt | Leap Answer Engine ghi log và duyệt trước khi sửa | Bảng `question_samples` | Vừa |
| 5. Đối chiếu từng điều kiện, không hứa tỷ lệ trúng | EduAdvisor, College Planner | `GET /scholarships/:id/eligibility` | Vừa |

## 3. Phạm vi

**Làm:** sáu lát ở mục 5.

**Không làm:**

- **LoRA viết lại câu hỏi: đề xuất bỏ.** Trong 96 câu, tối đa 2 câu sai do bước này, tức trần cải thiện 2,1 điểm phần trăm nếu mọi bước sau đều đúng. Mức đó ngang sai số của giám khảo (1,5–2,6 điểm). Xét lại khi `devV2` có trên 10% câu sai vì viết lại.
- Reranker và Contextual Retrieval: truy xuất đang đạt 97,6% trên v1. Xét lại nếu hit@5 của v2 dưới 90%.
- Đọc bảng điểm tự động, viết bài luận hộ, dự đoán khả năng đỗ, người trực trả lời, app di động.
- Mời người ngoài nhóm khi chưa thu hồi khóa Supabase (mục 9).

## 4. Thiết kế

### 4.1 Hạn nộp đúng và kết luận được

- `Doc` thêm trường `facts`: mọi hạn nộp kèm phạm vi, tiền, GPA, IELTS, lấy từ cột có cấu trúc, cộng `checkedAt`.
- **Code** tính trạng thái theo giờ Việt Nam và ghi vào ngữ cảnh: "còn 5 ngày", "đã đóng", "chưa có hạn xác nhận". Prompt nhận ngày hôm nay và câu dặn nêu hạn sớm nhất áp dụng cho người Việt.
- **Lưới kiểm trước khi hiện:** đệm theo dòng. Dòng có ngày không nằm trong tài liệu được đưa vào prompt thì thay bằng câu "Hạn nộp: xem thẻ nguồn" và ghi `guard=date` vào `turn_metrics`. Không chặn ngày do người dùng tự nêu.
- **Không chọn** cách để model sinh `{{deadline:ID}}` rồi code điền. Lỗi đã thấy là thiếu ý, không phải sai ngày, nên cách này thêm phức tạp mà chưa có bằng chứng cần. Nếu lưới kiểm chặn trên 2% câu thì chuyển sang cách đó.
- Giới hạn: bảo đảm câu trả lời khớp dữ liệu, không bảo đảm dữ liệu đúng. Vì vậy thẻ nguồn luôn hiện ngày kiểm tra.

### 4.2 Làm được bước tiếp theo

- Thẻ nguồn loại học bổng có: **Lưu**, **Tạo đơn**, **So sánh** (khi có từ 2 học bổng), nhãn hạn nộp dùng `getDeadlineInfo()`.
- Chỉ hiện nút khi học bổng có trong DB của app. Học bổng mới chưa có thì chỉ hiện "Mở trang chính thức".
- Không trả lời được thì đưa link trang chính thức và gợi ý bộ lọc tìm kiếm, không dừng ở lời xin lỗi.
- Sửa giao diện: link nguồn và nút cao tối thiểu 40px, bấm [n] cuộn tới thẻ nguồn, câu gợi ý thấy được ở 360px.

### 4.3 Vòng học từ câu trượt

- Express gửi `shareQuestion` theo đồng ý của người dùng.
- Nút "Hữu ích" / "Chưa đúng" dưới mỗi câu; cột `feedback` ở `chat_ai_messages` (migration mới).
- Mỗi tuần người duyệt xem câu trượt, gắn nguyên nhân như mục 1. Câu trượt chỉ vào `devV2`, không bao giờ vào `testV2`.

### 4.4 Đối chiếu hồ sơ

Hỏi về **một** học bổng cụ thể thì Express gọi dịch vụ eligibility sẵn có, gửi kết quả từng điều kiện (đạt / chưa đạt / thiếu thông tin) sang chatbot. Model chỉ diễn đạt lại, không tự xét. Không đưa phần trăm trúng.

### 4.5 Chạy ngoài laptop

| Phần | Đề xuất | Dự phòng |
|---|---|---|
| Encode câu hỏi | API `bge-m3-multi` của DeepInfra, có cả dense và sparse, 0,010 USD / 1 triệu token | Đóng gói code encode hiện tại lên Cloud Run |
| Vector | Qdrant Cloud free (1 GB). Tạm ngưng sau 1 tuần không dùng, nên giữ lệnh dựng lại | Qdrant trên cùng máy chủ |
| FastAPI | Render free 512 MB nếu đo thấy vừa; không thì Railway Hobby 5 USD/tháng | Laptop như hiện nay |
| Postgres của chatbot | Chưa chốt: đo dung lượng rồi chọn, **không** dùng chung DB production | |

**Cổng kiểm trước khi chuyển:** 50 câu tự soạn (không lấy từ goldset), encode ở hai nơi. Đạt khi cosine dense ≥ 0,999 và top-5 trùng ≥ 95%. Không đạt thì dùng dự phòng.

Câu hỏi sẽ đi qua thêm một bên thứ ba: phải sửa lời đồng ý, tăng `DEMO_CONSENT_VERSION` và bản tương ứng ở backend, người dùng đồng ý lại.

## 5. Thứ tự làm

Mỗi lát chạy được và đo được riêng. Lát sau không bắt đầu khi lát trước chưa đạt.

| Lát | Nội dung | Xong khi |
|---|---|---|
| **0. Khóa bộ đo** | Soạn `devV2`, `testV2`, hướng dẫn chấm, `lockTestV2.json` | Bản khóa được duyệt và commit **trước** khi sửa code trả lời |
| **1. Hạn nộp** | Mục 4.1 | T1, T2 đạt trên `devV2` |
| **2. Bước tiếp theo** | Mục 4.2 | T6, T7 đạt |
| **3. Câu trượt** | Mục 4.3 | T8 đạt |
| **4. Ngoài laptop** | Mục 4.5 | Cổng kiểm đạt, T5 đạt khi laptop tắt |
| **5. Hồ sơ** | Mục 4.4 | T9 đạt |
| **6. Chạy `testV2` một lần** | Theo bản khóa | Báo cáo đủ T1–T5, kể cả khi trượt |

Lát 4 độc lập với 2 và 3, có thể làm song song.

## 6. Tiêu chí và cách đo

Lệnh đánh dấu (mới) là lệnh sẽ viết ở lát tương ứng.

| Mã | Tiêu chí | Ngưỡng | Cách đo |
|---|---|---|---|
| T1 | Ngày trong câu trả lời khớp dữ liệu | 0 câu sai | `python eval/factSweep.py --field deadline` (mới): hỏi hạn của **mọi** học bổng có hạn, so bằng code, không dùng giám khảo |
| T2 | Kết luận đúng còn kịp / đã đóng / chưa có hạn | ≥ 95% | Cùng lệnh, `--field status` |
| T3 | Trả lời đúng, do **người** chấm | ≥ 85% trên `testV2` | `python eval/humanScore.py testV2Final` (mới), kèm khoảng tin cậy Wilson 95% |
| T4 | Có nguồn ≥ 95%, xử lý đúng câu không có đáp án ≥ 90%, từ chối nhầm ≤ 10% | như bản khóa cũ | `python -m chatbot.cli eval --name testV2Final --split test --goldset eval/testV2.jsonl`, rồi `python eval/checkLock.py` (cần thêm tham số chọn file khóa) |
| T5 | Chữ đầu tiên | p95 ≤ 5 giây qua bản đã đưa lên mạng | `python eval/measureServe.py`, 50 câu, đo cả lúc máy chủ vừa thức |
| T6 | Lưu, tạo đơn, so sánh từ thẻ nguồn | 100% kịch bản qua | `npx playwright test chatActions` (mới), chạy ở 360 và 1280px với API giả |
| T7 | Dùng được trên điện thoại | Không cuộn ngang, nút ≥ 40px | Cùng bộ Playwright |
| T8 | Câu trượt được lưu **chỉ khi** đã đồng ý, đã che thông tin cá nhân | 100% | `npm run test:contract` + pytest với Postgres |
| T9 | Kết quả từng điều kiện khớp API eligibility | 0 sai khác | So bằng code trên 30 cặp hồ sơ – học bổng tự tạo |

T1 với 84 học bổng và 0 lỗi mới cho phép nói tỷ lệ sai thật dưới khoảng 3,6% (tin cậy 95%), không phải "không bao giờ sai".

## 7. Bộ đo `testV2`

- **120 câu**: dữ kiện đơn 24, còn kịp hay không 16, danh sách và lọc 14, so sánh 12, nối tiếp 14, cẩm nang 14, theo hồ sơ 10, không có đáp án hoặc ngoài phạm vi 12, chèn lệnh 4. Ít nhất 40% câu về học bổng mới của v2, 25% câu gõ không dấu hoặc viết tắt.
- **`devV2`** 40 câu, cùng cơ cấu, dùng để chỉnh. 96 câu test cũ chỉ còn để tham khảo vì đã đọc từng câu.
- **Ai soạn:** một agent mới, chỉ được xem dữ liệu v2, không xem code trả lời, prompt hay goldset cũ. Code đối chiếu mọi dữ kiện với DB v2. Chủ dự án duyệt.
- **Khóa:** `eval/lockTestV2.json` ghi mã băm bộ câu, dữ liệu, prompt giám khảo, ngưỡng và cách chấm. Script chạy test từ chối chạy khi đã có kết quả.
- **Chấm:** đạt / không đạt theo từng tiêu chí, chỉ xét điều được hỏi. Người chấm không thấy điểm của giám khảo. Người thứ hai chấm 30 câu.
- **Giám khảo AI** chỉ dùng phát hiện thụt lùi giữa các bản. Với khoảng 100 câu, điểm người chấm có khoảng tin cậy hẹp hơn điểm giám khảo đã hiệu chỉnh. Dùng được khi kappa với người ≥ 0,6; không đạt thì chỉ dùng điểm người.
- 120 câu đạt 85% có khoảng tin cậy khoảng 78–90%.

## 8. Chi phí

| Khoản | Ước tính |
|---|---|
| Trả lời (Groq gpt-oss-20b) | 0,0007 USD/câu: 100 câu/ngày ≈ 2 USD/tháng, 1.000 câu/ngày ≈ 21 USD/tháng |
| Encode (DeepInfra) | Dưới 0,1 USD/tháng |
| Máy chủ | 0–5 USD/tháng |
| Đo (`devV2` nhiều lượt, `factSweep`, `testV2`) | Khoảng 3 USD một lần |

Đơn giá mỗi câu mới đo trên 3 câu; đo lại ở lát 1.

## 9. Rủi ro và việc chặn

| Rủi ro | Cách xử lý |
|---|---|
| **Chặn: khóa Supabase từng lộ chưa thu hồi** (`docs/pendingWork.md` mục 1b) | Không mời ai ngoài nhóm cho tới khi xong |
| Dữ liệu v2 sai: giá trị máy tự duyệt chưa có điểm đúng; học bổng cũ chưa duyệt vẫn dùng giá trị cũ | Người duyệt chấm mẫu 85 giá trị trước khi chuyển sang v2 |
| Chỉ 84/215 học bổng có hạn nộp | Nói rõ "chưa có hạn xác nhận" kèm link; đo tỷ lệ này mỗi lần cập nhật |
| Vector của DeepInfra không khớp | Cổng kiểm ở mục 4.5, có dự phòng |
| Bản preview dùng chung DB production | Kiểm thử bằng API giả hoặc DB riêng, không ghi dữ liệu thử |
| Dịch vụ miễn phí ngủ hoặc bị ngưng | Chế độ cơ bản vẫn giữ; có lệnh dựng lại |

## 10. Việc cần chủ dự án

1. Thu hồi khóa Supabase, hoặc nhờ người giữ dự án làm.
2. Chấm mẫu trong hai bảng duyệt dữ liệu (85 dòng).
3. Duyệt `testV2` và chấm 120 câu (ước tính 2–3 giờ); nhờ một người chấm 30 câu.
4. Tạo tài khoản DeepInfra, Qdrant Cloud và tự dán khóa, nếu đồng ý mục 4.5.
5. Chạy migration production cho cột `feedback`.

## 11. Câu hỏi cần quyết

| # | Câu hỏi | Đề xuất | Hệ quả |
|---|---|---|---|
| 1 | Đưa 138 học bổng mới vào DB của app không? | Có, sau khi chấm mẫu đạt | Không đưa: chatbot nói được nhưng không lưu, so sánh, tạo đơn được với chúng |
| 2 | Bỏ LoRA viết lại câu hỏi? | Bỏ, dùng số đo ở mục 3 làm minh chứng | Giữ: thêm công huấn luyện, trần cải thiện khoảng 2 điểm. Thiết kế gốc ghi LoRA là bắt buộc, cần kiểm yêu cầu đồ án |
| 3 | Cho câu hỏi đi qua DeepInfra và chi tới 10 USD/tháng để không phụ thuộc laptop? | Có | Không: chatbot chỉ hoạt động khi laptop bật |
| 4 | Ai dùng thử đợt đầu? | 5 người trong nhóm, rồi mới mời ngoài | Mời ngoài ngay: bị chặn bởi việc thu hồi khóa |
| 5 | Ai chấm `testV2`? | Bạn chấm 120 câu, một bạn khác chấm 30 | Chỉ dùng giám khảo AI: nhanh hơn, nhưng sai số không biết trước |

## Phụ lục A. Sản phẩm đã xem (23/12/2026)

Nhãn: H = hãng tự nói, B = bên thứ ba nói. Không sản phẩm nào đã tự thử. "Không thấy" nghĩa là trang đã đọc không nêu.

| Sản phẩm | Giải quyết việc gì | Dữ liệu | Khi không chắc | Làm gì tiếp | Link |
|---|---|---|---|---|---|
| Studyportals Sophia | Tìm chương trình, học bổng, có tiếng Việt (H) | Hơn 240.000 chương trình của hãng (H) | Có link kiểm chứng (H) | Cần tài khoản (H) | [trang](https://studyportals.com/meet-ai-student-advisor/) |
| ApplyBoard Abbie | Gợi ý chương trình, hiện cho đối tác tuyển sinh (H) | Hồ sơ, đơn ẩn danh (H) | Không thấy | Gợi ý theo việc đang làm (H) | [trang](https://www.applyboard.com/services/abbie) |
| IDP Navi | Tư vấn sớm qua WhatsApp, bản thử theo bài 7/2025 (H) | Dữ liệu sinh viên IDP (H) | Chuyển tư vấn viên (H) | Gặp tư vấn viên có sẵn hồ sơ (H) | [bài](https://thekoalanews.com/surprising-lessons-what-our-ai-pilot-taught-us-about-building-trust-with-students) |
| Leap Answer Engine | Trả lời câu hỏi du học (H) | Bản ghi tư vấn, kho câu trả lời đã duyệt (H) | Ghi log, người duyệt (H) | Đặt lịch tư vấn (H) | [bài](https://www.passionateinmarketing.com/leap-launches-ai-answer-engine-to-give-study-abroad-students-instant-counsellor-grade-answers/) |
| ScholarshipOwl | Ghép học bổng, nháp bài luận; không thấy chatbot (H) | Hồ sơ, đơn cũ (H) | Bắt sửa nháp trước khi nộp (H) | Nộp ngay (H) | [trang](https://scholarshipowl.com/about-us) |
| CollegeVine Sage (tên cũ Ivy) | Gợi ý trường, góp ý luận (H) | Học lực, sở thích (H) | Không thấy | Lập kế hoạch, kết nối tuyển sinh (H) | [trang](https://www.collegevine.com/sage) |
| FutureScholars AI (Học viện Ngoại giao) | Đánh giá hồ sơ, chatbot (H); không tìm thấy bản chạy công khai | Không nêu rõ | Không thấy | Theo dõi đơn (H) | [bài](https://dav.edu.vn/en/a-virtual-assistant-for-study-abroad-and-international-exchange-support/) |
| UEH AI Chatbot (Việt Nam) | Tuyển sinh theo kịch bản (B) | Hỏi đáp soạn sẵn (B) | Chuyển tổng đài viên (B) | Gặp người (B) | [bài](https://tuoitre.vn/bung-no-chatbot-ai-tu-van-xet-tuyen-dai-hoc-20250711230350267.htm) |
| ĐH Công Thương TP.HCM (Việt Nam) | Tuyển sinh qua Zalo, Messenger (B) | Hơn 5.000 mục hỏi đáp (B) | Không thấy | Không thấy | cùng bài trên |
| EduAdvisor Scholarship Genie (Malaysia) | Đọc bảng điểm, ra học bổng (H) | Bảng điểm (H) | Ghi rõ chỉ tham khảo (H) | Lưu, nộp, gặp tư vấn (H) | [trang](https://eduadvisor.my/scholarship-genie) |
| IskoChatAI (Philippines) | Hỏi đáp học bổng (H) | Không thấy | Không thấy | Link nhà tài trợ (H) | [trang](https://scholarship-helper.vercel.app) |
| ChatGPT College Planner (Mỹ) | Lập kế hoạch nộp hồ sơ (H) | Nguồn có link (H) | Nhắc kiểm ở nguồn chính thức (H) | Thành việc trong lịch (H) | [trợ giúp](https://help.openai.com/vi-vn/articles/20001603-using-college-planner-in-chatgpt) |

## Phụ lục B. Nguồn kỹ thuật (xem 23/12/2026)

[Giá và schema DeepInfra bge-m3-multi](https://deepinfra.com/BAAI/bge-m3-multi) · [Qdrant Cloud](https://qdrant.tech/pricing/) và [quy định tạm ngưng](https://qdrant.tech/documentation/cloud/create-cluster/) · [Render free](https://render.com/docs/free) · [Railway](https://docs.railway.com/reference/pricing/plans) · [Cloud Run](https://cloud.google.com/run/pricing) · [Hiệu chỉnh giám khảo](https://arxiv.org/html/2511.21140v3) · [SymGen](https://arxiv.org/abs/2311.09188). Chưa gọi thử API nào; độ trễ từ Việt Nam và độ khớp vector chưa đo.
