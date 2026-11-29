# AI gợi ý học bổng: thiết kế

Ngày chốt: 2026-11-29. Tính năng 1 trong `docs/roadmap.md`. Thay phần "Việc cần chốt" của `docs/rankContract.md`: khi làm Phần 1, sửa file đó theo mục 3 dưới đây.

## 1. Bối cảnh và điều kiện bắt đầu

Đã có trên `341f6ae` (`fix/preProd`):

- đọc CV → bản nháp hồ sơ (`POST /profile/cv`, `cvText.service`, `cvExtract.service`);
- gợi ý theo luật (`RecommendService`, `recommendMatch.service`), gọi là **phương án 0**;
- cột hồ sơ / yêu cầu của migration 008.

Còn thiếu:

- API xét điều kiện;
- hợp đồng `/rank` đã chốt;
- dịch vụ AI;
- học bổng tương tự;
- trang `/recommend` theo khung mới (trang hiện tại là legacy).

**Chưa code phần nào khi K1–K4 của kiểm định 29/11 chưa xong.** Gồm:

- merge #74;
- sửa cổng CI / ruleset;
- chốt C18–C22 và G1 (G1 được chốt ở đây: gợi ý đọc `summary`);
- ghim `GEMINI_MODEL`.

## 2. Tổng thể

```
FE /recommend, /scholarships/:slug
   │  GET /recommend · GET /scholarships/:id/eligibility · GET /scholarships/:id/similar
   ▼
BE (Express)
   eligibility.service   hàm thuần: pass / fail / unknown từng tiêu chí
   recommend.service     lọc (bỏ fail) → rankClient → ghép bản ghi + dòng "Cần kiểm tra"
   similar.service       cache RAM → rankClient.similar → dự phòng theo luật
   rankClient            chỗ duy nhất biết AI: fetch, timeout, zod, khóa nội bộ, chia lô
   │  POST /v1/rank · POST /v1/similar · GET /health
   ▼
ai/ (Python 3.11 + FastAPI, Hugging Face Space công khai)
   RANK_MODEL = mock | tfidf | embed · cache vector theo id + contentHash · lý do theo mẫu câu tiếng Việt

contracts/rank/*.json   ví dụ request / response / lỗi: nguồn sự thật duy nhất, BE và AI cùng kiểm
```

### Ranh giới

- AI là hàm thuần: không đọc DB, không biết `user_id`, không nhận tên / email / SĐT.
- BE quy đổi đơn vị (GPA thang 4, chứng chỉ) và xét điều kiện. AI chỉ xếp hạng và viết lý do.
- FE chỉ đọc `/recommend`, `/eligibility`, `/similar`; không biết `/rank` tồn tại.

### Năm phần

| # | Phần | Phụ thuộc | Vai trò |
|---|---|---|---|
| 1 | Hợp đồng v1 + `contracts/rank/` + `ai/` chạy `mock` + job CI Python + CODEOWNERS | không | AI + BE |
| 2 | Xét điều kiện: bảng quy đổi, `GET /scholarships/:id/eligibility`, khối "Bạn có đủ điều kiện?" | không | BE + FE |
| 3 | `rankClient`, `recommend.service` mới, `GET /scholarships/:id/similar`, response mới | 1, 2 | BE |
| 4 | Ranker `tfidf` / `embed`, bộ dữ liệu mẫu, thí nghiệm precision@5, deploy HF | 1 | AI |
| 5 | Dựng lại `/recommend`, khối "Học bổng tương tự", `demoData` | 3 | FE |

Thứ tự:

1. K1–K4.
2. Phần 1.
3. Phần 2 và 4 song song.
4. Phần 3.
5. Phần 5.

Mỗi phần có một kế hoạch riêng và một nhánh riêng từ `dev`.

### Kiến trúc đã chọn: BE điều phối, gọi AI trực tiếp

Đã cân nhắc thêm hai cách khác:

- **Chấm trước theo lô vào bảng `recommendations`:** không lo cold start, nhưng thêm bảng, thêm job, và kết quả trễ sau khi sửa hồ sơ.
- **AI tự lọc và đọc DB:** phá ranh giới, phải đưa khóa DB lên Space công khai.

Cách chấm theo lô vẫn để ngỏ cho thông báo mức 2.

## 3. Hợp đồng v1

Header của mọi route trừ `/health`:

- `x-internal-key`: sai hoặc thiếu thì trả 401.
- `x-request-id`: lấy theo request đang xử lý ở BE.

### `POST /v1/rank`

```json
{
  "profile": {
    "current": { "degree": "bachelor", "field": "computer science" },
    "target":  { "degree": "master", "field": "data science", "country": "GB", "intake": "2027-09" },
    "gpa4": 3.4,
    "nationality": "VN",
    "birthYear": 2003,
    "certificates": [{ "type": "ielts", "score": 7.0 }],
    "experience": "2 năm làm backend",
    "bio": "Muốn học sâu về dữ liệu y tế"
  },
  "items": [{
    "id": "uuid",
    "contentHash": "sha256 hex của text",
    "title": "Chevening Scholarship",
    "text": "title + summary + field_of_study do BE ghép",
    "requirements": { "minGpa4": 3.2, "minIelts": 6.5, "degrees": ["master"] }
  }],
  "options": { "limit": 20, "explain": true }
}
```

```json
{
  "version": "1",
  "model": "embed-e5small-2027-01",
  "results": [{
    "id": "uuid",
    "score": 0.82,
    "reasons": [
      { "kind": "field", "text": "Hướng Data Science của bạn gần với nội dung học bổng" },
      { "kind": "requirement", "text": "IELTS 7.0 của bạn đạt yêu cầu 6.5" },
      { "kind": "experience", "text": "Kinh nghiệm \"2 năm làm backend\" liên quan tới học bổng" }
    ]
  }],
  "skipped": [{ "id": "uuid", "code": "NO_TEXT" }]
}
```

### `POST /v1/similar`

- Request: `{ "item": {id, contentHash, title, text}, "candidates": [ …tối đa 200 ], "options": { "limit": 6 } }`.
- Response: `{ version, model, results: [{ id, score }] }`. Không có lý do, không cần hồ sơ.

### `GET /health`

Trả `{ "ok": true, "model": "…", "ready": true }`. `ready=false` nghĩa là model đang nạp, BE dùng dự phòng.

### Lỗi

Thân lỗi: `{ "error": { "code": "INVALID_REQUEST", "message": "…" } }`.

| HTTP | Khi nào |
|---|---|
| 400 | sai định dạng |
| 401 | sai / thiếu khóa |
| 413 | quá 200 mục hoặc body quá 1 MB |
| 5xx | lỗi phía AI |

### Quy ước

| Mục | Quy ước |
|---|---|
| `items.text` | `title + summary + field_of_study`, BE ghép, tối đa 2.000 ký tự. Không gửi `description` (dài, lẫn rác cào, rủi ro injection) |
| `contentHash` | BE tính sha256 của `text`; AI chỉ tính lại vector khi hash đổi |
| `profile.experience`, `profile.bio` | BE chạy `removeContactInfo` rồi cắt còn 1.000 ký tự. Họ tên, tên công ty có thể còn sót (giới hạn đã biết của R17); AI không gửi chúng đi đâu khác và không ghi log |
| `profile.target` / `current` | Mục tiêu nặng hơn hiện tại; trọng số do thí nghiệm chọn |
| `gpa4`, `certificates` | Đã quy đổi ở BE. `type` là chữ thường: `ielts`, `toefl`, `toeic`… |
| Kích thước | Tối đa 200 `items` / `candidates` mỗi lần; BE chia lô rồi gộp theo `score` (điểm tuyệt đối nên gộp được) |
| `score` | Thang 0–1, sắp giảm dần, bằng nhau thì theo `id`. Mỗi model có một ánh xạ tuyến tính cố định từ cosine sang 0–1, ghi cùng tên model, để ngưỡng không phụ thuộc lô |
| `reasons` | Câu tiếng Việt viết theo mẫu, không dùng LLM. Tối đa 3 lý do; `kind` ∈ `field`, `requirement`, `experience`. `explain=false` thì bỏ trường này |
| `skipped.code` | `NO_TEXT`, `TOO_LONG` |
| Mở rộng | Bên nhận bỏ qua trường lạ (Pydantic `extra="ignore"`, zod `strip`). Trường mới luôn tùy chọn. Đổi kiểu phá vỡ thì ra `/v2` và chạy song song |
| Log của AI | Chỉ ghi `request-id`, số mục, độ trễ, model; không ghi nội dung hồ sơ |

### Kiểm soát thay đổi

- `contracts/rank/` gồm: `health.json`, `rankRequest.json`, `rankResponse.json`, `similarRequest.json`, `similarResponse.json`, `error*.json` (tên chi tiết và nội dung: `docs/plans/aiRecommendPart1Plan.md`).
- **BE:** zod của `rankClient` parse được các response mẫu. Từ một hồ sơ cố định, BE dựng ra đúng `rankRequest.json`.
- **AI:** Pydantic đọc được các request mẫu. Ở `mode=mock`, response có cùng cấu trúc với mẫu.
- **Duyệt:** PR đổi `contracts/` hoặc `docs/rankContract.md` cần đủ FE, BE và AI duyệt. CODEOWNERS mời cả 3 nhưng GitHub chỉ đòi 1 owner, nên luật "đủ 3 approve" ghi trong `docs/rankContract.md` và người merge tự kiểm. Sửa doc và file mẫu trước, sửa code sau.

## 4. BE

### 4.1 Xét điều kiện (Phần 2)

- **Bảng quy đổi:** đặt ở `constants/eligibility.js`. Vai trò AI cung cấp số liệu, BE cài. Gồm GPA thang 10 / 5 → 4, và TOEFL / TOEIC → IELTS. Đây là nơi quy đổi duy nhất, dùng cho cả xét điều kiện lẫn dựng request.
- **`services/eligibility.service.js`:** hàm thuần, xét 5 tiêu chí: bậc học, GPA, IELTS, quốc tịch, tuổi tối đa. Mỗi tiêu chí nhận một trạng thái:

  | Trạng thái | Khi nào |
  |---|---|
  | `pass` | hồ sơ đạt yêu cầu |
  | `fail` | hồ sơ không đạt yêu cầu |
  | `unknown` | học bổng không ghi yêu cầu; hoặc bậc học từ nguồn không thuộc `RECOMMEND_TRUSTED_DEGREE_SOURCES`; hoặc hồ sơ thiếu giá trị (kèm gợi ý điền hồ sơ) |

  `unknown` không loại học bổng.
- **`GET /scholarships/:id/eligibility`:** bắt buộc `auth`. Trả `{ overall: eligible | ineligible | unknown, checks: [{ criterion, status, need, have }] }`. Không tìm thấy học bổng thì 404.

### 4.2 `rankClient` (Phần 3)

- File `services/rankClient.js` xuất một bản dùng chung, đúng CLAUDE.md 4.3.
- **Cấu hình:** `configs/rank.config.js` đọc `RANK_URL`, `RANK_KEY`, `RANK_TIMEOUT_MS` (mặc định 8000), `RANK_ENABLED`. Thêm các biến này vào `.env.example`.
- **Hằng số:** `constants/rank.js`, gồm kích thước lô 200, giới hạn ký tự, `kind` hợp lệ.
- **Kiểm response:** zod trong `validations/rank.validation.js`.
- **Khi trả `null`:** `rank()` và `similar()` trả `null` trong 4 trường hợp:
  - `RANK_ENABLED=false`;
  - quá thời gian (hủy request bằng `AbortSignal`);
  - HTTP không phải 2xx;
  - response sai zod.

  Không ném lỗi lên trên. Mỗi lần trả `null`:
  - ghi 1 dòng log cảnh báo kèm lý do và `request-id`, không ghi nội dung hồ sơ;
  - gọi `GET /health` không chờ để đánh thức Space. Đây là chỗ được phép bắt lỗi vì có xử lý tiếp: lỗi của lời gọi này bị bỏ qua.
- **Tắt khẩn cấp:** đổi `RANK_ENABLED=false` trên Railway; service tự khởi động lại, không cần build.

### 4.3 `GET /recommend` (Phần 3)

1. Đọc hồ sơ. Hồ sơ đủ dưới 30% thì trả lỗi như hiện nay.
2. Lấy học bổng ứng viên bằng cột nhẹ, chạy `eligibility`, bỏ những học bổng có tiêu chí `fail`.
3. Gọi `rankClient.rank()`, chia lô 200.
4. Nếu kết quả là `null`: chấm bằng `ruleFit` / `semanticFit` hiện có. Lý do dạng chuỗi được đổi thành `{ kind, text }`, đặt `meta.source = "rules"`.
5. Lấy bản ghi hiển thị một lần theo `id` (3 bước như CLAUDE.md 4.10), giữ đúng thứ tự.
6. Thêm tối đa 1 dòng `checks` từ tiêu chí `unknown`, ví dụ "Chưa rõ yêu cầu IELTS, hãy xem bài gốc".

Response mới (thay đổi có chủ ý: ghi vào danh sách thay đổi, FE đổi trong Phần 5):

```json
{
  "success": true,
  "data": [{ "scholarship": {}, "score": 0.82, "level": "high", "reasons": [{ "kind": "field", "text": "…" }], "checks": ["…"] }],
  "meta": { "source": "ai", "model": "embed-e5small-2027-01", "profileGaps": ["english_level"] }
}
```

- **Trường bị bỏ:** `rule_score`, `semantic_score`, `score_breakdown`, `version`, `profile_readiness`, `supporting_signals`.
- **`level`:** `high | medium | low`, do BE tính theo ngưỡng riêng cho `ai` và `rules`, đặt trong `constants/recommend.js`. Ngưỡng của `ai` chốt sau thí nghiệm. FE không hiện con số điểm.

### 4.4 `GET /scholarships/:id/similar` (Phần 3)

- **Quyền:** công khai.
- **Cache:** trong RAM theo `id` của học bổng, giữ 1 giờ, tối đa 500 mục.
- **Ứng viên:** học bổng đang mở, chưa quá hạn, trừ chính nó.
- **Dự phòng** khi `rankClient.similar()` trả `null`: chọn học bổng cùng quốc gia và cùng bậc học hoặc ngành, sắp theo hạn nộp gần nhất.
- **Kết quả:** tối đa 6 mục. Response có `meta.source`.

### 4.5 Test BE

- **Contract:**
  - `eligibility`: mỗi tiêu chí đủ ba trạng thái; thêm các ca đầu vào sai và không tìm thấy.
  - `rankClient`: parse được `contracts/rank/*.json`; các ca quá thời gian, zod sai, HTTP 500 và đang tắt đều trả `null`, và gọi `/health`.
  - `recommend`: nhánh AI, nhánh dự phòng, lọc bỏ `fail`, giữ `unknown`.
  - `similar`: cache trúng, cache hết hạn, dự phòng.
- **Integration (Supabase local):** dùng một server HTTP Node nhỏ trả đúng file mẫu, chạy cả khi bật và khi tắt `RANK_ENABLED`, và ca server trả chậm hơn timeout. Job Integration không cần Python.

## 5. `ai/` (Phần 1 và 4)

```
ai/
  pyproject.toml  uv.lock  Dockerfile  README.md
  app/
    main.py        route /v1/rank, /v1/similar, /health; giới hạn body 1 MB
    schemas.py     Pydantic, extra="ignore"
    auth.py        x-internal-key
    cache.py       vector theo (id, contentHash), LRU
    reasons.py     mẫu câu tiếng Việt
    rankers/       base.py  mock.py  tfidf.py  embed.py
  tests/           test_contract.py (đọc ../contracts/rank)  test_auth.py  test_reasons.py  test_mock.py
  data/            profiles.json  scholarships.snapshot.json  labels.json
  experiments/     run.py  reports/
```

### Ranker (`RANK_MODEL`)

| Ranker | Phương án | Cách chạy |
|---|---|---|
| `mock` | — | Chấm theo số từ trùng, kết quả xác định, không tải model. Dùng cho dev và CI. Có từ Phần 1 để BE và FE làm song song |
| `tfidf` | A, B | TF-IDF |
| `embed` | C, D | Thí nghiệm chọn giữa `intfloat/multilingual-e5-small` và `paraphrase-multilingual-MiniLM-L12-v2`, cả hai đều xử lý được hồ sơ tiếng Việt với học bổng tiếng Anh. Model tải sẵn lúc build Docker, nên cold start chỉ còn bước nạp vào RAM |

### Chuỗi truy vấn hồ sơ

Gồm ngành mục tiêu (trọng số cao), ngành hiện tại, `experience`, `bio`. Trọng số do thí nghiệm chọn.

### Lý do (`reasons.py`)

| `kind` | Điều kiện | Mẫu |
|---|---|---|
| `field` | độ tương đồng ngành ≥ ngưỡng | "Hướng {ngành mục tiêu} của bạn gần với nội dung học bổng" |
| `requirement` | so `gpa4`, `certificates`, `degree` với `requirements` | "IELTS {có} của bạn đạt yêu cầu {cần}" |
| `experience` | tách `experience` thành đoạn, chọn đoạn gần học bổng nhất nếu ≥ ngưỡng, trích tối đa 60 ký tự | "Kinh nghiệm \"{đoạn}\" liên quan tới học bổng" |

Bản `tfidf` dùng từ khóa trùng thay cho độ tương đồng.

### Thí nghiệm (Phần 4)

**Dữ liệu** (không có dữ liệu cá nhân thật trên repo):

- `profiles.json`: 15–20 hồ sơ giả do nhóm tự viết.
- `scholarships.snapshot.json`: chụp các cột công khai từ DB local.
- `labels.json`: 2 người gán nhãn độc lập, chỗ lệch thì bàn để chốt.

**Cách đo:**

- Đo precision@5 cho phương án 0, A, B, C, D, có báo cáo theo từng hồ sơ.
- Điểm của phương án 0 lấy từ một script Node chạy đúng luật của BE trên `ai/data` và xuất JSON. Không viết lại luật bằng Python.
- Thí nghiệm cũng chọn trọng số mục tiêu / hiện tại, ánh xạ điểm và ngưỡng `level` cho `ai`.

**Cổng bật production:** `RANK_ENABLED=true` trên production chỉ khi model được chọn cao hơn phương án 0 ít nhất 0,1 precision@5, và không hồ sơ nào kém đi quá 0,2. Trước đó AI chỉ bật ở local / demo.

### CI

- Thêm job "AI (ruff + pytest, mock)" vào `.github/workflows/ci.yml`. Job này nằm trong danh sách check bắt buộc khi làm K2.
- Job **luôn chạy** và tự kiểm `ai/**`, `contracts/**` có đổi không; không đổi thì pass ngay. Không dùng `paths:` ở cấp workflow, vì check bắt buộc không chạy sẽ làm PR kẹt.
- Không tải model lớn trong CI.

### Deploy

- Dùng HF Space dạng Docker (cổng 7860), Space công khai. Secret `RANK_KEY` đặt trong Space, `/health` không lộ gì ngoài tên model.
- Railway đặt `RANK_URL` và `RANK_KEY`.
- Đẩy code lên Space bằng tay, hoặc dùng Action chạy khi `ai/**` trên `main` đổi (cần secret `HF_TOKEN`).
- Space ngủ thì lần gọi đầu rơi về phương án 0 và đánh thức Space ở nền. Không dùng cron để giữ Space thức.
- Render free (512 MB) không đủ RAM cho model embedding nên không dùng.

## 6. FE (Phần 2 và 5)

- **`pages/recommend/`:** dựng lại theo CLAUDE.md 5.1–5.3:
  - `components/`: danh sách, `ReasonList`, `LevelBadge`, dòng nguồn ("Xếp theo mức độ phù hợp (AI)" / "Xếp theo tiêu chí cơ bản").
  - `hooks/`, `helpers/` (đổi `level` thành nhãn "Rất phù hợp / Phù hợp / Có thể phù hợp"), `constants/`.
  - Dùng `ScholarshipGrid` + `ScholarshipCard`, thẻ có thêm vùng lý do (tối đa 3) và dòng "Cần kiểm tra".
  - Dùng Heroicons, 5 token màu.
  - Có đủ 4 trạng thái. Trạng thái rỗng tách hai trường hợp: hồ sơ thiếu (liệt kê `profileGaps`, nút "Hoàn thiện hồ sơ") và không có kết quả.
- **Trang chi tiết:**
  - Khối "Bạn có đủ điều kiện?" hiện Đạt / Thiếu / Chưa rõ bằng token `open` / `urgent` / `fg-muted`. Chưa đăng nhập thì hiện "Đăng nhập để kiểm tra".
  - Khối "Học bổng tương tự" gồm 6 thẻ, khách cũng xem được.
- **Dữ liệu:** `services/` thêm hàm cho `eligibility`, `similar`; hook TanStack Query trong `hooks/`.
- **Demo:** `demoData` (GitHub Pages) đổi theo response mới.
- Đối chiếu `frontendRules` R1–R11 trước khi báo xong.

## 7. Ngoài phạm vi (chỉ ghi chỗ nối)

- **Thông báo mức 2** (một học bổng mới × nhiều hồ sơ): `/v1/match` hoặc chấm theo lô. Thiết kế khi brainstorm tính năng 2. `options.explain=false` đã có sẵn cho trường hợp chạy lô.
- **Lý do do LLM viết:** sau này thêm trường tùy chọn, không đổi `reasons` hiện tại.
- **Công tắc bật AI trong trang admin:** chưa làm, dùng biến môi trường.
- **Cache kết quả `/recommend`:** chưa làm; rate limit hiện có là đủ.

## 8. Rủi ro đã biết

| Rủi ro | Cách giảm |
|---|---|
| Space ngủ → lần đầu theo luật | `meta.source` cho thấy rõ; đánh thức ở nền |
| PII còn sót trong `experience` | `removeContactInfo` + cắt độ dài; AI do nhóm tự chạy, không log nội dung |
| Space công khai bị gọi bừa | `x-internal-key`, body 1 MB, tối đa 200 mục; BE cache `similar` |
| Điểm đổi khi đổi model | ánh xạ cố định theo model; `model` có trong response và `meta` |
| Bộ mẫu nhỏ (15–20 hồ sơ) → precision@5 nhiễu | báo cáo theo từng hồ sơ; cổng bật đòi chênh ≥ 0,1 |
| Một người làm AI trong 1–2 tháng | `mock` có ngay ở Phần 1; `tfidf` lên trước `embed`; dừng ở phần nào thì sản phẩm vẫn chạy nhờ phương án 0 |
