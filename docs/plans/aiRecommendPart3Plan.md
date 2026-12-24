# AI gợi ý học bổng: Phần 3 (`rankClient`, `/recommend` mới, `/scholarships/:id/similar`) — kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Mục tiêu:** BE gọi dịch vụ `ai/` qua một chỗ duy nhất (`rankClient`) để xếp hạng gợi ý và tìm học bổng tương tự; AI tắt, chậm hay lỗi thì tự rơi về phương án 0 (luật), người dùng không bao giờ thấy lỗi vì AI.

**Kiến trúc:** `rankClient` dựng request đúng `contracts/rank/*.json`, chia lô 200, hủy bằng `AbortSignal`, kiểm response bằng zod, lỗi gì cũng trả `null`. `recommend.service` lọc bỏ học bổng có tiêu chí `fail` (dùng `eligibility.service` của Phần 2) → AI → dự phòng luật → lấy bản ghi hiển thị một lần theo id → thêm 1 dòng "Cần kiểm tra". `similar.service` có cache RAM theo id. Response mới ở `GET /recommend`; `POST /recommend` giữ dạng cũ cho trang legacy tới Phần 5.

**Công nghệ:** Node 22 (ESM, `fetch` + `AbortSignal.timeout` sẵn có), Express 5, zod 4, `node:test` (`mock.module`, `mock.timers`), server HTTP giả bằng `node:http`.

**Thiết kế gốc:** `docs/plans/aiRecommend.md` (mục 2, 3, 4.2–4.5, 7, 8). **Hợp đồng:** `docs/rankContract.md` + `contracts/rank/*.json` (đã merge ở Phần 1).

---

## Điều kiện trước khi bắt đầu (bắt buộc)

1. **Phần 1 đã merge** vào `dev`: PR #75, merge commit `cedc045`. `dev` có `contracts/rank/` và `ai/`.
2. **Phần 2 đã merge vào `dev`** (PR #81, nhánh `feat/aiEligibility`; lúc viết kế hoạch chưa merge, HEAD `6471a54` đã gồm `upstream/dev` `b6c0646`: kiểm phiên mỗi request, khóa đăng nhập). Kế hoạch này viết và chạy thử trên code `6471a54`. Giao diện Phần 2 mà Phần 3 dùng (Task 0 kiểm lại):
   - `backend/src/constants/eligibility.js`: `CRITERION = { DEGREE: 'degree', GPA: 'gpa', IELTS: 'ielts', NATIONALITY: 'nationality', MAX_AGE: 'maxAge' }`, `STATUS = { PASS, FAIL, UNKNOWN }` (`'pass' | 'fail' | 'unknown'`), `OVERALL`, `ELIGIBILITY_PROFILE_COLUMNS = 'gpa, english_level, certificates, target_degree, nationality, birth_year'`, `ELIGIBILITY_SCHOLARSHIP_COLUMNS = 'id, degree, degree_source, min_gpa, min_ielts, eligible_nationalities, max_age'` (chuỗi), `CERTIFICATE`, `DEGREE_LABELS`, `ELIGIBILITY_TEXT`; file này **không import** gì;
   - `backend/src/utils/eligibility.js`: `toGpa4(value, scale = 4)` (thang 4, 2 chữ số; thiếu / ngoài thang → `null`), `toIelts(type, score)` (IELTS / TOEFL / TOEIC → IELTS; loại khác, ngoài thang, **TOEFL ≤ 6** (thang 1–6 mới, chưa rõ thang) → `null`), `certificateKey(type)` (`"IELTS Academic"` → `'ielts'`, `"TOEFL iBT"` → `'toefl'`; CEFR, TOEFL ITP… → `null`), `hasValidCertificateScore`;
   - `profiles.gpa` **đã lưu theo thang 4** (profile.service quy đổi khi lưu, R33; `gpa_scale` luôn `'4.0'`); `nationality` là mã ISO 2 chữ, chữ hoa (validation `transform`);
   - `backend/src/services/eligibility.service.js` (bản dùng chung): `evaluate(profile, scholarship, today)` đồng bộ thuần → `{ overall, checks: [{ criterion, status, need, have }] }`, `today` = `'YYYY-MM-DD'` giờ VN (`vnToday()`). `need` / `have` là chuỗi tiếng Việt hoặc `null`: bậc học `'Thạc sĩ'`, bậc từ nguồn chưa tin `'Thạc sĩ (chưa chắc, xem bài gốc)'`, GPA `'3.2/4'`, IELTS `'6.5'` / `'7.0'` / `'6.5 (quy đổi từ TOEFL iBT 80)'`, quốc tịch mã ISO `'JP, KR'`, tuổi `'tối đa 30 tuổi'` / `'sinh năm 2003'`. Học bổng `Any` chỉ `pass` khi `degree_source` thuộc `RECOMMEND_TRUSTED_DEGREE_SOURCES`, nguồn khác (kể cả NULL, mặc định của bộ kéo cho `Any`) là `unknown`;
   - `backend/src/utils/scholarshipVocabulary.js` (từ `upstream/dev`): `isSameCountry(scholarshipCountry, wantedCountry)`, `degreeSatisfies(scholarshipDegree, wantedDegree)`; hằng `Any` có hai bản sẵn (`RECOMMEND_ANY_DEGREE` ở `constants/recommend.js`, `ANY_DEGREE` ở `constants/scholarshipVocabulary.js`): Phần 3 **không thêm bản thứ ba**.
3. **Nhánh làm việc** `feat/aiRecommend` tạo từ `upstream/dev` **sau khi** Phần 2 merge, trong worktree riêng (`/Users/hosynguyen/sgPart3`), không làm trong worktree chính.
4. **Không push, không mở PR** khi người dùng chưa yêu cầu rõ. Khi được yêu cầu: PR vào `dev`, CI xanh (4 check + check AI) rồi mới merge (CLAUDE.md 1.1).
5. Biến môi trường mới **không** cần có ngay trên Railway: thiếu `RANK_ENABLED` thì AI tắt, BE chạy phương án 0 như hiện nay. Việc đặt biến: mục "Việc của người giữ Railway" ở cuối.

## Quyết định trong kế hoạch này (chỗ làm rõ hoặc lệch thiết kế)

| # | Chủ đề | Quyết định | Lý do |
|---|---|---|---|
| Q1 | Trang `/recommend` cũ vỡ với response mới (**đã duyệt 2026-12-02**) | Response mới ở **`GET /api/recommend?top_n=`**. **`POST /api/recommend` giữ tạm**, trả dạng cũ rút gọn (`match_score`, `confidence`, `reasons` là chuỗi + dòng kiểm tra, `profile_gaps`) qua `recommendLegacy`. Phần 5 đổi FE sang GET rồi xóa POST + `recommendLegacy` | Trang cũ render `{r}` với mỗi lý do: lý do thành object thì React ném "Objects are not valid as a React child" và **cả trang trắng**; `match_score` mất thì thanh điểm hiện "NaN%". Không sửa FE trong Phần 3, không cần cờ môi trường. Thiết kế 4.3 vốn ghi `GET /recommend` (code hiện tại là POST), nên GET là dạng đích, POST là phần sẽ xóa |
| Q2 | `rankClient` khi `RANK_ENABLED` tắt | Trả `null` **không ghi log, không gọi `/health`, không gọi mạng**. Ba ca còn lại (quá giờ, HTTP không 2xx, sai zod) và thêm ca mất mạng / JSON hỏng: ghi 1 dòng cảnh báo + gọi `/health` không chờ | `RANK_ENABLED=false` là mặc định trên production tới khi qua cổng precision@5: ghi log ở mọi request là rác log; đánh thức Space khi đang tắt khẩn cấp là vô nghĩa, và local thường không có `RANK_URL`. Thiết kế 4.5 ghi "đang tắt … gọi `/health`": lệch có chủ ý, sửa câu tương ứng trong `docs/rankContract.md` (Task 9) |
| Q3 | `x-request-id` | `rankClient` sinh một UUID cho mỗi lần `rank()` / `similar()`, dùng chung cho mọi lô và lời gọi `/health` kèm theo; log BE in cùng UUID | BE chưa có middleware request-id; thêm middleware là việc ngoài phạm vi |
| Q4 | `rankRequest.json` mục thứ 3 (`text: "   "`) | Test dựng request so `profile`, `items[0..1]`, `options` với file mẫu | Mục 3 là ca biên viết tay cho AI: BE luôn có `title` nên không bao giờ sinh text rỗng |
| Q5 | `certificates` gửi AI | Chỉ chứng chỉ có `score` số. `type` = `certificateKey(type)` của Phần 2 (`"IELTS Academic"` → `ielts`), loại khác viết thường (`"PTE Academic"` → `pte academic`). IELTS / TOEFL / TOEIC chỉ gửi khi `toIelts` quy đổi được (bỏ điểm ngoài thang và TOEFL ≤ 6). Chứng chỉ chỉ có `level` (CEFR B1) bị bỏ; không tự sinh IELTS từ TOEFL / `english_level` | Hợp đồng bắt `score` là số, `type` chữ thường. Cùng tên loại với xét điều kiện thì AI và khối "Điều kiện" nói cùng một chứng chỉ. TOEFL 5 gửi đi thì AI dễ hiểu là 5/120. Tự quy đổi sẽ khiến AI viết "IELTS 7.0 của bạn…" cho người chỉ có TOEFL. Câu hỏi mở 3 |
| Q6 | `kind` lý do của phương án 0 | `recommendMatch` trả `{ kind, text }`: GPA, IELTS, bậc học, hạn nộp → `requirement`; quốc gia, ngành, ngữ nghĩa → `field`. Không cắt còn 3 ở BE | Cùng dạng với AI. Cắt 3 làm mất lý do IELTS mà `tests/integration/logic.test.js` đang kiểm; FE Phần 5 tự hiện tối đa 3 |
| Q7 | Lọc của phương án 0 | Chỉ lọc theo `eligibility.service` (tiêu chí `fail`), không còn đọc `blockers` của `ruleFit` | "Một quy tắc = một nơi". `blockers` vẫn được tính trong `recommendMatch` (còn test R20), dọn ở PR sau (câu hỏi mở 4) |
| Q8 | Dòng "Cần kiểm tra" | Tối đa 1 dòng. Ưu tiên tiêu chí hồ sơ còn thiếu mà học bổng có yêu cầu, sau đó theo thứ tự IELTS → GPA → bậc học → quốc tịch → tuổi. 3 mẫu câu: "Chưa rõ yêu cầu {nhãn}, hãy xem bài gốc" (học bổng không ghi), "Hồ sơ chưa có {nhãn} để đối chiếu (cần: {need})", "Chưa chắc bạn đạt yêu cầu {nhãn}, hãy xem bài gốc" (có cả `need` lẫn `have`: bậc học từ nguồn chưa tin, tuổi sát ngưỡng; không chèn `need` vì Phần 2 đã ghi sẵn "(chưa chắc, xem bài gốc)" trong đó). `need` chèn nguyên chữ của Phần 2 (`3.2/4`, `7.0`, `JP, KR`) | Dòng người dùng tự làm được (bổ sung hồ sơ) có ích hơn dòng "xem bài gốc". Chạy thử thấy dòng "Chưa rõ yêu cầu quốc tịch" hiện ở gần như mọi thẻ: câu hỏi mở 7 |
| Q9 | Ngưỡng `level` | `ai`: high ≥ 0.6, medium ≥ 0.3; `rules`: high ≥ 0.6, medium ≥ 0.4. Đặt trong `constants/recommend.js` | Ngưỡng `ai` là **tạm**, Phần 4 chốt bằng thí nghiệm. Với `mock-1`, điểm mẫu 0.2981 → `low` |
| Q10 | `similar`: cache | Theo id, tối đa 500 mục, bỏ mục cũ nhất. Kết quả AI giữ 1 giờ; kết quả dự phòng chỉ giữ 5 phút | Space ngủ thì lần đầu là dự phòng; giữ 1 giờ thì trang đó dùng luật suốt 1 giờ dù AI đã thức |
| Q11 | `similar`: id, ứng viên, 404 | `:id` chỉ nhận UUID (400 nếu sai, dùng `scholarshipIdParamsSchema` Phần 2 đã thêm). Ứng viên = mọi học bổng đang mở, còn hạn theo **luật hạn nộp chung** (`openDeadlineSql()`, hạn trả `to_char(deadline,'YYYY-MM-DD')` như `findCandidates`), đọc bằng `findSimilarCandidates()` (7 cột nhẹ); học bổng gốc không nằm trong đó (đã tắt / quá hạn / không có) → 404 `SCHOLARSHIP_NOT_FOUND`. Dự phòng: cùng quốc gia theo `isSameCountry` (`"Nhật Bản"` = `"Japan"`) **và** (bậc hợp theo `degreeSatisfies` (học bổng `Any` hợp mọi bậc, gốc `Any` nhận mọi bậc) **hoặc** `textSimilarity(ngành) ≥ 0.5`), hạn gần nhất trước, hạn NULL cuối, tối đa 6 | FE đã có `id` sau khi tải trang chi tiết; trang chi tiết cũng 404 với học bổng hết hạn. So với `now()` thì học bổng biến mất từ 07:00 ngày hạn (R25); so chữ nước / bậc tự viết là lặp luật đã có ở `utils/scholarshipVocabulary.js` |
| Q12 | Hằng số "Cần kiểm tra" | Đặt ở file riêng `constants/recommendChecks.js` | Cần `CRITERION` của `constants/eligibility.js`. `eligibility.service` (Phần 2) đọc `constants/recommend.js` (`RECOMMEND_TRUSTED_DEGREE_SOURCES`); giữ `recommend.js` không phụ thuộc ngược `constants/eligibility.js` để Phần 2 có đổi gì cũng không sinh import vòng |
| Q13 | `recommendMatch.service.js` quá 200 dòng | Trên `6471a54` file đã 194 dòng; thêm `{ kind, text }` thì vượt 200. Tách `similarity` (+ `#normalizeText`, `#tokenize`) ra `utils/textSimilarity.js` (`textSimilarity(left, right)`), hành vi giữ nguyên; `recommendMatch` còn 176 dòng | Hàm có 2 nơi dùng (`recommendMatch.service`, `similar.service` Task 6) nên vào `utils/` đúng CLAUDE.md 4.3 |
| Q14 | Quy ước code mới của `dev` | Mọi khối code: import 2 nhóm (thư viện / `node:` trên, 1 dòng trống, `~/` và `./` dưới), thân hàm > 3 dòng chia cụm bằng dòng trống. CI kiểm phần import ở `backend/src` (`ciConventions.mjs`, `scripts/fixImportOrder.mjs --check`); file test viết cùng kiểu | CLAUDE.md mục 2 |

## Bản đồ file

| File | Việc |
|---|---|
| `backend/src/configs/rank.config.js` (mới) | `getRankUrl`, `getRankKey`, `getRankTimeoutMs` (mặc định 8000), `isRankEnabled` |
| `backend/.env.example` | thêm `RANK_URL`, `RANK_KEY`, `RANK_TIMEOUT_MS`, `RANK_ENABLED=false` |
| `backend/src/constants/rank.js` (mới) | đường dẫn, lô 200, giới hạn ký tự, `kind`, mã skip, lý do lỗi |
| `backend/src/validations/rank.validation.js` (mới) | zod response `/v1/rank`, `/v1/similar` (strip) |
| `backend/src/services/rankClient.js` (mới) | dựng request, chia lô, gọi, gộp điểm, trả `null` + log + `/health` |
| `backend/src/utils/textSimilarity.js` (mới) | `textSimilarity` tách từ `recommendMatch.service` (Q13) |
| `backend/src/services/recommendMatch.service.js` | lý do thành `{ kind, text }`, dùng `textSimilarity` |
| `backend/src/constants/recommend.js` | trọng số, `RECOMMEND_SOURCE`, `RECOMMEND_LEVEL`, ngưỡng `level` |
| `backend/src/constants/recommendChecks.js` (mới) | thứ tự, nhãn, mẫu câu dòng "Cần kiểm tra" |
| `backend/src/models/recommend.model.js` | thêm `findSimilarCandidates()` |
| `backend/src/services/recommend.service.js` | luồng mới + `recommendLegacy` |
| `backend/src/controllers/recommend.controller.js`, `routes/recommend.routes.js` | `GET /` (mới), `POST /` (dạng cũ) |
| `backend/src/constants/similar.js` (mới) | giới hạn 6, TTL, 500 mục, ngưỡng ngành |
| `backend/src/services/similar.service.js` (mới) | cache → AI → dự phòng |
| `backend/src/validations/scholarship.validation.js`, `controllers/scholarship.controller.js`, `routes/scholarships.routes.js` | `GET /:id/similar` |
| `backend/src/docs/swagger/shared.js`, `recommend.paths.js`, `scholarships.paths.js` | tài liệu `/api-docs` |
| `backend/tests/contracts/helpers/fakeRankServer.js` (mới) | server AI giả trả đúng file mẫu (contract + integration dùng chung) |
| `backend/tests/contracts/rankValidation.contract.test.js`, `rankClient.contract.test.js`, `recommendModel.contract.test.js`, `similar.contract.test.js` (mới) | test |
| `backend/tests/contracts/recommendService.contract.test.js`, `recommend.contract.test.js`, `recommendMatch.contract.test.js`, `scholarshipVocabulary.contract.test.js` | sửa test theo luồng mới (lý do là `{ kind, text }`) |
| `backend/tests/integration/recommendRank.test.js` (mới) | app thật + Supabase local + AI giả: bật, tắt, chậm |
| `docs/api.md`, `docs/rankContract.md` | response mới, câu "khi tắt" |
| `docs/intentionalChanges.md` | dòng thay đổi có chủ ý C30 (file đã tới C29) |

Không đụng `frontend/`, `ai/`, `contracts/`. Không thêm migration (`dev` đang tới `021_loginLockout.sql`).

## Thay đổi response (có chủ ý) và chỗ FE sẽ vỡ

**`GET /api/recommend?top_n=10`** (mới, cần đăng nhập):

```json
{
  "success": true,
  "message": "OK",
  "data": [{ "scholarship": { "id": "…", "slug": "…", "title": "…" }, "score": 0.82, "level": "high",
             "reasons": [{ "kind": "field", "text": "…" }], "checks": ["Chưa rõ yêu cầu IELTS, hãy xem bài gốc"] }],
  "meta": { "source": "ai", "model": "mock-1", "profileGaps": ["english_level"] }
}
```

Bỏ: `match_score`, `rule_score`, `semantic_score`, `score_breakdown`, `version`, `profile_readiness`, `supporting_signals`, `confidence`, `profile_gaps`, `profile_enrichment_gaps`, `eligibility_blockers`, `semantic_reason`.

**`GET /api/scholarships/:id/similar`** (mới, công khai): `data` = tối đa 6 bản ghi học bổng (cột `RECOMMEND_SCHOLARSHIP_COLUMNS`), `meta = { source, model }`.

**`POST /api/recommend`** (giữ tạm, Q1): `data = [{ scholarship, match_score, confidence, reasons: string[], profile_gaps }]`. So với hiện nay vẫn bỏ `rule_score`, `semantic_score`, `profile_enrichment_gaps`, `profile_readiness`, `supporting_signals`, `score_breakdown`, `version`; `match_score` là `score` mới (thang 0–1, AI hoặc luật).

**Trường FE đang đọc** (`frontend/src/pages/recommend/index.jsx`, gọi `POST /recommend` qua `services/recommend.service.js` + `hooks/useRecommend.js`; hook trả `toPayload` của `utils/apiPayload.js`, tức `data` là mảng `body.data`):

| Trường | Chỗ dùng | Với `GET` mới | Với `POST` tạm |
|---|---|---|---|
| `data` (= `body.data`, mảng) | danh sách | còn | còn |
| `scholarship.{id, slug, title, provider, country, degree}` | thẻ, link | còn | còn |
| `match_score` | `MatchBar` (`Math.round(score*100)`) | **mất → "NaN%"** | còn |
| `reasons[]` render `{r}` | danh sách lý do | **object → React ném lỗi, trang trắng** | chuỗi, còn |
| `confidence` | huy hiệu | mất (thay bằng `level`) | còn (= `level`) |
| `rule_score`, `semantic_score` | `ScoreSignal` (ẩn khi `undefined`) | mất, ẩn | mất, ẩn |
| `supporting_signals.document_count` | dòng "Hồ sơ hỗ trợ" (có `?.`) | mất, ẩn | mất, ẩn |
| `profile_gaps` (mục 0) | dòng "Bổ sung thêm…" | mất (thay bằng `meta.profileGaps`) | còn |
| `profile_enrichment_gaps`, `profile_readiness.overall` | 2 dòng gợi ý | mất, ẩn | mất, ẩn |
| `ai_reason` | khối AI | chưa từng có | không có |

Phần 5 đổi trang sang `GET` và đọc `score` (không hiện), `level`, `reasons[].text`, `checks`, `meta.source`, `meta.profileGaps`; sau đó xóa `POST /recommend`, `recommendLegacy`, swagger `post` (deprecated) và sửa `tests/integration/logic.test.js` sang GET.

**Ghi chú cho Phần 5 (hook FE):** `GET /recommend` và `GET /scholarships/:id/similar` có `meta`, nên theo quy ước `utils/apiPayload.js` hook phải dùng `toPage` (trả `{ items, meta }`), không dùng `toPayload` như `useRecommend` hiện nay; `useSimilarScholarships` cũng vậy. Cache sửa tay (`setQueryData`) giữ đúng dạng `{ items, meta }`.

**Danh sách thay đổi có chủ ý:** `docs/intentionalChanges.md` (C01–C29; Phần 2 dùng C26–C29). Phần 3 thêm dòng **C30** vào file đó (Task 9 bước 3); `docs/api.md` chỉ mô tả API.

---

### Task 0: Kiểm điều kiện, kiểm giao diện Phần 2, tạo worktree

- [ ] **Bước 1: Phần 1 và Phần 2 đã có trên `upstream/dev`**

```bash
cd /Users/hosynguyen/SchoolarsGo
git fetch upstream
git merge-base --is-ancestor cedc045 upstream/dev && echo "dev có Phần 1"
for f in backend/src/constants/eligibility.js backend/src/utils/eligibility.js backend/src/services/eligibility.service.js backend/src/utils/scholarshipVocabulary.js; do
  git cat-file -e "upstream/dev:$f" && echo "có $f"
done
git merge-base --is-ancestor 6471a54 upstream/dev && echo "dev có bản Phần 2 mà kế hoạch đã chạy thử"
git log --oneline 6471a54..upstream/dev -- backend/src/services/recommend.service.js backend/src/services/recommendMatch.service.js backend/src/models/recommend.model.js backend/src/routes/scholarships.routes.js backend/src/controllers/scholarship.controller.js backend/src/constants/recommend.js backend/src/middlewares/auth.js backend/tests/contracts/recommend.contract.test.js backend/tests/integration/helpers/app.js
```

Kỳ vọng: in `dev có Phần 1` và đủ 4 dòng `có …`. Thiếu dòng nào thì **dừng** (Phần 2 chưa merge). Dòng "dev có bản Phần 2…" không in (PR #81 merge bằng squash / rebase) thì vẫn làm được, nhưng đọc kỹ kết quả `git log` cuối. `git log` cuối liệt kê commit sau `6471a54` đã đụng file Phần 3 sẽ sửa: các bước "thay đoạn A bằng đoạn B" bên dưới viết theo code ở `6471a54`, có commit nào thì đọc diff trước.

- [ ] **Bước 2: Tạo worktree và nhánh**

```bash
git worktree add /Users/hosynguyen/sgPart3 -b feat/aiRecommend upstream/dev
cd /Users/hosynguyen/sgPart3/backend
npm ci
npm run test:contract 2>&1 | tail -8
```

Kỳ vọng: `fail 0`. Ghi lại số `pass` (gọi là **N0**; trên `6471a54` là **378**), các task sau so với số này.

- [ ] **Bước 3: Kiểm giao diện Phần 2 trên code thật**

```bash
cd /Users/hosynguyen/sgPart3/backend
node --import ./register.js --input-type=module -e "
const c = await import('~/constants/eligibility.js');
const u = await import('~/utils/eligibility.js');
const { default: s } = await import('~/services/eligibility.service.js');
console.log(Object.values(c.CRITERION).join(','), Object.values(c.STATUS).join(','), Object.values(c.OVERALL).join(','));
console.log(c.ELIGIBILITY_PROFILE_COLUMNS, '|', c.ELIGIBILITY_SCHOLARSHIP_COLUMNS);
console.log(typeof u.toGpa4, typeof u.toIelts, typeof u.certificateKey, typeof s.evaluate, u.toGpa4(3.4), u.toGpa4(8.5, 10), u.toGpa4(null), u.toIelts('TOEFL iBT', 100), u.toIelts('TOEFL', 5), u.certificateKey('IELTS Academic'), u.certificateKey('CEFR'));
const r = s.evaluate({ gpa: 3.4, english_level: null, certificates: [{ type: 'IELTS', score: 7 }], target_degree: 'Master', nationality: 'VN', birth_year: 2003 }, { degree: 'Master', degree_source: 'title', min_gpa: 3.2, min_ielts: 6.5, eligible_nationalities: null, max_age: null }, '2026-12-03');
console.log(JSON.stringify(r));
console.log(JSON.stringify(s.evaluate({ target_degree: 'Master' }, { degree: 'Any', degree_source: null }, '2026-12-03').checks[0]));
"
grep -c "^import" src/constants/eligibility.js
```

Kỳ vọng (bản chạy thử trên `6471a54`):
- `degree,gpa,ielts,nationality,maxAge pass,fail,unknown eligible,ineligible,unknown`;
- `gpa, english_level, certificates, target_degree, nationality, birth_year | id, degree, degree_source, min_gpa, min_ielts, eligible_nationalities, max_age` (test Task 4 đọc được cả chuỗi lẫn mảng);
- `function function function function 3.4 3.4 null 7 null ielts null`;
- `{"overall":"unknown","checks":[{"criterion":"degree","status":"pass","need":"Thạc sĩ","have":"Thạc sĩ"},{"criterion":"gpa","status":"pass","need":"3.2/4","have":"3.4/4"},{"criterion":"ielts","status":"pass","need":"6.5","have":"7.0"},{"criterion":"nationality","status":"unknown","need":null,"have":"VN"},{"criterion":"maxAge","status":"unknown","need":null,"have":"sinh năm 2003"}]}`;
- `{"criterion":"degree","status":"unknown","need":"Mọi bậc học (chưa chắc, xem bài gốc)","have":"Thạc sĩ"}`;
- `0` (constants/eligibility.js không import gì).

**Nếu code Phần 2 khác giao diện trên, sửa Phần 3 theo Phần 2 thật** (không sửa Phần 2 trong nhánh này):

| Khác ở đâu | Sửa ở Phần 3 |
|---|---|
| Tên / giá trị `CRITERION`, `STATUS` khác | `constants/recommendChecks.js` (Task 4), `recommend.service.js` (`STATUS.FAIL`, `STATUS.UNKNOWN`), dữ liệu giả trong test Task 5 |
| `profiles.gpa` không còn lưu theo thang 4 (`toGpa4(8.5, 10)` vẫn ra 3.4 nhưng `gpa_scale` khác `'4.0'`) | `rankClient.#toProfile` (Task 2) gọi `toGpa4(profile.gpa, profile.gpa_scale)` |
| `certificateKey` / `toIelts` đổi tên hoặc dạng trả | `rankClient.#isSendable`, `#toCertificate` (Task 2) và test chứng chỉ của Task 2 |
| `evaluate` cần `today` kiểu khác `'YYYY-MM-DD'` | `recommend.service.#keepEligible` (Task 5) |
| `need` / `have` không phải chuỗi hoặc `null`, hoặc đổi định dạng (`3.2/4`, `7.0`) | `recommend.service.#checkText`, test `checks` của Task 5 |
| `constants/eligibility.js` import từ `constants/recommendChecks.js` | không được xảy ra; nếu có thì báo người dùng |

Ghi mọi chỗ đã sửa vào mô tả commit của task tương ứng.

---

### Task 1: Cấu hình, hằng số, zod response của dịch vụ AI

**Files:**
- Create: `backend/src/configs/rank.config.js`, `backend/src/constants/rank.js`, `backend/src/validations/rank.validation.js`, `backend/tests/contracts/helpers/fakeRankServer.js`
- Modify: `backend/.env.example` (thêm cuối file)
- Test: `backend/tests/contracts/rankValidation.contract.test.js`

- [ ] **Bước 1: Viết helper server AI giả (dùng cho mọi test của Phần 3)**

`backend/tests/contracts/helpers/fakeRankServer.js`:
```js
import http from 'node:http';
import { readFileSync } from 'node:fs';

// contracts/rank/ ở gốc repo: nguồn sự thật của hợp đồng BE ↔ AI
const CONTRACTS_DIR = new URL('../../../../contracts/rank/', import.meta.url);

/** Đọc một file mẫu hợp đồng, ví dụ readContract('rankResponse'). */
function readContract(name) {
  const text = readFileSync(new URL(`${name}.json`, CONTRACTS_DIR), 'utf8');
  return JSON.parse(text);
}

const INTERNAL_ERROR = { error: { code: 'INTERNAL_ERROR', message: 'Lỗi giả' } };
const WRONG_SHAPE = { version: '1', model: 'mock-1', results: [{ id: 'x', score: 2 }] };

// 'echo': trả mọi mục đã nhận, mục thứ i của lô được điểm 1 - i / số mục (mục đầu mỗi lô = 1), không lý do
function echoResults(body) {
  const pool = body.items || body.candidates || [];
  return pool.map((item, index) => ({ id: item.id, score: 1 - index / pool.length }));
}

function okBody(path) {
  if (path === '/health') return readContract('health');
  if (path === '/v1/similar') return readContract('similarResponse');
  return readContract('rankResponse');
}

function send(res, status, payload) {
  const text = typeof payload === 'string' ? payload : JSON.stringify(payload);
  res.writeHead(status, { 'content-type': 'application/json' });
  res.end(text);
}

// callIndex: thứ tự lời gọi /v1/* (tính lúc nhận, trước khi trả chậm), 1 là lời gọi đầu
function respond(state, req, res, body, callIndex) {
  const isHealth = req.url === '/health';
  if (isHealth) return send(res, 200, okBody(req.url));
  if (state.behavior === 'http500') return send(res, 500, INTERNAL_ERROR);
  if (state.behavior === 'failAfterFirst' && callIndex > 1) return send(res, 500, INTERNAL_ERROR);
  if (state.behavior === 'badJson') return send(res, 200, 'không phải JSON');
  if (state.behavior === 'wrongShape') return send(res, 200, WRONG_SHAPE);
  if (state.behavior === 'echo') return send(res, 200, { version: '1', model: 'echo-1', results: echoResults(body), skipped: [] });
  return send(res, 200, okBody(req.url));
}

/**
 * Server HTTP giả dịch vụ ai/, trả đúng file mẫu hợp đồng. Đổi `state.behavior` giữa các test:
 * 'ok' · 'echo' · 'http500' · 'failAfterFirst' · 'badJson' · 'wrongShape'; `state.delayMs` > 0 thì trả chậm.
 * Mọi request được ghi vào `state.requests` ({ path, headers, body }).
 */
async function startFakeRank() {
  const state = { behavior: 'ok', delayMs: 0, requests: [] };
  const server = http.createServer((req, res) => {
    const chunks = [];
    req.on('data', chunk => chunks.push(chunk));
    req.on('end', () => {
      const raw = Buffer.concat(chunks).toString('utf8');
      const body = raw ? JSON.parse(raw) : null;
      state.requests.push({ path: req.url, headers: req.headers, body });
      const callIndex = state.requests.filter(request => request.path !== '/health').length;
      const delay = req.url === '/health' ? 0 : state.delayMs;
      setTimeout(respond, delay, state, req, res, body, callIndex);
    });
  });
  await new Promise(resolve => {
    server.listen(0, '127.0.0.1', resolve);
  });
  const url = `http://127.0.0.1:${server.address().port}`;

  async function stop() {
    server.closeAllConnections();
    await new Promise(resolve => {
      server.close(resolve);
    });
  }

  function reset(behavior = 'ok', delayMs = 0) {
    state.behavior = behavior;
    state.delayMs = delayMs;
    state.requests.length = 0;
  }

  return { url, state, stop, reset };
}

/** Chờ tới khi check() đúng (lời gọi /health không được chờ nên tới sau). */
async function waitFor(check, timeoutMs = 2000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (check()) return;
    await new Promise(resolve => {
      setTimeout(resolve, 10);
    });
  }
  throw new Error('waitFor: hết thời gian chờ');
}

export { readContract, startFakeRank, waitFor };
```

- [ ] **Bước 2: Viết test (chưa có code)**

`backend/tests/contracts/rankValidation.contract.test.js`:
```js
import test from 'node:test';
import assert from 'node:assert/strict';

import { readContract } from './helpers/fakeRankServer.js';
import { rankResponseSchema, similarResponseSchema } from '~/validations/rank.validation.js';

test('zod parse được response mẫu của hợp đồng, giữ nguyên nội dung', () => {
  const rank = readContract('rankResponse');
  const similar = readContract('similarResponse');
  assert.deepEqual(rankResponseSchema.parse(rank), rank);
  assert.deepEqual(similarResponseSchema.parse(similar), similar);
});

test('zod bỏ trường lạ (strip): AI thêm trường mới không làm hỏng response', () => {
  const sample = readContract('rankResponse');
  const withExtra = { ...sample, extra: 1, results: [{ ...sample.results[0], debug: 'x' }] };
  const parsed = rankResponseSchema.parse(withExtra);
  assert.equal('extra' in parsed, false);
  assert.equal('debug' in parsed.results[0], false);
});
```

- [ ] **Bước 3: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/rankValidation.contract.test.js`
Kỳ vọng: FAIL, `ERR_MODULE_NOT_FOUND` cho `src/validations/rank.validation.js`.

- [ ] **Bước 4: Viết code**

`backend/src/constants/rank.js`:
```js
// Hằng số gọi dịch vụ xếp hạng ai/ (rankClient). Giới hạn khớp docs/rankContract.md và contracts/rank/

const RANK_API_VERSION = '1';
const RANK_PATH = Object.freeze({ RANK: '/v1/rank', SIMILAR: '/v1/similar', HEALTH: '/health' });
const RANK_DEFAULT_TIMEOUT_MS = 8000;

// AI nhận tối đa 200 mục mỗi lần (vượt thì 413): BE chia lô rồi gộp theo score
const RANK_BATCH_SIZE = 200;
// items[].text = title · summary · field_of_study, tối đa 2.000 ký tự; experience / bio tối đa 1.000 ký tự
const RANK_TEXT_MAX_CHARS = 2000;
const RANK_PROFILE_TEXT_MAX_CHARS = 1000;
const RANK_TEXT_SEPARATOR = ' · ';

// kind của lý do: AI dùng cả ba; phương án 0 (luật) dùng field cho "khớp mục tiêu", requirement cho "điều kiện, hạn nộp"
const RANK_REASON_KIND = Object.freeze({ FIELD: 'field', EXPERIENCE: 'experience', REQUIREMENT: 'requirement' });
const RANK_REASON_KINDS = Object.freeze(Object.values(RANK_REASON_KIND));
const RANK_MAX_REASONS = 3;
const RANK_SKIP_CODES = Object.freeze(['NO_TEXT', 'TOO_LONG']);

// Lý do trả null, ghi vào log cảnh báo (không kèm nội dung hồ sơ)
const RANK_FAIL_REASON = Object.freeze({
  TIMEOUT: 'timeout',
  NETWORK: 'network',
  HTTP: 'http',
  INVALID_JSON: 'invalidJson',
  INVALID_RESPONSE: 'invalidResponse',
});
const RANK_TIMEOUT_ERROR_NAMES = Object.freeze(['TimeoutError', 'AbortError']);
const RANK_LOG_PREFIX = '[Rank]';

export {
  RANK_API_VERSION, RANK_PATH, RANK_DEFAULT_TIMEOUT_MS,
  RANK_BATCH_SIZE, RANK_TEXT_MAX_CHARS, RANK_PROFILE_TEXT_MAX_CHARS, RANK_TEXT_SEPARATOR,
  RANK_REASON_KIND, RANK_REASON_KINDS, RANK_MAX_REASONS, RANK_SKIP_CODES,
  RANK_FAIL_REASON, RANK_TIMEOUT_ERROR_NAMES, RANK_LOG_PREFIX,
};
```

`backend/src/configs/rank.config.js`:
```js
import { RANK_DEFAULT_TIMEOUT_MS } from '~/constants/rank.js';

// Dịch vụ xếp hạng ai/ (docs/rankContract.md). Hàm, không phải hằng số: test và Railway đổi env là có tác dụng ngay

function getRankUrl() {
  const url = process.env.RANK_URL || '';
  return url.replace(/\/+$/, '');
}

function getRankKey() {
  return process.env.RANK_KEY || '';
}

function getRankTimeoutMs() {
  const ms = Number(process.env.RANK_TIMEOUT_MS);
  return ms > 0 ? ms : RANK_DEFAULT_TIMEOUT_MS;
}

// Mặc định tắt: chỉ gọi AI khi RANK_ENABLED=true và có RANK_URL. Đặt false trên Railway là tắt khẩn cấp, không cần build
function isRankEnabled() {
  return process.env.RANK_ENABLED === 'true' && Boolean(getRankUrl());
}

export { getRankUrl, getRankKey, getRankTimeoutMs, isRankEnabled };
```

`backend/src/validations/rank.validation.js`:
```js
import { z } from 'zod';

import { RANK_API_VERSION, RANK_REASON_KINDS, RANK_MAX_REASONS, RANK_SKIP_CODES } from '~/constants/rank.js';

// Response của ai/ (mẫu: contracts/rank/rankResponse.json, similarResponse.json).
// z.object mặc định strip: trường mới AI thêm sau (luôn tùy chọn) bị bỏ, không làm hỏng response

const scoreSchema = z.number().min(0).max(1);

const reasonSchema = z.object({
  kind: z.enum(RANK_REASON_KINDS),
  text: z.string().min(1),
});

const rankResultSchema = z.object({
  id: z.string().min(1),
  score: scoreSchema,
  reasons: z.array(reasonSchema).max(RANK_MAX_REASONS).optional(),
});

const skippedSchema = z.object({
  id: z.string().min(1),
  code: z.enum(RANK_SKIP_CODES),
});

const rankResponseSchema = z.object({
  version: z.literal(RANK_API_VERSION),
  model: z.string().min(1),
  results: z.array(rankResultSchema),
  skipped: z.array(skippedSchema).default([]),
});

const similarResponseSchema = z.object({
  version: z.literal(RANK_API_VERSION),
  model: z.string().min(1),
  results: z.array(z.object({ id: z.string().min(1), score: scoreSchema })),
});

export { rankResponseSchema, similarResponseSchema };
```

Thêm vào cuối `backend/.env.example`:
```
# ─────────────────────────────────────────
# Dịch vụ xếp hạng AI (ai/, docs/rankContract.md). Tắt (mặc định) thì gợi ý chấm theo luật (phương án 0).
# Chạy ai/ ở local: cd ai && RANK_KEY=dev-key uv run uvicorn app.main:create_app_from_env --factory --port 8011
# ─────────────────────────────────────────
RANK_ENABLED=false
RANK_URL=http://127.0.0.1:8011
RANK_KEY=dev-key
RANK_TIMEOUT_MS=8000
```

- [ ] **Bước 5: Chạy, kỳ vọng PASS**

Run: lệnh ở Bước 3, rồi `npm run lint`.
Kỳ vọng: `2 passed`; lint `0 errors`.

- [ ] **Bước 6: Commit**

```bash
git add backend/src/configs/rank.config.js backend/src/constants/rank.js backend/src/validations/rank.validation.js backend/.env.example backend/tests/contracts/helpers/fakeRankServer.js backend/tests/contracts/rankValidation.contract.test.js
git commit -m "feat: cấu hình, hằng số và zod response của dịch vụ xếp hạng AI"
```

---

### Task 2: `rankClient`: dựng request, chia lô, trả `null` khi lỗi

**Files:**
- Create: `backend/src/services/rankClient.js`
- Test: `backend/tests/contracts/rankClient.contract.test.js`

- [ ] **Bước 1: Viết test**

`backend/tests/contracts/rankClient.contract.test.js`:
```js
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';

import { readContract, startFakeRank, waitFor } from './helpers/fakeRankServer.js';

const { default: rankClient } = await import('~/services/rankClient.js');

// Hồ sơ cố định (bản ghi thô như recommend.model trả) → phải dựng ra đúng contracts/rank/rankRequest.json
const PROFILE_ROW = {
  current_degree: 'Bachelor', major: 'computer science',
  target_degree: 'Master', target_major: 'data science', target_country: 'GB', target_intake: '2027-09',
  gpa: 3.4, gpa_scale: '4.0', nationality: 'VN', birth_year: 2003, english_level: 'IELTS 7.0',
  certificates: [{ type: 'IELTS', score: 7 }, { type: 'CEFR', level: 'C1' }],
  experience: '2 năm làm backend; phân tích dữ liệu y tế',
  bio: 'Muốn học sâu về khoa học dữ liệu',
};
const CHEVENING = {
  id: '00000000-0000-4000-8000-000000000001', title: 'Chevening Scholarship',
  summary: 'Master in data science and backend engineering', field_of_study: 'computer science',
  min_gpa: 3.2, min_ielts: 6.5, degree: 'Master',
};
const ERASMUS = {
  id: '00000000-0000-4000-8000-000000000002', title: 'Erasmus Mundus Joint Master in Public Health',
  summary: null, field_of_study: 'public health data', min_gpa: null, min_ielts: 7.5, degree: 'Master',
};
const COMMONWEALTH = {
  id: '00000000-0000-4000-8000-000000000004', title: 'Commonwealth Master in Data Science',
  summary: null, field_of_study: 'computer science', min_gpa: null, min_ielts: null, degree: 'Master',
};

let fake;
before(async () => {
  fake = await startFakeRank();
});
after(async () => {
  await fake.stop();
});

const RANK_ENV_KEYS = ['RANK_ENABLED', 'RANK_URL', 'RANK_KEY', 'RANK_TIMEOUT_MS'];

// Bật AI trỏ vào server giả; trả lại env cũ sau test
function useRank(t, overrides = {}) {
  const saved = Object.fromEntries(RANK_ENV_KEYS.map(key => [key, process.env[key]]));
  Object.assign(process.env, { RANK_ENABLED: 'true', RANK_URL: fake.url, RANK_KEY: 'test-rank-key', RANK_TIMEOUT_MS: '2000' }, overrides);
  t.after(() => {
    for (const key of RANK_ENV_KEYS) {
      if (saved[key] === undefined) delete process.env[key];
      else process.env[key] = saved[key];
    }
  });
}

const rankCalls = () => fake.state.requests.filter(request => request.path !== '/health');
const healthCalls = () => fake.state.requests.filter(request => request.path === '/health');

test('rank: từ hồ sơ cố định dựng đúng rankRequest.json, gửi khóa nội bộ + request-id, trả kết quả mẫu', async t => {
  useRank(t);
  fake.reset();
  const result = await rankClient.rank(PROFILE_ROW, [CHEVENING, ERASMUS], 20);

  const expected = readContract('rankRequest');
  const [call] = rankCalls();
  assert.equal(call.path, '/v1/rank');
  assert.deepEqual(call.body.profile, expected.profile);
  // Mục thứ 3 của file mẫu (text rỗng) là ca biên viết tay cho AI: BE luôn có title nên không dựng ra được
  assert.deepEqual(call.body.items, expected.items.slice(0, 2));
  assert.deepEqual(call.body.options, expected.options);
  assert.equal(call.headers['x-internal-key'], 'test-rank-key');
  assert.match(call.headers['x-request-id'], /^[0-9a-f-]{36}$/);

  const response = readContract('rankResponse');
  assert.deepEqual(result, { model: 'mock-1', results: response.results, skipped: response.skipped });
});

test('similar: dựng đúng similarRequest.json và trả kết quả mẫu', async t => {
  useRank(t);
  fake.reset();
  const result = await rankClient.similar(CHEVENING, [ERASMUS, COMMONWEALTH], 6);

  const [call] = rankCalls();
  assert.equal(call.path, '/v1/similar');
  assert.deepEqual(call.body, readContract('similarRequest'));
  assert.deepEqual(result, { model: 'mock-1', results: readContract('similarResponse').results });
});

test('rank: experience / bio qua removeContactInfo và cắt còn 1.000 ký tự; text học bổng tối đa 2.000 ký tự', async t => {
  useRank(t);
  fake.reset();
  const profile = { ...PROFILE_ROW, experience: `Liên hệ ban@example.com ${'x'.repeat(1500)}`, bio: 'Zalo 0912345678' };
  const longRow = { ...CHEVENING, summary: 'y'.repeat(3000) };
  await rankClient.rank(profile, [longRow], 20);

  const [call] = rankCalls();
  assert.equal(call.body.profile.experience.length, 1000);
  assert.doesNotMatch(call.body.profile.experience, /ban@example\.com/);
  assert.doesNotMatch(call.body.profile.bio, /0912345678/);
  assert.equal(call.body.items[0].text.length, 2000);
});

test('rank: chứng chỉ gửi đi theo tên loại của xét điều kiện; bỏ chứng chỉ chỉ có mức và điểm không quy đổi được', async t => {
  useRank(t);
  fake.reset();
  const certificates = [
    { type: 'IELTS Academic', score: 7.5 },
    { type: 'TOEFL iBT', score: 5 },
    { type: 'TOEIC', score: 800 },
    { type: 'PTE Academic', score: 65 },
    { type: 'CEFR', level: 'B2' },
  ];
  await rankClient.rank({ ...PROFILE_ROW, certificates }, [CHEVENING], 20);

  const [call] = rankCalls();
  const expected = [{ type: 'ielts', score: 7.5 }, { type: 'toeic', score: 800 }, { type: 'pte academic', score: 65 }];
  assert.deepEqual(call.body.profile.certificates, expected);
});

test('chia lô 200 rồi gộp theo score giảm dần (bằng điểm thì theo id), cắt theo limit', async t => {
  useRank(t);
  fake.reset('echo');
  const rows = Array.from({ length: 450 }, (_, index) => ({ ...ERASMUS, id: `s${String(index).padStart(3, '0')}` }));
  const result = await rankClient.rank(PROFILE_ROW, rows, 5);

  assert.deepEqual(rankCalls().map(call => call.body.items.length).sort(), [200, 200, 50]);
  // Mục đầu mỗi lô cùng điểm 1 → xếp theo id; kế đó là mục thứ hai của hai lô 200 (0.995) trước lô 50 (0.98)
  assert.deepEqual(result.results.map(item => item.id), ['s000', 's200', 's400', 's001', 's201']);
  assert.equal(result.model, 'echo-1');
});

test('một lô lỗi thì trả null cho cả lần gọi', async t => {
  useRank(t);
  fake.reset('failAfterFirst');
  const rows = Array.from({ length: 250 }, (_, index) => ({ ...ERASMUS, id: `s${String(index).padStart(3, '0')}` }));
  t.mock.method(console, 'warn', () => null);
  assert.equal(await rankClient.rank(PROFILE_ROW, rows, 5), null);
});

test('RANK_ENABLED khác "true" hoặc thiếu RANK_URL: trả null, không gọi mạng', async t => {
  useRank(t, { RANK_ENABLED: 'false' });
  fake.reset();
  assert.equal(await rankClient.rank(PROFILE_ROW, [CHEVENING], 20), null);
  assert.equal(await rankClient.similar(CHEVENING, [ERASMUS], 6), null);
  process.env.RANK_ENABLED = 'true';
  process.env.RANK_URL = '';
  assert.equal(await rankClient.rank(PROFILE_ROW, [CHEVENING], 20), null);
  assert.equal(fake.state.requests.length, 0);
});

const FAILURES = [
  { name: 'quá thời gian (AbortSignal)', behavior: 'ok', delayMs: 300, env: { RANK_TIMEOUT_MS: '50' }, reason: 'timeout' },
  { name: 'HTTP 500', behavior: 'http500', delayMs: 0, env: {}, reason: 'http_500' },
  { name: 'response sai zod', behavior: 'wrongShape', delayMs: 0, env: {}, reason: 'invalidResponse' },
  { name: 'body không phải JSON', behavior: 'badJson', delayMs: 0, env: {}, reason: 'invalidJson' },
];

for (const failure of FAILURES) {
  test(`${failure.name}: rank và similar trả null, ghi 1 dòng log không lộ hồ sơ, gọi /health`, async t => {
    useRank(t, failure.env);
    fake.reset(failure.behavior, failure.delayMs);
    const warn = t.mock.method(console, 'warn', () => null);

    assert.equal(await rankClient.rank(PROFILE_ROW, [CHEVENING], 20), null);
    assert.equal(await rankClient.similar(CHEVENING, [ERASMUS], 6), null);

    assert.equal(warn.mock.callCount(), 2);
    const line = warn.mock.calls[0].arguments.join(' ');
    assert.match(line, new RegExp(failure.reason));
    assert.match(line, /request-id [0-9a-f-]{36}/);
    for (const secret of [PROFILE_ROW.experience, PROFILE_ROW.bio, PROFILE_ROW.target_major, CHEVENING.title]) {
      assert.equal(line.includes(secret), false, `log lộ "${secret}"`);
    }
    await waitFor(() => healthCalls().length === 2);
  });
}

test('không kết nối được (sai cổng): trả null', async t => {
  useRank(t, { RANK_URL: 'http://127.0.0.1:9' });
  const warn = t.mock.method(console, 'warn', () => null);
  assert.equal(await rankClient.rank(PROFILE_ROW, [CHEVENING], 20), null);
  assert.match(warn.mock.calls[0].arguments[0], /network/);
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/rankClient.contract.test.js`
Kỳ vọng: FAIL, `ERR_MODULE_NOT_FOUND` cho `src/services/rankClient.js`.

- [ ] **Bước 3: Viết code**

`backend/src/services/rankClient.js`:
```js
import { createHash, randomUUID } from 'node:crypto';

import removeContactInfo from '~/utils/removeContactInfo.js';
import { toGpa4, toIelts, certificateKey } from '~/utils/eligibility.js';
import { getRankUrl, getRankKey, getRankTimeoutMs, isRankEnabled } from '~/configs/rank.config.js';
import { rankResponseSchema, similarResponseSchema } from '~/validations/rank.validation.js';
import { RECOMMEND_ANY_DEGREE } from '~/constants/recommend.js';
import {
  RANK_PATH, RANK_BATCH_SIZE, RANK_TEXT_MAX_CHARS, RANK_PROFILE_TEXT_MAX_CHARS, RANK_TEXT_SEPARATOR,
  RANK_FAIL_REASON, RANK_TIMEOUT_ERROR_NAMES, RANK_LOG_PREFIX,
} from '~/constants/rank.js';

/**
 * Chỗ duy nhất của BE biết dịch vụ xếp hạng ai/ (docs/rankContract.md): dựng request, chia lô, timeout,
 * khóa nội bộ, kiểm response bằng zod. Lỗi gì cũng trả null để nơi gọi chấm theo luật (phương án 0).
 */
class RankClient {
  /** Xếp hạng học bổng cho một hồ sơ (bản ghi thô). Trả { model, results, skipped } hoặc null. */
  async rank(profile, scholarships, limit) {
    if (!isRankEnabled()) return null;

    const rankProfile = this.#toProfile(profile);
    const items = scholarships.map(row => this.#toItem(row));
    const toBody = batch => ({ profile: rankProfile, items: batch, options: { limit, explain: true } });
    const pages = await this.#postInBatches(RANK_PATH.RANK, items, toBody, rankResponseSchema);
    if (!pages) return null;

    const results = this.#mergeByScore(pages.flatMap(page => page.results), limit);
    const skipped = pages.flatMap(page => page.skipped);
    return { model: pages[0]?.model ?? null, results, skipped };
  }

  /** Học bổng gần với `scholarship` trong `candidates`. Trả { model, results } hoặc null. */
  async similar(scholarship, candidates, limit) {
    if (!isRankEnabled()) return null;

    const item = this.#toSimilarItem(scholarship);
    const pool = candidates.map(row => this.#toSimilarItem(row));
    const toBody = batch => ({ item, candidates: batch, options: { limit } });
    const pages = await this.#postInBatches(RANK_PATH.SIMILAR, pool, toBody, similarResponseSchema);
    if (!pages) return null;

    const results = this.#mergeByScore(pages.flatMap(page => page.results), limit);
    return { model: pages[0]?.model ?? null, results };
  }

  // profiles.gpa đã lưu theo thang 4 (profile.service quy đổi trước khi lưu, R33) nên toGpa4 không cần thang
  #toProfile(profile) {
    return {
      current: { degree: this.#lower(profile.current_degree), field: profile.major ?? null },
      target: {
        degree: this.#lower(profile.target_degree),
        field: profile.target_major ?? null,
        country: profile.target_country ?? null,
        intake: profile.target_intake ?? null,
      },
      gpa4: toGpa4(profile.gpa),
      nationality: profile.nationality ?? null,
      birthYear: profile.birth_year ?? null,
      certificates: this.#toCertificates(profile.certificates),
      experience: this.#cleanText(profile.experience),
      bio: this.#cleanText(profile.bio),
    };
  }

  #lower(value) {
    return value ? value.toLowerCase() : null;
  }

  // Bỏ email, SĐT, link trước khi gửi ra ngoài; họ tên, tên công ty có thể còn sót (giới hạn đã biết của R17)
  #cleanText(value) {
    if (!value) return null;
    const cleaned = removeContactInfo(value);
    return cleaned.slice(0, RANK_PROFILE_TEXT_MAX_CHARS);
  }

  // Hợp đồng chỉ nhận chứng chỉ có điểm, loại viết thường (ielts, toefl…). Chứng chỉ chỉ có mức (CEFR B1) bị bỏ
  #toCertificates(certificates) {
    const list = Array.isArray(certificates) ? certificates : [];
    const sendable = list.filter(certificate => this.#isSendable(certificate));
    return sendable.map(certificate => this.#toCertificate(certificate));
  }

  // IELTS / TOEFL / TOEIC chỉ gửi khi toIelts quy đổi được: điểm ngoài thang hay TOEFL ≤ 6 (chưa rõ thang) thì AI dễ đọc nhầm
  #isSendable({ type, score }) {
    if (typeof score !== 'number') return false;
    const key = certificateKey(type);
    return key === null || toIelts(type, score) !== null;
  }

  // "IELTS Academic", "TOEFL iBT" → ielts, toefl (cùng tên loại với xét điều kiện); loại khác chỉ viết thường
  #toCertificate({ type, score }) {
    const key = certificateKey(type);
    return { type: key ?? String(type).toLowerCase(), score };
  }

  // Không gửi description: dài, lẫn rác cào, rủi ro prompt injection
  #toText(row) {
    const parts = [row.title, row.summary, row.field_of_study].filter(Boolean);
    const joined = parts.join(RANK_TEXT_SEPARATOR);
    return joined.slice(0, RANK_TEXT_MAX_CHARS);
  }

  #toSimilarItem(row) {
    const text = this.#toText(row);
    const contentHash = createHash('sha256').update(text).digest('hex');
    return { id: row.id, contentHash, title: row.title, text };
  }

  #toItem(row) {
    const item = this.#toSimilarItem(row);
    return { ...item, requirements: this.#toRequirements(row) };
  }

  // Thiếu thì bỏ trường. 0 không phải yêu cầu (C18); 'Any' là nhận mọi bậc
  #toRequirements(row) {
    const requirements = {};
    if (row.min_gpa) requirements.minGpa4 = Number(row.min_gpa);
    if (row.min_ielts) requirements.minIelts = Number(row.min_ielts);
    if (row.degree && row.degree !== RECOMMEND_ANY_DEGREE) requirements.degrees = [row.degree.toLowerCase()];
    return requirements;
  }

  #chunk(items) {
    const batches = [];
    for (let start = 0; start < items.length; start += RANK_BATCH_SIZE) {
      batches.push(items.slice(start, start + RANK_BATCH_SIZE));
    }
    return batches;
  }

  // Điểm tuyệt đối thang 0–1 nên gộp được giữa các lô; bằng điểm thì xếp theo id như AI
  #mergeByScore(results, limit) {
    const sorted = [...results].sort((a, b) => this.#byScoreThenId(a, b));
    return sorted.slice(0, limit);
  }

  #byScoreThenId(a, b) {
    if (a.score !== b.score) return b.score - a.score;
    return a.id < b.id ? -1 : 1;
  }

  // Một lô lỗi là bỏ cả lần gọi: ghép nửa kết quả AI với nửa kết quả luật thì điểm không so được
  async #postInBatches(path, pool, toBody, schema) {
    const requestId = randomUUID();
    const batches = this.#chunk(pool);
    const calls = batches.map(batch => this.#post(path, toBody(batch), schema, requestId));
    const responses = await Promise.all(calls);

    const failed = responses.find(response => !response.ok);
    if (failed) {
      this.#reportFailure(path, failed.reason, requestId);
      return null;
    }

    return responses.map(response => response.data);
  }

  // Bắt lỗi ở đây là có xử lý tiếp: quá giờ, mất mạng, JSON hỏng đều rơi về phương án 0
  async #post(path, body, schema, requestId) {
    const headers = { 'content-type': 'application/json', 'x-internal-key': getRankKey(), 'x-request-id': requestId };
    const signal = AbortSignal.timeout(getRankTimeoutMs());
    const init = { method: 'POST', headers, body: JSON.stringify(body), signal };

    try {
      const response = await fetch(`${getRankUrl()}${path}`, init);
      if (!response.ok) return { ok: false, reason: `${RANK_FAIL_REASON.HTTP}_${response.status}` };

      const json = await response.json();
      const parsed = schema.safeParse(json);
      if (!parsed.success) return { ok: false, reason: RANK_FAIL_REASON.INVALID_RESPONSE };

      return { ok: true, data: parsed.data };
    } catch (error) {
      return { ok: false, reason: this.#errorReason(error) };
    }
  }

  #errorReason(error) {
    if (RANK_TIMEOUT_ERROR_NAMES.includes(error.name)) return RANK_FAIL_REASON.TIMEOUT;
    if (error instanceof SyntaxError) return RANK_FAIL_REASON.INVALID_JSON;
    return RANK_FAIL_REASON.NETWORK;
  }

  // Chỉ ghi đường dẫn, lý do, request-id: không ghi hồ sơ hay nội dung học bổng
  #reportFailure(path, reason, requestId) {
    console.warn(`${RANK_LOG_PREFIX} ${path} lỗi (${reason}), request-id ${requestId}: dùng phương án 0`);
    this.#wakeUp(requestId);
  }

  // Space HF ngủ thì lần gọi đầu thất bại: gọi /health không chờ để đánh thức, lỗi của lời gọi này bỏ qua
  #wakeUp(requestId) {
    const init = { headers: { 'x-request-id': requestId }, signal: AbortSignal.timeout(getRankTimeoutMs()) };
    const ping = fetch(`${getRankUrl()}${RANK_PATH.HEALTH}`, init);
    ping.then(response => response.arrayBuffer()).catch(() => null);
  }
}

export default new RankClient();
```

`toGpa4`, `toIelts`, `certificateKey` lấy từ `utils/eligibility.js` của Phần 2 (nơi quy đổi duy nhất, thiết kế 4.1). `profiles.gpa` đã lưu theo thang 4 nên `toGpa4(profile.gpa)` không truyền thang (cùng cách `eligibility.service.#gpa`). File dài 199 dòng: thêm gì nữa thì tách `#toProfile` / chứng chỉ ra file riêng trước.

- [ ] **Bước 4: Chạy, kỳ vọng PASS**

Run: lệnh ở Bước 2, rồi `npm run lint`.
Kỳ vọng: `12 passed`; lint `0 errors` (có thêm 1 cảnh báo `no-console` ở `console.warn`, giống các service khác; tổng cảnh báo 45 → 46).

- [ ] **Bước 5: Thử với dịch vụ `ai/` thật (mock), rồi tắt**

Terminal 1:
```bash
cd /Users/hosynguyen/sgPart3/ai && RANK_KEY=dev-key uv run uvicorn app.main:create_app_from_env --factory --port 8011
```

Terminal 2:
```bash
cd /Users/hosynguyen/sgPart3/backend
curl -s http://127.0.0.1:8011/health
RANK_ENABLED=true RANK_URL=http://127.0.0.1:8011 RANK_KEY=dev-key node --import ./register.js --input-type=module -e "
const { default: rankClient } = await import('~/services/rankClient.js');
const profile = { current_degree: 'Bachelor', major: 'computer science', target_degree: 'Master', target_major: 'data science', target_country: 'GB', target_intake: '2027-09', gpa: 3.4, gpa_scale: '4.0', nationality: 'VN', birth_year: 2003, certificates: [{ type: 'IELTS', score: 7 }], experience: '2 năm làm backend; phân tích dữ liệu y tế', bio: 'Muốn học sâu về khoa học dữ liệu' };
const chevening = { id: '00000000-0000-4000-8000-000000000001', title: 'Chevening Scholarship', summary: 'Master in data science and backend engineering', field_of_study: 'computer science', min_gpa: 3.2, min_ielts: 6.5, degree: 'Master' };
const erasmus = { id: '00000000-0000-4000-8000-000000000002', title: 'Erasmus Mundus Joint Master in Public Health', summary: null, field_of_study: 'public health data', min_gpa: null, min_ielts: 7.5, degree: 'Master' };
console.log(JSON.stringify(await rankClient.rank(profile, [chevening, erasmus], 20)));
process.env.RANK_KEY = 'sai-khoa';
console.log(await rankClient.rank(profile, [chevening], 20));
"
```

Kỳ vọng:
- `{"ok":true,"model":"mock-1","ready":true}`;
- dòng 2 trùng `results` của `contracts/rank/rankResponse.json` (điểm `0.2981`, `0.0833`), `skipped: []`;
- dòng 3: `[Rank] /v1/rank lỗi (http_401), request-id …: dùng phương án 0` rồi `null`; log ở terminal 1 có `GET /health` cùng request-id.

Tắt server ở terminal 1 (Ctrl+C), kiểm `curl -s -m 2 http://127.0.0.1:8011/health || echo "đã tắt"` in `đã tắt`.

- [ ] **Bước 6: Commit**

```bash
git add backend/src/services/rankClient.js backend/tests/contracts/rankClient.contract.test.js
git commit -m "feat: rankClient gọi dịch vụ xếp hạng, chia lô 200, trả null khi tắt / lỗi / quá giờ"
```

---

### Task 3: Lý do của phương án 0 thành `{ kind, text }`

**Files:**
- Modify: `backend/src/services/recommendMatch.service.js`
- Test: `backend/tests/contracts/recommendMatch.contract.test.js`

- [ ] **Bước 1: Sửa test cũ và thêm test mới**

Trong `recommendMatch.contract.test.js`, thay:
```js
  assert.ok(fit.reasons.some((r) => r.includes('Bậc học Master')));
```
bằng:
```js
  assert.ok(fit.reasons.some((r) => r.kind === 'requirement' && r.text.includes('Bậc học Master')));
```

Thay:
```js
  assert.ok(fit.reasons.some(reason => reason.startsWith('Lưu ý') && reason.includes('PhD')));
```
bằng:
```js
  assert.ok(fit.reasons.some(reason => reason.text.startsWith('Lưu ý') && reason.text.includes('PhD')));
```

Thêm cuối file:
```js

test('lý do có dạng { kind, text } như AI: điều kiện là requirement, khớp mục tiêu là field', () => {
  const fit = recommendMatchService.ruleFit(PROFILE, SCHOLARSHIP);
  const semantic = recommendMatchService.semanticFit({ ...PROFILE, intent_summary: 'Computer Science' }, SCHOLARSHIP);
  assert.ok(fit.reasons.every((reason) => ['field', 'requirement'].includes(reason.kind) && reason.text.length > 0));
  assert.ok(fit.reasons.some((reason) => reason.kind === 'field' && reason.text.includes('Japan')));
  assert.equal(semantic.reason.kind, 'field');
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/recommendMatch.contract.test.js`
Kỳ vọng: 3 test FAIL (`Cannot read properties of undefined (reading 'includes')` / `startsWith`, và `semantic.reason.kind` là `undefined`).

- [ ] **Bước 3: Sửa code**

Trong `recommendMatch.service.js`:

1. Sau dòng import `~/constants/recommend.js` thêm:
```js
import { RANK_REASON_KIND } from '~/constants/rank.js';
```
2. Sau dòng `const SEMANTIC_WEIGHTS = …;` thêm:
```js
// Lý do cùng dạng { kind, text } với AI: field = khớp mục tiêu (ngành, quốc gia, nội dung), requirement = điều kiện, hạn nộp
const { FIELD, REQUIREMENT } = RANK_REASON_KIND;
```
3. Đổi từng `fit.reasons.push(…)` (8 chỗ, chữ giữ nguyên):

| Method | Thay bằng |
|---|---|
| `#academic` | ``fit.reasons.push({ kind: REQUIREMENT, text: `GPA ${profile.gpa} đạt yêu cầu tối thiểu ${scholarship.min_gpa}` });`` |
| `#degree` (Any) | `fit.reasons.push({ kind: REQUIREMENT, text: 'Bậc học linh hoạt với mục tiêu của bạn' });` |
| `#degree` (same) | ``fit.reasons.push({ kind: REQUIREMENT, text: `Bậc học ${scholarship.degree} phù hợp` });`` |
| `#degreeMismatch` | ``fit.reasons.push({ kind: REQUIREMENT, text: `Lưu ý: tin có vẻ dành cho bậc ${scholarship.degree}, hãy kiểm tra bài gốc` });`` |
| `#country` | ``fit.reasons.push({ kind: FIELD, text: `Quốc gia ${scholarship.country} trùng với mục tiêu` });`` |
| `#field` | ``if (fit.breakdown.field >= 0.5) fit.reasons.push({ kind: FIELD, text: `Ngành ${scholarship.field_of_study} liên quan đến mục tiêu học tập` });`` |
| `#language` | ``fit.reasons.push({ kind: REQUIREMENT, text: `IELTS ${userIelts} đạt yêu cầu tối thiểu ${scholarship.min_ielts}` });`` |
| `#timing` | ``fit.reasons.push({ kind: REQUIREMENT, text: `Còn ${daysLeft} ngày đến hạn nộp` });`` |

`fit.blockers.push(…)` giữ nguyên chuỗi.

4. Đổi tên `#semanticReason` hiện có thành `#semanticText` (thân giữ nguyên) và thêm ngay sau nó:
```js
  #semanticReason(signals, score) {
    const text = this.#semanticText(signals, score);
    return text ? { kind: FIELD, text } : null;
  }
```

- [ ] **Bước 4: Chạy, kỳ vọng PASS**

Run: lệnh ở Bước 2, rồi `npm run test:contract 2>&1 | tail -8` và `wc -l src/services/recommendMatch.service.js`.
Kỳ vọng: `recommendMatch` 11 passed; toàn bộ `fail 0`, tổng = N0 + 13 (2 của Task 1, 11 của Task 2) + 1; file ≤ 200 dòng (bản thử: 189).

Ghi chú: commit này để `POST /recommend` tạm trả lý do là object (trang cũ lỗi) cho tới Task 5. PR merge cả nhánh nên `dev` không bao giờ ở trạng thái đó; không chạy `test:integration` giữa Task 3 và Task 5.

- [ ] **Bước 5: Commit**

```bash
git add backend/src/services/recommendMatch.service.js backend/tests/contracts/recommendMatch.contract.test.js
git commit -m "refactor: lý do gợi ý theo luật có dạng { kind, text } như AI"
```

---

### Task 4: Hằng số gợi ý, dòng "Cần kiểm tra", cột của model

**Files:**
- Modify: `backend/src/constants/recommend.js`, `backend/src/models/recommend.model.js`
- Create: `backend/src/constants/recommendChecks.js`
- Test: `backend/tests/contracts/recommendModel.contract.test.js`

- [ ] **Bước 1: Viết test**

`backend/tests/contracts/recommendModel.contract.test.js`:
```js
import test, { mock } from 'node:test';
import assert from 'node:assert/strict';

import { mockSupabase, srcUrl } from './helpers/mockService.js';
import { ELIGIBILITY_PROFILE_COLUMNS, ELIGIBILITY_SCHOLARSHIP_COLUMNS } from '~/constants/eligibility.js';
import { openDeadlineSql } from '~/utils/deadline.js';

const sqlCalls = [];
mock.module(srcUrl('configs/database.config.js'), {
  namedExports: {
    query: async sql => {
      sqlCalls.push(sql);
      return { rows: [] };
    },
  },
});
const supabaseRef = mockSupabase();
const { default: recommendModel } = await import('~/models/recommend.model.js');

// Phần 2 có thể khai danh sách cột là mảng hoặc chuỗi "a, b": đọc được cả hai
const toColumnList = columns => (Array.isArray(columns) ? columns : columns.split(',')).map(column => column.trim());

// Supabase giả ghi lại cột đã select của từng bảng
function recordingSupabase() {
  const selected = {};
  supabaseRef.current = {
    from: table => {
      const builder = {
        select: columns => {
          selected[table] = columns;
          return builder;
        },
        eq: () => builder,
        maybeSingle: async () => ({ data: {}, error: null }),
        then: resolve => resolve({ data: [], error: null }),
      };
      return builder;
    },
  };
  return selected;
}

test('findCandidates: SELECT đủ cột eligibility.service cần, và cột dựng text gửi AI', async () => {
  await recommendModel.findCandidates();
  const sql = sqlCalls.at(-1);
  for (const column of [...toColumnList(ELIGIBILITY_SCHOLARSHIP_COLUMNS), 'title', 'summary', 'field_of_study']) {
    assert.match(sql, new RegExp(`\\b${column}\\b`), `thiếu cột ${column}`);
  }
  assert.doesNotMatch(sql, /SELECT \*/i);
});

test('findSimilarCandidates: học bổng đang mở, còn hạn theo ngày VN (luật chung utils/deadline.js); hạn dạng YYYY-MM-DD; không SELECT *', async () => {
  await recommendModel.findSimilarCandidates();
  const sql = sqlCalls.at(-1);
  assert.match(sql, /is_active = true/);
  assert.ok(sql.includes(openDeadlineSql('scholarships.deadline')), 'lọc hạn bằng openDeadlineSql');
  assert.doesNotMatch(sql, />= now\(\)/, 'so với now() ẩn học bổng từ 07:00 ngày hạn');
  assert.match(sql, /to_char\(deadline, 'YYYY-MM-DD'\) AS deadline/);
  assert.doesNotMatch(sql, /SELECT \*/i);
});

test('findProfileByUserId: SELECT đủ cột hồ sơ eligibility.service cần', async () => {
  const selected = recordingSupabase();
  await recommendModel.findProfileByUserId('u1');
  const profileColumns = toColumnList(selected.profiles);
  for (const column of toColumnList(ELIGIBILITY_PROFILE_COLUMNS)) {
    assert.ok(profileColumns.includes(column), `thiếu cột ${column}`);
  }
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/recommendModel.contract.test.js`
Kỳ vọng: test 2 FAIL (`recommendModel.findSimilarCandidates is not a function`). Test 1 và 3 phải PASS ngay (đây là lưới bắt lệch với Phần 2). Nếu test 1 FAIL vì thiếu cột: thêm cột đó vào SQL của `findCandidates` (cột số thì ép `::float8` như `min_gpa`). Nếu test 3 FAIL: **không** thêm vào `PROFILE_UPDATABLE_FIELDS` (đó là danh sách cột được ghi qua `PUT /profile`); thêm hằng `RECOMMEND_PROFILE_COLUMNS` trong `constants/recommend.js` = hợp của `PROFILE_UPDATABLE_FIELDS` và `ELIGIBILITY_PROFILE_COLUMNS`, cho `findProfileByUserId` select hằng đó, ghi rõ trong commit.

- [ ] **Bước 3: Viết code**

`backend/src/models/recommend.model.js`: thêm trước JSDoc `/** Bước 3: bản ghi hiển thị cho top N, một lần theo danh sách id. */`:
```js
  /** Học bổng tương tự: mọi học bổng còn mở, chỉ cột dựng text gửi AI và cột của luật dự phòng. Hạn nộp dạng 'YYYY-MM-DD' như findCandidates. */
  async findSimilarCandidates() {
    const sql = `
      SELECT id, title, summary, field_of_study, country, degree, to_char(deadline, 'YYYY-MM-DD') AS deadline
      FROM scholarships
      WHERE is_active = true AND ${openDeadlineSql('scholarships.deadline')}
      ORDER BY relevance_score DESC, scholarships.deadline ASC NULLS LAST
    `;
    const { rows } = await database.query(sql);
    return rows;
  }

```

`backend/src/constants/recommend.js`:

1. Đổi dòng đầu thành:
```js
// Hằng số của gợi ý học bổng (recommend.service, recommendMatch.service, similar.service, recommend.model)
```
2. Sau `const RECOMMEND_MIN_MATCH_SCORE = 0.12;` thêm:
```js
// Độ đủ hồ sơ = 75% trường cốt lõi + 25% trường phụ; điểm luật = 45% luật + 55% ngữ nghĩa (giữ như trước Phần 3)
const RECOMMEND_READINESS_WEIGHTS = Object.freeze({ core: 0.75, supporting: 0.25 });
const RECOMMEND_SCORE_WEIGHTS = Object.freeze({ rule: 0.45, semantic: 0.55 });
const RECOMMEND_SCORE_DECIMALS = 4;

// meta.source của /recommend và /scholarships/:id/similar
const RECOMMEND_SOURCE = Object.freeze({ AI: 'ai', RULES: 'rules' });

// level do BE tính, FE không hiện con số điểm. Ngưỡng 'ai' là tạm: chốt bằng thí nghiệm precision@5 (Phần 4)
const RECOMMEND_LEVEL = Object.freeze({ HIGH: 'high', MEDIUM: 'medium', LOW: 'low' });
const RECOMMEND_LEVEL_THRESHOLDS = Object.freeze({
  ai: Object.freeze({ high: 0.6, medium: 0.3 }),
  rules: Object.freeze({ high: 0.6, medium: 0.4 }),
});
```
3. Trong khối `export { … }`, ngay sau `RECOMMEND_SCHOLARSHIP_COLUMNS,` thêm:
```js
  RECOMMEND_READINESS_WEIGHTS,
  RECOMMEND_SCORE_WEIGHTS,
  RECOMMEND_SCORE_DECIMALS,
  RECOMMEND_SOURCE,
  RECOMMEND_LEVEL,
  RECOMMEND_LEVEL_THRESHOLDS,
```

`backend/src/constants/recommendChecks.js`:
```js
// Dòng "Cần kiểm tra" của /recommend (tối đa 1), dựng từ tiêu chí unknown của eligibility.service.
// File riêng để constants/recommend.js (eligibility.service của Phần 2 đọc) không phụ thuộc ngược constants/eligibility.js
import { CRITERION } from '~/constants/eligibility.js';

const RECOMMEND_MAX_CHECKS = 1;
const RECOMMEND_CHECK_ORDER = Object.freeze([CRITERION.IELTS, CRITERION.GPA, CRITERION.DEGREE, CRITERION.NATIONALITY, CRITERION.MAX_AGE]);
const RECOMMEND_CHECK_LABELS = Object.freeze({
  [CRITERION.IELTS]: 'IELTS',
  [CRITERION.GPA]: 'GPA',
  [CRITERION.DEGREE]: 'bậc học',
  [CRITERION.NATIONALITY]: 'quốc tịch',
  [CRITERION.MAX_AGE]: 'tuổi',
});
const RECOMMEND_CHECK_TEXT = Object.freeze({
  unstated: label => `Chưa rõ yêu cầu ${label}, hãy xem bài gốc`,
  missingProfile: (label, need) => `Hồ sơ chưa có ${label} để đối chiếu (cần: ${need})`,
  // need của ca này có thể đã kèm ghi chú ("Tiến sĩ (chưa chắc, xem bài gốc)") nên không chèn lại
  unsure: label => `Chưa chắc bạn đạt yêu cầu ${label}, hãy xem bài gốc`,
});

export { RECOMMEND_MAX_CHECKS, RECOMMEND_CHECK_ORDER, RECOMMEND_CHECK_LABELS, RECOMMEND_CHECK_TEXT };
```

- [ ] **Bước 4: Chạy, kỳ vọng PASS**

Run: lệnh ở Bước 2, rồi `npm run test:contract 2>&1 | tail -8` và `npm run lint`.
Kỳ vọng: `3 passed`; toàn bộ `fail 0`; lint `0 errors`.

- [ ] **Bước 5: Commit**

```bash
git add backend/src/constants/recommend.js backend/src/constants/recommendChecks.js backend/src/models/recommend.model.js backend/tests/contracts/recommendModel.contract.test.js
git commit -m "feat: hằng số level / nguồn gợi ý, dòng cần kiểm tra, ứng viên học bổng tương tự"
```

---

### Task 5: `recommend.service` mới, `GET /recommend`, `POST /recommend` dạng cũ

**Files:**
- Modify: `backend/src/services/recommend.service.js` (viết lại), `backend/src/controllers/recommend.controller.js`, `backend/src/routes/recommend.routes.js`
- Test: `backend/tests/contracts/recommendService.contract.test.js` (viết lại), `backend/tests/contracts/recommend.contract.test.js`

- [ ] **Bước 1: Viết test service (thay toàn bộ file)**

`backend/tests/contracts/recommendService.contract.test.js`:
```js
import test from 'node:test';
import assert from 'node:assert/strict';

import { mockService, srcUrl } from './helpers/mockService.js';

const modelRef = mockService(srcUrl('models/recommend.model.js'));
const rankRef = mockService(srcUrl('services/rankClient.js'));
const eligibilityRef = mockService(srcUrl('services/eligibility.service.js'));
const { default: recommendService } = await import('~/services/recommend.service.js');

const PROFILE = {
  gpa: 3.6, gpa_scale: '4.0', english_level: 'IELTS 7.0', target_country: 'Japan', target_degree: 'Master',
  target_major: 'Computer Science', target_intake: 'Fall 2027', bio: 'Thích AI', nationality: 'VN',
  document_count: 2, document_types: ['cv', 'transcript'],
};

function candidate(id, overrides = {}) {
  return {
    id, title: `HB ${id}`, provider: 'P', country: 'Japan', degree: 'Master', field_of_study: 'Computer Science',
    min_gpa: 3, min_ielts: 6, deadline: null, intake: 'Fall 2027', summary: 'AI', benefits: null, requirements: null, eligibility: null,
    ...overrides,
  };
}

const pass = criterion => ({ criterion, status: 'pass', need: '1', have: '1' });
const ALL_PASS = ['degree', 'gpa', 'ielts', 'nationality', 'maxAge'].map(pass);

/**
 * checksOf: id → checks của eligibility giả (mặc định đạt hết). ranking: kết quả rankClient.rank giả (null = AI không trả lời).
 * Trả calls để kiểm model / AI được gọi thế nào.
 */
function setup({ profile = PROFILE, candidates = [], checksOf = {}, ranking = null, details } = {}) {
  const calls = { findByIds: [], rank: [], evaluate: [] };
  modelRef.current = {
    findProfileByUserId: async () => profile,
    findCandidates: async () => candidates,
    findByIds: async ids => {
      calls.findByIds.push(ids);
      const rows = details ?? ids.map(id => ({ id, slug: `hb-${id}`, title: `HB ${id}` }));
      return [...rows].reverse(); // DB không hứa thứ tự: service phải tự ghép
    },
  };
  eligibilityRef.current = {
    evaluate: (rawProfile, scholarship, today) => {
      calls.evaluate.push({ rawProfile, today });
      return { overall: 'unknown', checks: checksOf[scholarship.id] ?? ALL_PASS };
    },
  };
  rankRef.current = {
    rank: async (rawProfile, scholarships, limit) => {
      calls.rank.push({ rawProfile, ids: scholarships.map(row => row.id), limit });
      return ranking;
    },
  };
  return calls;
}

test('nhánh AI: giữ thứ tự, điểm, lý do của AI; meta.source = ai kèm model; level theo ngưỡng ai', async () => {
  const ranking = {
    model: 'mock-1',
    results: [
      { id: 'b', score: 0.82, reasons: [{ kind: 'field', text: 'Hướng AI gần' }] },
      { id: 'a', score: 0.4, reasons: [] },
      { id: 'c', score: 0.1 },
    ],
    skipped: [],
  };
  const calls = setup({ candidates: [candidate('a'), candidate('b'), candidate('c')], ranking });
  const { items, meta } = await recommendService.recommend('u1', 10);

  assert.deepEqual(items.map(item => item.scholarship.id), ['b', 'a', 'c']);
  assert.equal(items[0].scholarship.slug, 'hb-b', 'trả bản ghi hiển thị, không phải bản chấm điểm');
  assert.deepEqual(items.map(item => item.level), ['high', 'medium', 'low']);
  assert.deepEqual(items[0].reasons, [{ kind: 'field', text: 'Hướng AI gần' }]);
  assert.deepEqual(items[2].reasons, [], 'AI không gửi reasons thì là mảng rỗng');
  assert.deepEqual(meta, { source: 'ai', model: 'mock-1', profileGaps: [] });
  assert.equal(calls.rank[0].rawProfile, PROFILE, 'rankClient nhận bản ghi thô, tự dựng request');
  assert.equal(calls.rank[0].limit, 10);
  assert.deepEqual(calls.findByIds, [['b', 'a', 'c']], 'lấy chi tiết một lần theo id');
  assert.match(calls.evaluate[0].today, /^\d{4}-\d{2}-\d{2}$/, 'hôm nay theo giờ VN dạng YYYY-MM-DD');
  assert.ok(!('match_score' in items[0]) && !('rule_score' in items[0]), 'bỏ trường cũ');
});

test('lọc: học bổng có tiêu chí fail không được gửi cho AI; unknown vẫn gửi', async () => {
  const checksOf = {
    failed: [...ALL_PASS.slice(1), { criterion: 'degree', status: 'fail', need: 'PhD', have: 'Master' }],
    unsure: [...ALL_PASS.slice(0, 2), { criterion: 'ielts', status: 'unknown', need: null, have: '7.0' }],
  };
  const ranking = { model: 'mock-1', results: [{ id: 'unsure', score: 0.5, reasons: [] }], skipped: [] };
  const calls = setup({ candidates: [candidate('failed'), candidate('unsure')], checksOf, ranking });
  await recommendService.recommend('u1', 10);
  assert.deepEqual(calls.rank[0].ids, ['unsure']);
});

test('nhánh AI: mục skipped xếp cuối với điểm 0; id lạ (không gửi đi) bị bỏ', async () => {
  const ranking = {
    model: 'mock-1',
    results: [{ id: 'ghost', score: 0.9, reasons: [] }, { id: 'a', score: 0.5, reasons: [] }],
    skipped: [{ id: 'b', code: 'NO_TEXT' }, { id: 'ghost2', code: 'TOO_LONG' }],
  };
  const calls = setup({ candidates: [candidate('a'), candidate('b')], ranking });
  const { items } = await recommendService.recommend('u1', 10);
  assert.deepEqual(items.map(item => [item.scholarship.id, item.score]), [['a', 0.5], ['b', 0]]);
  assert.deepEqual(calls.findByIds, [['a', 'b']], 'id lạ không được đem đi lấy chi tiết');
});

test('nhánh dự phòng (rankClient trả null): chấm theo luật, lý do { kind, text }, meta.source = rules', async () => {
  const calls = setup({
    candidates: [
      candidate('weak', { field_of_study: 'Nursing', intake: null, summary: null }),
      candidate('best'),
    ],
    ranking: null,
  });
  const { items, meta } = await recommendService.recommend('u1', 2);

  assert.equal(calls.rank.length, 1, 'vẫn thử AI trước');
  assert.equal(items[0].scholarship.id, 'best');
  assert.deepEqual(meta, { source: 'rules', model: null, profileGaps: [] });
  assert.ok(items[0].reasons.length > 0);
  assert.ok(items[0].reasons.every(reason => ['field', 'requirement'].includes(reason.kind) && reason.text));
  assert.ok(['high', 'medium', 'low'].includes(items[0].level));
  assert.ok(items[0].score >= 0 && items[0].score <= 1);
});

test('nhánh dự phòng: bỏ học bổng có tiêu chí fail, giữ unknown', async () => {
  const checksOf = {
    blocked: [{ criterion: 'nationality', status: 'fail', need: 'JP', have: 'VN' }],
    unsure: [{ criterion: 'maxAge', status: 'unknown', need: null, have: null }],
  };
  setup({ candidates: [candidate('blocked'), candidate('unsure')], checksOf, ranking: null });
  const { items } = await recommendService.recommend('u1', 10);
  assert.deepEqual(items.map(item => item.scholarship.id), ['unsure']);
});

test('checks: tối đa 1 dòng, ưu tiên tiêu chí hồ sơ còn thiếu; không có unknown thì mảng rỗng', async () => {
  const checksOf = {
    many: [
      { criterion: 'degree', status: 'unknown', need: 'Thạc sĩ (chưa chắc, xem bài gốc)', have: 'Thạc sĩ' },
      { criterion: 'ielts', status: 'unknown', need: null, have: '7.0' },
      { criterion: 'gpa', status: 'unknown', need: '3.2/4', have: null },
    ],
    unstated: [{ criterion: 'ielts', status: 'unknown', need: null, have: '7.0' }],
    unsure: [{ criterion: 'degree', status: 'unknown', need: 'Tiến sĩ (chưa chắc, xem bài gốc)', have: 'Thạc sĩ' }],
  };
  const results = ['many', 'unstated', 'unsure', 'clean'].map(id => ({ id, score: 0.5, reasons: [] }));
  const candidates = ['many', 'unstated', 'unsure', 'clean'].map(id => candidate(id));
  setup({ candidates, checksOf, ranking: { model: 'mock-1', results, skipped: [] } });
  const { items } = await recommendService.recommend('u1', 10);
  const checks = Object.fromEntries(items.map(item => [item.scholarship.id, item.checks]));

  assert.deepEqual(checks.many, ['Hồ sơ chưa có GPA để đối chiếu (cần: 3.2/4)']);
  assert.deepEqual(checks.unstated, ['Chưa rõ yêu cầu IELTS, hãy xem bài gốc']);
  assert.deepEqual(checks.unsure, ['Chưa chắc bạn đạt yêu cầu bậc học, hãy xem bài gốc']);
  assert.deepEqual(checks.clean, []);
});

test('học bổng bị tắt giữa hai bước (không còn chi tiết) thì bỏ', async () => {
  const ranking = { model: 'mock-1', results: [{ id: 'a', score: 0.5 }, { id: 'b', score: 0.4 }], skipped: [] };
  setup({ candidates: [candidate('a'), candidate('b')], ranking, details: [{ id: 'b', slug: 'hb-b' }] });
  const { items } = await recommendService.recommend('u1', 10);
  assert.deepEqual(items.map(item => item.scholarship.id), ['b']);
});

test('không có ứng viên: items rỗng', async () => {
  setup({ candidates: [], ranking: null });
  const { items, meta } = await recommendService.recommend('u1', 10);
  assert.deepEqual(items, []);
  assert.equal(meta.source, 'rules');
});

test('meta.profileGaps liệt kê trường cốt lõi còn thiếu', async () => {
  setup({ profile: { ...PROFILE, english_level: null }, ranking: null });
  const { meta } = await recommendService.recommend('u1', 10);
  assert.deepEqual(meta.profileGaps, ['english_level']);
});

test('chưa có hồ sơ → PROFILE_REQUIRED; hồ sơ đủ dưới 30% → PROFILE_INCOMPLETE', async () => {
  setup({ profile: null });
  await assert.rejects(recommendService.recommend('u1', 10), { code: 'PROFILE_REQUIRED' });
  setup({ profile: { target_major: 'AI' } });
  await assert.rejects(recommendService.recommend('u1', 10), { code: 'PROFILE_INCOMPLETE' });
});

test('recommendLegacy: dạng cũ cho trang hiện tại (match_score, reasons chuỗi + dòng kiểm tra, profile_gaps)', async () => {
  const checksOf = { a: [{ criterion: 'ielts', status: 'unknown', need: null, have: '7.0' }] };
  const ranking = { model: 'mock-1', results: [{ id: 'a', score: 0.7, reasons: [{ kind: 'field', text: 'Hướng AI gần' }] }], skipped: [] };
  setup({ profile: { ...PROFILE, english_level: null }, candidates: [candidate('a')], checksOf, ranking });
  const [item] = await recommendService.recommendLegacy('u1', 10);
  assert.deepEqual(item, {
    scholarship: { id: 'a', slug: 'hb-a', title: 'HB a' },
    match_score: 0.7,
    confidence: 'high',
    reasons: ['Hướng AI gần', 'Chưa rõ yêu cầu IELTS, hãy xem bài gốc'],
    profile_gaps: ['english_level'],
  });
});
```

- [ ] **Bước 2: Sửa test HTTP `recommend.contract.test.js`**

Trong `buildApp`, ngay trước `router.post('/', …)` thêm:
```js
  router.get('/', auth, validate(recommendSchema, 'query'), controller.list);
```

Trong test `POST /api/recommend passes authenticated user and returns success contract` và `POST /api/recommend surfaces operational profile errors cleanly`: đổi khóa `recommend:` của service giả thành `recommendLegacy:` (thân giữ nguyên).

Thêm cuối file:
```js

test('GET /api/recommend cần đăng nhập', async () => {
  const app = buildApp({ recommend: async () => ({ items: [], meta: {} }) });

  await withServer(app, async ({ baseUrl }) => {
    const response = await requestJson(baseUrl, '/api/recommend?top_n=5');
    assert.equal(response.status, 401);
  });
});

test('GET /api/recommend kiểm top_n trên query', async () => {
  const app = buildApp({ recommend: async () => ({ items: [], meta: {} }) });

  await withServer(app, async ({ baseUrl }) => {
    const response = await requestJson(baseUrl, '/api/recommend?top_n=99', { token: buildToken() });
    assert.equal(response.status, 400);
    assert.equal(response.json.errors[0].field, 'top_n');
  });
});

test('GET /api/recommend trả data = items, meta = { source, model, profileGaps }', async () => {
  const calls = [];
  const items = [{ scholarship: { id: 'sch-1' }, score: 0.82, level: 'high', reasons: [{ kind: 'field', text: 'x' }], checks: [] }];
  const meta = { source: 'ai', model: 'mock-1', profileGaps: ['english_level'] };
  const app = buildApp({
    recommend: async (userId, topN) => {
      calls.push({ userId, topN });
      return { items, meta };
    },
  });

  await withServer(app, async ({ baseUrl }) => {
    const response = await requestJson(baseUrl, '/api/recommend?top_n=7', { token: buildToken() });
    assert.equal(response.status, 200);
    assert.deepEqual(response.json.data, items);
    assert.deepEqual(response.json.meta, meta);
    assert.deepEqual(calls, [{ userId: 'user-123', topN: 7 }]);
  });
});
```

- [ ] **Bước 3: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/recommendService.contract.test.js tests/contracts/recommend.contract.test.js`
Kỳ vọng: FAIL. Với service cũ, bản thử ra 10/11 test service fail (`Cannot read properties of undefined (reading 'map')`, `recommendService.recommendLegacy is not a function`…); test HTTP GET fail vì `controller.list` là `undefined` (Express báo lỗi lúc dựng route).

- [ ] **Bước 4: Viết code**

`backend/src/services/recommend.service.js` (thay toàn bộ):
```js
import { AppError, recommend as recommendErrors } from '~/constants/errors.js';
import { extractIeltsScore } from '~/utils/helpers.js';
import { vnToday } from '~/utils/deadline.js';
import recommendModel from '~/models/recommend.model.js';
import recommendMatchService from '~/services/recommendMatch.service.js';
import eligibilityService from '~/services/eligibility.service.js';
import rankClient from '~/services/rankClient.js';
import { STATUS } from '~/constants/eligibility.js';
import {
  RECOMMEND_CORE_PROFILE_FIELDS,
  RECOMMEND_SUPPORTING_PROFILE_FIELDS,
  RECOMMEND_MIN_COMPLETENESS,
  RECOMMEND_MIN_MATCH_SCORE,
  RECOMMEND_READINESS_WEIGHTS,
  RECOMMEND_SCORE_WEIGHTS,
  RECOMMEND_SCORE_DECIMALS,
  RECOMMEND_SOURCE,
  RECOMMEND_LEVEL,
  RECOMMEND_LEVEL_THRESHOLDS,
} from '~/constants/recommend.js';
import { RECOMMEND_MAX_CHECKS, RECOMMEND_CHECK_ORDER, RECOMMEND_CHECK_LABELS, RECOMMEND_CHECK_TEXT } from '~/constants/recommendChecks.js';

/**
 * Gợi ý học bổng (docs/plans/aiRecommend.md 4.3): lọc bỏ học bổng có tiêu chí "fail" → AI xếp hạng (rankClient)
 * → AI không trả lời thì chấm theo luật (phương án 0) → ghép bản ghi hiển thị + dòng "Cần kiểm tra".
 */
class RecommendService {
  #normalizeProfile(profile) {
    return {
      ...profile,
      gpa: profile.gpa ? Number(profile.gpa) : null,
      ielts_score: extractIeltsScore(profile.english_level),
      document_count: Number(profile.document_count || 0),
      document_types: Array.isArray(profile.document_types) ? profile.document_types : [],
      intent_summary: [
        profile.target_major,
        profile.target_degree,
        profile.target_country,
        profile.target_intake,
        profile.bio,
      ].filter(Boolean).join(' '),
    };
  }

  // Độ đủ hồ sơ: dưới ngưỡng thì không gợi ý; trường cốt lõi còn thiếu trả cho FE trong meta.profileGaps
  #getProfileReadiness(profile) {
    const missingCore = RECOMMEND_CORE_PROFILE_FIELDS.filter(field => !profile[field]);
    const missingSupporting = RECOMMEND_SUPPORTING_PROFILE_FIELDS.filter(field => !profile[field]);
    const coreShare = 1 - missingCore.length / RECOMMEND_CORE_PROFILE_FIELDS.length;
    const supportingShare = 1 - missingSupporting.length / RECOMMEND_SUPPORTING_PROFILE_FIELDS.length;

    const coreScore = coreShare * RECOMMEND_READINESS_WEIGHTS.core;
    const supportingScore = supportingShare * RECOMMEND_READINESS_WEIGHTS.supporting;
    return { completeness: coreScore + supportingScore, missing: missingCore };
  }

  #evaluate(profile, scholarship, today) {
    const { checks } = eligibilityService.evaluate(profile, scholarship, today);
    return { scholarship, checks };
  }

  #hasFail(entry) {
    return entry.checks.some(check => check.status === STATUS.FAIL);
  }

  // "unknown" không loại học bổng, chỉ "fail" mới loại
  #keepEligible(profile, candidates) {
    const today = vnToday();
    const evaluated = candidates.map(scholarship => this.#evaluate(profile, scholarship, today));
    return evaluated.filter(entry => !this.#hasFail(entry));
  }

  // Chỉ nhận id đã gửi đi (đã qua lọc fail): AI trả id lạ thì bỏ
  async #rankWithAi(profile, eligible, topN) {
    const scholarships = eligible.map(entry => entry.scholarship);
    const ranking = await rankClient.rank(profile, scholarships, topN);
    if (!ranking) return null;

    // Mục AI bỏ qua (skipped) xếp cuối, điểm 0, không lý do (docs/rankContract.md)
    const skipped = ranking.skipped.map(item => ({ id: item.id, score: 0 }));
    const sentIds = new Set(scholarships.map(row => row.id));
    const known = [...ranking.results, ...skipped].filter(item => sentIds.has(item.id));
    const ranked = known.slice(0, topN);

    const withReasons = ranked.map(item => ({ id: item.id, score: item.score, reasons: item.reasons ?? [] }));
    return { source: RECOMMEND_SOURCE.AI, model: ranking.model, ranked: withReasons };
  }

  #ruleScore(profile, scholarship) {
    const rule = recommendMatchService.ruleFit(profile, scholarship);
    const semantic = recommendMatchService.semanticFit(profile, scholarship);
    const ruleScore = rule.score * RECOMMEND_SCORE_WEIGHTS.rule;
    const semanticScore = semantic.score * RECOMMEND_SCORE_WEIGHTS.semantic;
    const weighted = ruleScore + semanticScore;
    const score = Number(Math.min(1, weighted).toFixed(RECOMMEND_SCORE_DECIMALS));

    const reasons = semantic.reason ? [...rule.reasons, semantic.reason] : rule.reasons;
    return { id: scholarship.id, score, reasons };
  }

  // Phương án 0: điểm luật + ngữ nghĩa như trước Phần 3; sort ổn định nên bằng điểm thì giữ thứ tự của model
  #rankWithRules(profile, eligible, topN) {
    const normalized = this.#normalizeProfile(profile);
    const scored = eligible.map(entry => this.#ruleScore(normalized, entry.scholarship));
    const relevant = scored.filter(item => item.score > RECOMMEND_MIN_MATCH_SCORE);
    const ranked = relevant.sort((a, b) => b.score - a.score).slice(0, topN);

    return { source: RECOMMEND_SOURCE.RULES, model: null, ranked };
  }

  #level(source, score) {
    const threshold = RECOMMEND_LEVEL_THRESHOLDS[source];
    if (score >= threshold.high) return RECOMMEND_LEVEL.HIGH;
    if (score >= threshold.medium) return RECOMMEND_LEVEL.MEDIUM;
    return RECOMMEND_LEVEL.LOW;
  }

  // Hồ sơ thiếu mà học bổng có yêu cầu đứng trước (người dùng tự bổ sung được), sau đó theo RECOMMEND_CHECK_ORDER
  #checkPriority(check) {
    const order = RECOMMEND_CHECK_ORDER.indexOf(check.criterion);
    const profileMissing = !check.have && Boolean(check.need);
    return profileMissing ? order : order + RECOMMEND_CHECK_ORDER.length;
  }

  #checkText(check) {
    const label = RECOMMEND_CHECK_LABELS[check.criterion];

    if (!check.need) return RECOMMEND_CHECK_TEXT.unstated(label);
    if (!check.have) return RECOMMEND_CHECK_TEXT.missingProfile(label, check.need);
    return RECOMMEND_CHECK_TEXT.unsure(label);
  }

  #checkLines(checks) {
    const unknown = checks.filter(check => check.status === STATUS.UNKNOWN);
    const ordered = unknown.sort((a, b) => this.#checkPriority(a) - this.#checkPriority(b));
    const shown = ordered.slice(0, RECOMMEND_MAX_CHECKS);
    return shown.map(check => this.#checkText(check));
  }

  // Bước 3 (CLAUDE.md 4.10): bản ghi hiển thị lấy một lần theo id, giữ đúng thứ tự xếp hạng
  async #attachDetails(ranking, checksById) {
    const ids = ranking.ranked.map(item => item.id);
    const details = await recommendModel.findByIds(ids);
    const byId = new Map(details.map(row => [row.id, row]));
    const shown = ranking.ranked.filter(item => byId.has(item.id));

    return shown.map(item => ({
      scholarship: byId.get(item.id),
      score: item.score,
      level: this.#level(ranking.source, item.score),
      reasons: item.reasons,
      checks: this.#checkLines(checksById.get(item.id)),
    }));
  }

  /** Trả { items: [{ scholarship, score, level, reasons, checks }], meta: { source, model, profileGaps } }. */
  async recommend(userId, topN) {
    const profile = await recommendModel.findProfileByUserId(userId);
    if (!profile) throw new AppError(recommendErrors.PROFILE_REQUIRED);
    const readiness = this.#getProfileReadiness(profile);
    if (readiness.completeness < RECOMMEND_MIN_COMPLETENESS) throw new AppError(recommendErrors.PROFILE_INCOMPLETE);

    const candidates = await recommendModel.findCandidates();
    const eligible = this.#keepEligible(profile, candidates);
    const aiRanking = await this.#rankWithAi(profile, eligible, topN);
    const ranking = aiRanking ?? this.#rankWithRules(profile, eligible, topN);

    const checksById = new Map(eligible.map(entry => [entry.scholarship.id, entry.checks]));
    const items = await this.#attachDetails(ranking, checksById);
    const meta = { source: ranking.source, model: ranking.model, profileGaps: readiness.missing };

    return { items, meta };
  }

  /**
   * Dạng cũ cho POST /recommend: trang /recommend hiện tại (legacy) đọc match_score, reasons là chuỗi, profile_gaps.
   * Dòng "Cần kiểm tra" nối vào cuối reasons để trang cũ vẫn hiện. Xóa khi Phần 5 đổi FE sang GET /recommend.
   */
  async recommendLegacy(userId, topN) {
    const { items, meta } = await this.recommend(userId, topN);

    return items.map(item => ({
      scholarship: item.scholarship,
      match_score: item.score,
      confidence: item.level,
      reasons: [...item.reasons.map(reason => reason.text), ...item.checks],
      profile_gaps: meta.profileGaps,
    }));
  }
}

export default new RecommendService();
```

`backend/src/controllers/recommend.controller.js` (thay toàn bộ):
```js
import recommendService from '~/services/recommend.service.js';

class RecommendController {
  async list(req, res) {
    const { items, meta } = await recommendService.recommend(req.user.id, req.query.top_n);
    return res.success(items, 'OK', meta);
  }

  // Dạng cũ cho trang /recommend hiện tại; Phần 5 đổi FE sang GET rồi xóa
  async recommend(req, res) {
    const data = await recommendService.recommendLegacy(req.user.id, req.body.top_n);
    return res.success(data);
  }
}

export default new RecommendController();
```

`backend/src/routes/recommend.routes.js` (thay toàn bộ):
```js
import { Router } from 'express';

import recommendController from '~/controllers/recommend.controller.js';
import { auth } from '~/middlewares/auth.js';
import validate from '~/middlewares/validate.js';
import { recommendSchema } from '~/validations/recommend.validation.js';

const router = Router();

router.get('/', auth, validate(recommendSchema, 'query'), recommendController.list);
// Dạng cũ (legacy) cho trang /recommend hiện tại, xóa ở Phần 5
router.post('/', auth, validate(recommendSchema), recommendController.recommend);

export default router;
```

`recommendSchema` (`top_n` dùng `z.coerce.number()`, mặc định 10) dùng được cho cả query lẫn body, không sửa.

- [ ] **Bước 5: Chạy, kỳ vọng PASS**

Run: lệnh ở Bước 3, rồi `npm run test:contract 2>&1 | tail -8`, `npm run lint`, `wc -l src/services/recommend.service.js`.
Kỳ vọng: service `11 passed`, HTTP `7 passed`; toàn bộ `fail 0`, tổng = N0 + 27 (17 của Task 1–4, bỏ 4 test service cũ, thêm 11 + 3); lint `0 errors`; service ≤ 200 dòng (bản thử: 182).

- [ ] **Bước 6: Commit**

```bash
git add backend/src/services/recommend.service.js backend/src/controllers/recommend.controller.js backend/src/routes/recommend.routes.js backend/tests/contracts/recommendService.contract.test.js backend/tests/contracts/recommend.contract.test.js
git commit -m "feat: gợi ý lọc theo điều kiện, xếp hạng bằng AI có dự phòng luật; GET /recommend trả response mới"
```

---

### Task 6: `GET /scholarships/:id/similar`

**Files:**
- Create: `backend/src/constants/similar.js`, `backend/src/services/similar.service.js`
- Modify: `backend/src/validations/scholarship.validation.js`, `backend/src/controllers/scholarship.controller.js`, `backend/src/routes/scholarships.routes.js`
- Test: `backend/tests/contracts/similar.contract.test.js`

- [ ] **Bước 1: Viết test**

`backend/tests/contracts/similar.contract.test.js`:
```js
import test, { mock } from 'node:test';
import assert from 'node:assert/strict';

import { mockService, srcUrl } from './helpers/mockService.js';
import { createJsonApp, withServer, requestJson } from './helpers/http.js';
import { SIMILAR_CACHE_TTL_MS, SIMILAR_FALLBACK_CACHE_TTL_MS, SIMILAR_CACHE_MAX_ENTRIES } from '~/constants/similar.js';

const modelRef = mockService(srcUrl('models/recommend.model.js'));
const rankRef = mockService(srcUrl('services/rankClient.js'));
const { default: similarService } = await import('~/services/similar.service.js');
const { default: scholarshipRoutes } = await import('~/routes/scholarships.routes.js');

// Đồng hồ giả cho Date.now(): kiểm cache hết hạn mà không phải chờ thật
mock.timers.enable({ apis: ['Date'], now: 0 });

// id dạng UUID hợp lệ, đuôi là số thứ tự
const uuid = n => `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`;

function row(n, overrides = {}) {
  return { id: uuid(n), title: `HB ${n}`, summary: null, field_of_study: 'Computer Science', country: 'Japan', degree: 'Master', deadline: null, ...overrides };
}

let nextId = 1000;
// Mỗi test dùng id gốc riêng để cache của test trước không ảnh hưởng
const freshTarget = overrides => row(nextId++, overrides);

function setup({ candidates, similar = null }) {
  const calls = { candidates: 0, findByIds: [], similar: [] };
  modelRef.current = {
    findSimilarCandidates: async () => {
      calls.candidates += 1;
      return candidates;
    },
    findByIds: async ids => {
      calls.findByIds.push(ids);
      return [...ids].reverse().map(id => ({ id, slug: `hb-${id}` }));
    },
  };
  rankRef.current = {
    similar: async (target, others, limit) => {
      calls.similar.push({ targetId: target.id, otherIds: others.map(other => other.id), limit });
      return similar;
    },
  };
  return calls;
}

test('AI: giữ thứ tự AI, ứng viên không gồm chính nó, id lạ bị bỏ, meta.source = ai', async () => {
  const target = freshTarget();
  const similar = { model: 'mock-1', results: [{ id: uuid(2), score: 0.9 }, { id: 'ghost', score: 0.8 }, { id: uuid(1), score: 0.5 }] };
  const calls = setup({ candidates: [target, row(1), row(2)], similar });
  const result = await similarService.getSimilar(target.id);

  assert.deepEqual(calls.similar[0], { targetId: target.id, otherIds: [uuid(1), uuid(2)], limit: 6 });
  assert.deepEqual(result.items.map(item => item.id), [uuid(2), uuid(1)]);
  assert.equal(result.items[0].slug, `hb-${uuid(2)}`);
  assert.deepEqual(result.meta, { source: 'ai', model: 'mock-1' });
  assert.deepEqual(calls.findByIds, [[uuid(2), uuid(1)]]);
});

test('cache trúng: lần hai không đọc DB, không gọi AI', async () => {
  const target = freshTarget();
  const calls = setup({ candidates: [target, row(1)], similar: { model: 'mock-1', results: [{ id: uuid(1), score: 0.5 }] } });
  const first = await similarService.getSimilar(target.id);
  const second = await similarService.getSimilar(target.id);
  assert.deepEqual(second, first);
  assert.equal(calls.candidates, 1);
  assert.equal(calls.similar.length, 1);
});

test('cache hết hạn: kết quả AI giữ 1 giờ, sau đó tính lại', async () => {
  const target = freshTarget();
  const calls = setup({ candidates: [target, row(1)], similar: { model: 'mock-1', results: [{ id: uuid(1), score: 0.5 }] } });
  await similarService.getSimilar(target.id);
  mock.timers.tick(SIMILAR_CACHE_TTL_MS - 1);
  await similarService.getSimilar(target.id);
  assert.equal(calls.candidates, 1, 'chưa hết 1 giờ: vẫn dùng cache');
  mock.timers.tick(2);
  await similarService.getSimilar(target.id);
  assert.equal(calls.candidates, 2, 'quá 1 giờ: đọc lại');
});

test('dự phòng (AI trả null): cùng quốc gia (kể cả cách viết khác) và bậc hợp ("Any") hoặc ngành gần, hạn gần nhất trước, tối đa 6', async () => {
  const target = freshTarget({ country: 'Japan', degree: 'Master', field_of_study: 'Computer Science' });
  const candidates = [
    target,
    row(1, { deadline: '2027-05-01' }),
    row(2, { deadline: '2027-01-01' }),
    row(3, { country: 'Korea' }),
    row(4, { degree: 'PhD', field_of_study: 'Artificial Intelligence', deadline: '2027-03-01' }),
    row(5, { degree: 'PhD', field_of_study: 'Nursing' }),
    row(6, { deadline: null }),
    ...[7, 8, 9, 10].map(n => row(n, { deadline: `2028-0${n - 6}-01` })),
    row(11, { country: 'Nhật Bản', deadline: '2026-12-20' }),
    row(12, { degree: 'Any', field_of_study: 'Nursing', deadline: '2027-02-01' }),
  ];
  setup({ candidates, similar: null });
  const result = await similarService.getSimilar(target.id);

  assert.deepEqual(result.items.map(item => item.id), [uuid(11), uuid(2), uuid(12), uuid(4), uuid(1), uuid(7)]);
  assert.deepEqual(result.meta, { source: 'rules', model: null });
});

test('dự phòng chỉ cache 5 phút để AI thức dậy là dùng ngay', async () => {
  const target = freshTarget();
  const calls = setup({ candidates: [target, row(1)], similar: null });
  await similarService.getSimilar(target.id);
  mock.timers.tick(SIMILAR_FALLBACK_CACHE_TTL_MS + 1);
  await similarService.getSimilar(target.id);
  assert.equal(calls.candidates, 2);
});

test('học bổng không mở / không tồn tại → 404 SCHOLARSHIP_NOT_FOUND', async () => {
  setup({ candidates: [row(1)] });
  await assert.rejects(similarService.getSimilar(uuid(999999)), { statusCode: 404, code: 'SCHOLARSHIP_NOT_FOUND' });
});

test(`cache tối đa ${SIMILAR_CACHE_MAX_ENTRIES} mục: quá thì bỏ mục cũ nhất`, async () => {
  const targets = Array.from({ length: SIMILAR_CACHE_MAX_ENTRIES + 1 }, () => freshTarget());
  const calls = setup({ candidates: targets, similar: { model: 'mock-1', results: [] } });
  for (const target of targets) await similarService.getSimilar(target.id);
  await similarService.getSimilar(targets.at(-1).id);
  assert.equal(calls.candidates, targets.length, 'mục mới nhất còn trong cache');
  await similarService.getSimilar(targets[0].id);
  assert.equal(calls.candidates, targets.length + 1, 'mục cũ nhất đã bị bỏ');
});

test('GET /api/scholarships/:id/similar: công khai, id sai dạng → 400, trả data + meta', async () => {
  const target = freshTarget();
  setup({ candidates: [target, row(1)], similar: { model: 'mock-1', results: [{ id: uuid(1), score: 0.5 }] } });
  const app = createJsonApp(server => {
    server.use('/api/scholarships', scholarshipRoutes);
  });

  await withServer(app, async ({ baseUrl }) => {
    const bad = await requestJson(baseUrl, '/api/scholarships/khong-phai-uuid/similar');
    assert.equal(bad.status, 400);
    const ok = await requestJson(baseUrl, `/api/scholarships/${target.id}/similar`);
    assert.equal(ok.status, 200);
    assert.deepEqual(ok.json.data.map(item => item.id), [uuid(1)]);
    assert.deepEqual(ok.json.meta, { source: 'ai', model: 'mock-1' });
  });
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/similar.contract.test.js`
Kỳ vọng: FAIL, `ERR_MODULE_NOT_FOUND` cho `src/constants/similar.js`.

- [ ] **Bước 3: Viết code**

`backend/src/constants/similar.js`:
```js
// Hằng số của học bổng tương tự (similar.service), GET /scholarships/:id/similar

const SIMILAR_LIMIT = 6;
// Cache RAM theo id: kết quả AI giữ 1 giờ; kết quả dự phòng chỉ 5 phút để Space vừa thức là dùng AI ngay
const SIMILAR_CACHE_TTL_MS = 60 * 60 * 1000;
const SIMILAR_FALLBACK_CACHE_TTL_MS = 5 * 60 * 1000;
const SIMILAR_CACHE_MAX_ENTRIES = 500;
// Dự phòng: ngành coi là gần khi similarity ≥ 0.5 (cùng ngưỡng lý do "Ngành … liên quan" của recommendMatch)
const SIMILAR_FIELD_MIN_SIMILARITY = 0.5;

export { SIMILAR_LIMIT, SIMILAR_CACHE_TTL_MS, SIMILAR_FALLBACK_CACHE_TTL_MS, SIMILAR_CACHE_MAX_ENTRIES, SIMILAR_FIELD_MIN_SIMILARITY };
```

`backend/src/services/similar.service.js`:
```js
import { AppError, scholarship as scholarshipErrors } from '~/constants/errors.js';
import recommendModel from '~/models/recommend.model.js';
import rankClient from '~/services/rankClient.js';
import { degreeSatisfies, isSameCountry } from '~/utils/scholarshipVocabulary.js';
import { textSimilarity } from '~/utils/textSimilarity.js';
import { RECOMMEND_SOURCE } from '~/constants/recommend.js';
import {
  SIMILAR_LIMIT,
  SIMILAR_CACHE_TTL_MS,
  SIMILAR_FALLBACK_CACHE_TTL_MS,
  SIMILAR_CACHE_MAX_ENTRIES,
  SIMILAR_FIELD_MIN_SIMILARITY,
} from '~/constants/similar.js';

/**
 * Học bổng tương tự cho trang chi tiết (công khai, docs/plans/aiRecommend.md 4.4):
 * cache RAM theo id → rankClient.similar → AI không trả lời thì chọn theo luật.
 */
class SimilarService {
  #cache = new Map();

  #readCache(id) {
    const entry = this.#cache.get(id);
    if (!entry) return null;
    if (entry.expiresAt > Date.now()) return entry.value;

    this.#cache.delete(id);
    return null;
  }

  // Map giữ thứ tự thêm vào: quá SIMILAR_CACHE_MAX_ENTRIES thì bỏ mục cũ nhất
  #writeCache(id, value) {
    const isAi = value.meta.source === RECOMMEND_SOURCE.AI;
    const ttl = isAi ? SIMILAR_CACHE_TTL_MS : SIMILAR_FALLBACK_CACHE_TTL_MS;
    this.#cache.delete(id);
    this.#cache.set(id, { value, expiresAt: Date.now() + ttl });
    if (this.#cache.size <= SIMILAR_CACHE_MAX_ENTRIES) return;

    const oldestId = this.#cache.keys().next().value;
    this.#cache.delete(oldestId);
  }

  // Chỉ nhận id nằm trong danh sách ứng viên đã gửi: AI trả id lạ (học bổng đã tắt, chính nó) thì bỏ
  async #rankWithAi(target, others) {
    const similar = await rankClient.similar(target, others, SIMILAR_LIMIT);
    if (!similar) return null;

    const allowed = new Set(others.map(row => row.id));
    const ids = similar.results.map(result => result.id);
    return { source: RECOMMEND_SOURCE.AI, model: similar.model, ids: ids.filter(id => allowed.has(id)) };
  }

  // Cùng quốc gia (qua bảng từ vựng chung), và bậc hợp nhau (luật 'Any' chung) hoặc ngành gần
  #isRuleMatch(target, row) {
    if (!target.country || !row.country) return false;
    if (!isSameCountry(row.country, target.country)) return false;
    if (degreeSatisfies(row.degree, target.degree)) return true;

    const fieldScore = textSimilarity(target.field_of_study, row.field_of_study);
    return fieldScore >= SIMILAR_FIELD_MIN_SIMILARITY;
  }

  // Hạn nộp 'YYYY-MM-DD' (findSimilarCandidates) so được như chuỗi; NULL (chưa rõ) xếp cuối
  #byDeadline(a, b) {
    if (a.deadline === b.deadline) return 0;
    if (!a.deadline) return 1;
    if (!b.deadline) return -1;
    return a.deadline < b.deadline ? -1 : 1;
  }

  #rankWithRules(target, others) {
    const matched = others.filter(row => this.#isRuleMatch(target, row));
    const byDeadline = matched.sort((a, b) => this.#byDeadline(a, b));
    const ids = byDeadline.slice(0, SIMILAR_LIMIT).map(row => row.id);

    return { source: RECOMMEND_SOURCE.RULES, model: null, ids };
  }

  // Bước 3 (CLAUDE.md 4.10): bản ghi hiển thị lấy một lần theo id, giữ đúng thứ tự
  async #attachDetails(ranking) {
    const details = await recommendModel.findByIds(ranking.ids);
    const byId = new Map(details.map(row => [row.id, row]));
    const shownIds = ranking.ids.filter(id => byId.has(id));
    const items = shownIds.map(id => byId.get(id));

    return { items, meta: { source: ranking.source, model: ranking.model } };
  }

  /** Trả { items: [scholarship…] (tối đa 6), meta: { source, model } }. Học bổng không mở / không có → 404. */
  async getSimilar(id) {
    const cached = this.#readCache(id);
    if (cached) return cached;

    const candidates = await recommendModel.findSimilarCandidates();
    const target = candidates.find(row => row.id === id);
    if (!target) throw new AppError(scholarshipErrors.NOT_FOUND);

    const others = candidates.filter(row => row.id !== id);
    const aiRanking = await this.#rankWithAi(target, others);
    const ranking = aiRanking ?? this.#rankWithRules(target, others);
    const result = await this.#attachDetails(ranking);

    this.#writeCache(id, result);
    return result;
  }
}

export default new SimilarService();
```

`backend/src/validations/scholarship.validation.js`: kế hoạch Phần 2 đã thêm `scholarshipIdParamsSchema` (UUID) cho `/eligibility`. Kiểm:
```bash
grep -n "scholarshipIdParamsSchema" backend/src/validations/scholarship.validation.js backend/src/routes/scholarships.routes.js
```
Có cả hai file thì **bỏ qua** phần schema và phần đổi import trong routes dưới đây, chỉ thêm route `/:id/similar`. Nếu chưa có thì thay dòng `export { scholarshipQuerySchema, DEGREES };` bằng:
```js
// /scholarships/:id/similar chỉ nhận UUID (FE đã có id sau khi tải trang chi tiết; cache theo id)
const scholarshipIdParamsSchema = z.object({
  id: z.string().uuid('id phải là UUID hợp lệ'),
});

export { scholarshipQuerySchema, scholarshipIdParamsSchema, DEGREES };
```

`backend/src/controllers/scholarship.controller.js`:
- thêm import sau import `scholarship.service.js`:
```js
import similarService from '~/services/similar.service.js';
```
- thêm method sau `getById`:
```js

  async getSimilar(req, res) {
    const { items, meta } = await similarService.getSimilar(req.params.id);
    return res.success(items, 'OK', meta);
  }
```

`backend/src/routes/scholarships.routes.js`:
- (chỉ khi chưa có) đổi import validation thành:
```js
import { scholarshipQuerySchema, scholarshipIdParamsSchema } from '~/validations/scholarship.validation.js';
```
- thêm ngay trước dòng `// :id là UUID hoặc slug`:
```js
// Công khai: khách cũng xem được khối "Học bổng tương tự"
router.get('/:id/similar', validate(scholarshipIdParamsSchema, 'params'), scholarshipController.getSimilar);

```

- [ ] **Bước 4: Chạy, kỳ vọng PASS**

Run: lệnh ở Bước 2, rồi `npm run test:contract 2>&1 | tail -8` và `npm run lint`.
Kỳ vọng: `8 passed`; toàn bộ `fail 0`, tổng = N0 + 35 (bản thử: 160 → 195); lint `0 errors`.

- [ ] **Bước 5: Commit**

```bash
git add backend/src/constants/similar.js backend/src/services/similar.service.js backend/src/validations/scholarship.validation.js backend/src/controllers/scholarship.controller.js backend/src/routes/scholarships.routes.js backend/tests/contracts/similar.contract.test.js
git commit -m "feat: GET /scholarships/:id/similar có cache RAM, AI và dự phòng theo luật"
```

---

### Task 7: Swagger `/api-docs`

**Files:**
- Modify: `backend/src/docs/swagger/shared.js`, `backend/src/docs/swagger/scholarships.paths.js`, `backend/src/docs/swagger/recommend.paths.js` (thay toàn bộ)

- [ ] **Bước 1: Sửa `shared.js`**

Thêm import sau import `DOCUMENT_VALID_TYPES`:
```js
import { RECOMMEND_SOURCE } from '~/constants/recommend.js';
```
Thêm trước `const UNAUTHORIZED = …`:
```js
// meta.source / meta.model của /recommend và /scholarships/{id}/similar
const AI_SOURCE = {
  type: 'string',
  enum: Object.values(RECOMMEND_SOURCE),
  description: 'ai: dịch vụ xếp hạng; rules: phương án 0 (AI tắt, lỗi hoặc quá giờ)',
};
const AI_MODEL = { type: 'string', nullable: true, example: 'mock-1', description: 'Tên model AI; null khi source = rules' };

```
Trong `export { … }` thêm `AI_SOURCE,` và `AI_MODEL,` ngay sau `DOCUMENT_TYPE,`.

- [ ] **Bước 2: Thay toàn bộ `recommend.paths.js`**

```js
import { RANK_REASON_KINDS } from '~/constants/rank.js';
import { RECOMMEND_LEVEL } from '~/constants/recommend.js';
import {
  AI_MODEL,
  AI_SOURCE,
  BEARER_AUTH,
  UNAUTHORIZED,
  envelope,
  jsonContent,
  jsonResponse,
  queryParam,
  ref,
} from './shared.js';

const STRING_LIST = { type: 'array', items: { type: 'string' } };

const reason = {
  type: 'object',
  properties: {
    kind: { type: 'string', enum: [...RANK_REASON_KINDS] },
    text: { type: 'string', example: 'Hướng data science của bạn gần với nội dung học bổng' },
  },
};

const recommendation = {
  type: 'object',
  properties: {
    scholarship: ref('Scholarship'),
    score: { type: 'number', minimum: 0, maximum: 1, example: 0.82, description: 'FE không hiện con số này' },
    level: { type: 'string', enum: Object.values(RECOMMEND_LEVEL) },
    reasons: { type: 'array', items: reason },
    checks: { ...STRING_LIST, maxItems: 1, example: ['Chưa rõ yêu cầu IELTS, hãy xem bài gốc'] },
  },
};

const recommendMeta = {
  type: 'object',
  properties: {
    source: AI_SOURCE,
    model: AI_MODEL,
    profileGaps: { ...STRING_LIST, example: ['english_level'], description: 'Trường hồ sơ cốt lõi còn thiếu' },
  },
};

// Dạng cũ, chỉ còn cho trang /recommend hiện tại tới Phần 5
const legacyRecommendation = {
  type: 'object',
  properties: {
    scholarship: ref('Scholarship'),
    match_score: { type: 'number', example: 0.82 },
    confidence: { type: 'string', enum: Object.values(RECOMMEND_LEVEL) },
    reasons: STRING_LIST,
    profile_gaps: STRING_LIST,
  },
};

const topNBody = {
  type: 'object',
  properties: { top_n: { type: 'integer', default: 10, description: 'Số lượng gợi ý' } },
};

const recommendPaths = {
  '/api/recommend': {
    get: {
      summary: 'Gợi ý học bổng: lọc điều kiện, xếp hạng bằng AI, dự phòng theo luật',
      tags: ['AI'],
      security: BEARER_AUTH,
      parameters: [queryParam('top_n', { type: 'integer', default: 10, minimum: 1, maximum: 50 }, 'Số lượng gợi ý')],
      responses: {
        200: jsonResponse('Danh sách gợi ý', envelope({ type: 'array', items: recommendation }, recommendMeta)),
        400: { description: 'top_n sai, chưa có hồ sơ (PROFILE_REQUIRED) hoặc hồ sơ quá thiếu (PROFILE_INCOMPLETE)' },
        401: UNAUTHORIZED,
      },
    },
    post: {
      summary: 'Dạng cũ của gợi ý (trang /recommend legacy), bỏ khi FE dùng GET',
      deprecated: true,
      tags: ['AI'],
      security: BEARER_AUTH,
      requestBody: { content: jsonContent(topNBody) },
      responses: {
        200: jsonResponse('Danh sách gợi ý dạng cũ', envelope({ type: 'array', items: legacyRecommendation })),
        401: UNAUTHORIZED,
      },
    },
  },
};

export { recommendPaths };
```

- [ ] **Bước 3: Sửa `scholarships.paths.js`**

Thêm `AI_MODEL,` và `AI_SOURCE,` vào đầu danh sách import từ `./shared.js`. Sau `const SAVED_TAGS = ['Saved'];` thêm:
```js
const similarMeta = { type: 'object', properties: { source: AI_SOURCE, model: AI_MODEL } };
```
Trong `scholarshipPaths`, sau khóa `'/api/scholarships/{id}'` thêm:
```js
  '/api/scholarships/{id}/similar': {
    get: {
      summary: 'Học bổng tương tự (tối đa 6), công khai; cache 1 giờ theo id',
      tags: ['Scholarships'],
      parameters: [uuidPathParam('id')],
      responses: {
        200: jsonResponse(
          'Danh sách học bổng tương tự',
          envelope({ type: 'array', maxItems: 6, items: ref('Scholarship') }, similarMeta)
        ),
        400: { description: 'id không phải UUID' },
        404: { description: 'Không tìm thấy học bổng đang mở' },
      },
    },
  },
```

- [ ] **Bước 4: Kiểm đặc tả nạp được**

```bash
cd backend && node --import ./register.js --input-type=module -e "
const { swaggerSpec } = await import('./src/docs/swagger/index.js');
const paths = swaggerSpec.paths;
console.log(Object.keys(paths['/api/recommend']).join(','), Boolean(paths['/api/scholarships/{id}/similar']));
console.log(Object.keys(paths['/api/recommend'].get.responses[200].content['application/json'].schema.properties.meta.properties).join(','));
"
npm run lint
```
Kỳ vọng: `get,post true`, `source,model,profileGaps`; lint `0 errors`.

- [ ] **Bước 5: Commit**

```bash
git add backend/src/docs/swagger/shared.js backend/src/docs/swagger/recommend.paths.js backend/src/docs/swagger/scholarships.paths.js
git commit -m "docs: swagger cho GET /recommend, POST dạng cũ và /scholarships/{id}/similar"
```

---

### Task 8: Integration: app thật + Supabase local + AI giả

**Files:**
- Create: `backend/tests/integration/recommendRank.test.js`

Server AI giả là `tests/contracts/helpers/fakeRankServer.js` (Task 1): chỉ cần Node, job Integration không cần Python. Biến `RANK_*` đặt ngay trong test (config đọc env mỗi lần gọi), không sửa `ci.yml`.

- [ ] **Bước 1: Viết test**

`backend/tests/integration/recommendRank.test.js`:
```js
// Gợi ý + học bổng tương tự qua app thật, AI là server Node giả trả đúng file mẫu contracts/rank (không cần Python).
import { after, before, beforeEach, describe, it } from 'node:test';
import assert from 'node:assert/strict';

import { closeDb, createScholarship, registerUser, startServer, stopServer } from './helpers/app.js';
import { startFakeRank, waitFor } from '../contracts/helpers/fakeRankServer.js';

const RANK_ENV_KEYS = ['RANK_ENABLED', 'RANK_URL', 'RANK_KEY', 'RANK_TIMEOUT_MS'];
const savedEnv = Object.fromEntries(RANK_ENV_KEYS.map(key => [key, process.env[key]]));
const PROFILE = {
  gpa: 3.6, english_level: 'IELTS 7.0', target_country: 'Japan', target_degree: 'Bachelor',
  target_major: 'Computer Science', nationality: 'VN', experience: 'Liên hệ rank.it@example.test, 2 năm làm backend',
};

let fake;
let user;

before(async () => {
  await startServer();
  fake = await startFakeRank();
  user = await registerUser('rank');
  const res = await user.client.request('PUT', '/api/profile', { body: PROFILE });
  assert.equal(res.status, 200, JSON.stringify(res.json));
});

after(async () => {
  Object.assign(process.env, savedEnv);
  for (const key of RANK_ENV_KEYS) {
    if (savedEnv[key] === undefined) delete process.env[key];
  }
  await fake.stop();
  await stopServer();
  await closeDb();
});

// config đọc env mỗi lần gọi nên đổi giữa các test là có tác dụng ngay
function setRankEnv(values) {
  Object.assign(process.env, { RANK_URL: fake.url, RANK_KEY: 'it-rank-key', RANK_TIMEOUT_MS: '2000' }, values);
}

const rankCalls = () => fake.state.requests.filter(request => request.path === '/v1/rank');

describe('GET /api/recommend với dịch vụ AI', () => {
  beforeEach(() => {
    fake.reset();
  });

  it('RANK_ENABLED=false: chấm theo luật, không gọi AI', async () => {
    setRankEnv({ RANK_ENABLED: 'false' });
    await createScholarship({ title: `Rank off ${Date.now()}`, field_of_study: 'Computer Science', degree: 'Bachelor', relevance_score: 100 });
    const res = await user.client.request('GET', '/api/recommend?top_n=10');
    assert.equal(res.status, 200, JSON.stringify(res.json).slice(0, 300));
    assert.equal(res.json.meta.source, 'rules');
    assert.equal(res.json.meta.model, null);
    assert.equal(fake.state.requests.length, 0);
    for (const item of res.json.data) {
      assert.ok(['high', 'medium', 'low'].includes(item.level));
      assert.ok(item.reasons.every(reason => reason.kind && reason.text));
      assert.ok(Array.isArray(item.checks) && item.checks.length <= 1);
    }
  });

  it('RANK_ENABLED=true: dùng thứ tự AI, không gửi học bổng bị loại, không gửi email trong hồ sơ', async () => {
    setRankEnv({ RANK_ENABLED: 'true' });
    fake.reset('echo');
    const phdOnly = await createScholarship({
      title: `Rank PhD only ${Date.now()}`, degree: 'PhD', degree_source: 'title', field_of_study: 'Computer Science', relevance_score: 100,
    });
    const res = await user.client.request('GET', '/api/recommend?top_n=10');
    assert.equal(res.status, 200, JSON.stringify(res.json).slice(0, 300));
    assert.equal(res.json.meta.source, 'ai');
    assert.equal(res.json.meta.model, 'echo-1');

    const calls = rankCalls();
    assert.ok(calls.length >= 1);
    assert.equal(calls[0].headers['x-internal-key'], 'it-rank-key');
    const sentIds = calls.flatMap(call => call.body.items.map(item => item.id));
    assert.ok(!sentIds.includes(phdOnly.id), 'học bổng chỉ cho PhD (nguồn tin cậy) bị gửi cho AI');
    assert.doesNotMatch(JSON.stringify(calls[0].body.profile), /rank\.it@example\.test/);
    assert.doesNotMatch(JSON.stringify(calls[0].body.profile), new RegExp(user.email));
    assert.ok(res.json.data.every(item => sentIds.includes(item.scholarship.id)));
  });

  it('AI chậm hơn RANK_TIMEOUT_MS: trả theo luật trước khi AI trả lời, rồi gọi /health', async () => {
    setRankEnv({ RANK_ENABLED: 'true', RANK_TIMEOUT_MS: '200' });
    fake.reset('ok', 1500);
    const startedAt = Date.now();
    const res = await user.client.request('GET', '/api/recommend?top_n=10');
    assert.equal(res.status, 200, JSON.stringify(res.json).slice(0, 300));
    assert.equal(res.json.meta.source, 'rules');
    assert.ok(Date.now() - startedAt < 1500, 'chờ hết thời gian AI thay vì dừng ở timeout');
    await waitFor(() => fake.state.requests.some(request => request.path === '/health'));
  });

  it('POST /api/recommend (dạng cũ) vẫn trả match_score và reasons là chuỗi', async () => {
    setRankEnv({ RANK_ENABLED: 'false' });
    const res = await user.client.request('POST', '/api/recommend', { body: { top_n: 5 } });
    assert.equal(res.status, 200, JSON.stringify(res.json).slice(0, 300));
    for (const item of res.json.data) {
      assert.equal(typeof item.match_score, 'number');
      assert.ok(item.reasons.every(reason => typeof reason === 'string'));
    }
  });
});

describe('GET /api/scholarships/:id/similar', () => {
  beforeEach(() => {
    fake.reset();
  });

  it('công khai; tắt AI thì chọn cùng quốc gia + bậc, không gồm chính nó', async () => {
    setRankEnv({ RANK_ENABLED: 'false' });
    const target = await createScholarship({ title: `Similar target ${Date.now()}`, country: 'Iceland', degree: 'Master' });
    const sibling = await createScholarship({ title: `Similar sibling ${Date.now()}`, country: 'Iceland', degree: 'Master' });
    const res = await fetch(`${await startServer()}/api/scholarships/${target.id}/similar`);
    const json = await res.json();
    assert.equal(res.status, 200);
    assert.equal(json.meta.source, 'rules');
    const ids = json.data.map(item => item.id);
    assert.ok(ids.includes(sibling.id));
    assert.ok(!ids.includes(target.id));
    assert.ok(ids.length <= 6);
  });

  it('bật AI: meta.source = ai, chỉ trả học bổng đang mở', async () => {
    setRankEnv({ RANK_ENABLED: 'true' });
    fake.reset('echo');
    const target = await createScholarship({ title: `Similar ai ${Date.now()}` });
    const res = await user.client.request('GET', `/api/scholarships/${target.id}/similar`);
    assert.equal(res.status, 200, JSON.stringify(res.json).slice(0, 300));
    assert.equal(res.json.meta.source, 'ai');
    assert.ok(res.json.data.length <= 6);
    assert.ok(fake.state.requests.some(request => request.path === '/v1/similar'));
  });

  it('id không tồn tại → 404; id sai dạng → 400', async () => {
    const missing = await user.client.request('GET', '/api/scholarships/00000000-0000-4000-8000-00000000dead/similar');
    assert.equal(missing.status, 404);
    const bad = await user.client.request('GET', '/api/scholarships/abc/similar');
    assert.equal(bad.status, 400);
  });
});
```

- [ ] **Bước 2: Chạy trên Supabase local**

Dựng LAB theo `docs/lab.md` (Docker + `supabase start`, file env riêng, `DOTENV_CONFIG_PATH`), rồi:
```bash
cd backend && npm run migrate && npm run test:integration 2>&1 | tail -12
```
Kỳ vọng: `fail 0`; file mới 7 test qua; `logic.test.js` (gọi `POST /recommend`) vẫn qua. Nếu test "thiếu IELTS" của `logic.test.js` fail: in `JSON.stringify(hit)` và đối chiếu `checks` mà `eligibility.service` (Phần 2) trả cho tiêu chí IELTS khi hồ sơ không có IELTS (Q8 cần `need` khác null, `have` null), rồi báo người dùng trước khi sửa.

Máy không có Docker thì ít nhất chạy `node --check tests/integration/recommendRank.test.js` và `npm run test:integration` (không đủ env sẽ tự bỏ qua, thoát 0); job CI Integration sẽ chạy thật.

- [ ] **Bước 3: Commit**

```bash
git add backend/tests/integration/recommendRank.test.js
git commit -m "test: integration gợi ý và học bổng tương tự với AI giả (bật, tắt, chậm)"
```

---

### Task 9: Tài liệu: `docs/api.md`, `docs/rankContract.md`, thay đổi có chủ ý

**Files:**
- Modify: `docs/api.md`, `docs/rankContract.md`, `docs/intentionalChanges.md`

- [ ] **Bước 1: `docs/api.md`**

Thay toàn bộ mục `## AI Recommender (P1)` (từ tiêu đề tới dòng `---` trước `## HTTP Status Codes`) bằng:

````markdown
## AI Recommender

Xếp hạng do dịch vụ `ai/` làm (`docs/rankContract.md`); AI tắt, lỗi hoặc quá giờ thì chấm theo luật (phương án 0). `meta.source` cho biết nguồn.

### GET /api/recommend?top_n=10

Cần đăng nhập. `top_n` 1–50 (mặc định 10). Học bổng có tiêu chí điều kiện `fail` bị loại trước khi xếp hạng; tiêu chí `unknown` sinh tối đa 1 dòng `checks`.

```json
{
  "success": true,
  "data": [{ "scholarship": { "id": "…", "slug": "…", "title": "…" }, "score": 0.82, "level": "high",
             "reasons": [{ "kind": "field", "text": "Hướng data science của bạn gần với nội dung học bổng" }],
             "checks": ["Chưa rõ yêu cầu IELTS, hãy xem bài gốc"] }],
  "meta": { "source": "ai", "model": "mock-1", "profileGaps": ["english_level"] }
}
```

`level` ∈ `high | medium | low` (ngưỡng ở `constants/recommend.js`); FE không hiện `score`. `reasons[].kind` ∈ `field | experience | requirement`. Lỗi: 400 `PROFILE_REQUIRED`, `PROFILE_INCOMPLETE`, `VALIDATION_ERROR`.

### POST /api/recommend (dạng cũ, sẽ xóa)

Chỉ còn cho trang `/recommend` hiện tại. Body `{ "top_n": 10 }`. Trả `[{ scholarship, match_score, confidence, reasons: string[], profile_gaps }]`.

### GET /api/scholarships/:id/similar

Công khai. `:id` là UUID (sai dạng → 400). Tối đa 6 học bổng đang mở, chưa quá hạn, không gồm chính nó. Cache RAM theo id: 1 giờ với kết quả AI, 5 phút với kết quả theo luật. Học bổng không mở / không có → 404.

```json
{ "success": true, "data": [{ "id": "…", "slug": "…", "title": "…" }], "meta": { "source": "rules", "model": null } }
```

Thay đổi hành vi của phần này: C29 trong `docs/intentionalChanges.md`.
````

Trong bảng `## Endpoint Status`, thay dòng `| POST | /api/recommend | Chưa implement | — |` bằng:
```markdown
| GET | /api/recommend | ✅ Implemented | AI xếp hạng (`rankClient`) + dự phòng luật; `meta.source` |
| POST | /api/recommend | ⚠️ Dạng cũ | Chỉ cho trang `/recommend` legacy, xóa ở Phần 5 |
| GET | /api/scholarships/:id/similar | ✅ Implemented | Công khai, cache 1 giờ, tối đa 6 |
```

- [ ] **Bước 2: `docs/rankContract.md` (cần đủ FE, BE, AI duyệt PR, theo luật ở đầu file)**

Trong mục `## Route`, thay câu `` `x-request-id` (BE lấy theo request đang xử lý, AI ghi vào log)`` bằng:
```markdown
`x-request-id` (BE sinh một UUID cho mỗi lần `rank()` / `similar()`, dùng chung cho mọi lô và lời gọi `/health` kèm theo; AI ghi vào log)
```

Trong mục `## Phía BE (Phần 3)`, thay đoạn cuối (`` `rankClient` trả `null` khi tắt, … đánh thức Space.``) bằng:
```markdown
`rankClient` trả `null` khi tắt, quá giờ, lỗi mạng, HTTP lỗi hoặc response sai zod; khi đó BE chấm theo luật và đặt `meta.source = "rules"`. Trừ ca tắt (`RANK_ENABLED` khác `true` hoặc thiếu `RANK_URL`: không gọi mạng, không ghi log), BE ghi một dòng cảnh báo (đường dẫn, lý do, request-id; không có nội dung hồ sơ) và gọi `/health` không chờ để đánh thức Space. Một lô lỗi thì bỏ kết quả của cả lần gọi.
```

Không sửa file mẫu `contracts/rank/*.json`.

- [ ] **Bước 3: Dòng C29 trong `docs/intentionalChanges.md`**

File do Phần 2 tạo (C01–C28). Lấy hash commit Task 5, Task 6 bằng `git log --oneline upstream/dev..HEAD`, rồi chèn dòng sau vào cuối bảng (trước câu "C01–C17 được nhóm xác nhận…"), thay `<commit Task 5>`, `<commit Task 6>` bằng hash thật. Mã đánh tiếp sau mã lớn nhất đang có trong file; nếu đã có C29 thì dùng mã kế tiếp:

```markdown
| C29 | Gợi ý: response mới ở `GET /api/recommend` (`{ scholarship, score, level, reasons: [{kind,text}], checks }` + `meta { source, model, profileGaps }`); `POST /api/recommend` giữ dạng cũ rút gọn (bỏ `rule_score`, `semantic_score`, `profile_readiness`, `profile_enrichment_gaps`, `supporting_signals`, `score_breakdown`, `version`); lọc điều kiện theo `eligibility.service` (chỉ `fail` mới loại); route mới công khai `GET /api/scholarships/:id/similar` | <commit Task 5>, <commit Task 6> |
```

- [ ] **Bước 4: Commit**

```bash
git add docs/api.md docs/rankContract.md docs/intentionalChanges.md
git commit -m "docs: API gợi ý mới, học bổng tương tự; rankContract khớp rankClient; thay đổi có chủ ý C29"
```

---

### Task 10: Kiểm tra cuối và bàn giao

- [ ] **Bước 1: Toàn bộ test + lint BE**

```bash
cd /Users/hosynguyen/sgPart3/backend
npm run lint 2>&1 | tail -2
npm run test:contract 2>&1 | tail -8
npm run test:ingestion 2>&1 | tail -4
```
Kỳ vọng: lint `0 errors`; contract `fail 0`, tổng = N0 + 35 (bản thử: 160 → 195); ingestion `fail 0`.

- [ ] **Bước 2: Cổng quy ước như CI**

```bash
cd /Users/hosynguyen/sgPart3
node .claude/hooks/ciConventions.mjs upstream/dev
wc -l backend/src/services/{rankClient,recommend.service,similar.service,recommendMatch.service}.js backend/src/controllers/{recommend,scholarship}.controller.js backend/src/models/recommend.model.js
```
Kỳ vọng: `Quy ước: … không có vi phạm mới.`; service ≤ 200, controller ≤ 100, model ≤ 250 dòng.

- [ ] **Bước 3: Không có bí mật, không đụng FE / ai / contracts**

```bash
git diff --name-only upstream/dev...HEAD
git diff upstream/dev...HEAD -- frontend ai contracts | wc -l
git diff upstream/dev...HEAD | grep -nE "RANK_KEY=[^ ]+" || echo "không có khóa"
```
Kỳ vọng: chỉ `backend/**`, `docs/api.md`, `docs/rankContract.md`, `docs/intentionalChanges.md`; dòng 2 in `0`; grep chỉ khớp `RANK_KEY=dev-key` trong `.env.example` (khóa giả cho local).

- [ ] **Bước 4: `/verify` và `/review-diff dev`**

Chạy `/verify`, rồi `/review-diff dev` (dùng `security-reviewer` cho `rankClient.js`: gửi dữ liệu hồ sơ ra ngoài, log, SSRF qua `RANK_URL` chỉ đến từ env). Phát hiện đúng thì sửa trên nhánh, mỗi lần một commit.

- [ ] **Bước 5: Bàn giao, không tự push**

Báo người dùng:
- `git log --oneline upstream/dev..HEAD`;
- số test contract / integration;
- dòng C29 đã thêm vào `docs/intentionalChanges.md` (Task 9 bước 3);
- mục "Việc của người giữ Railway" dưới đây;
- PR này đổi `docs/rankContract.md` nên cần đủ 3 duyệt FE, BE, AI.

Chỉ push nhánh `feat/aiRecommend` và mở PR vào `dev` khi người dùng yêu cầu rõ; merge khi CI xanh.

---

## Việc của người giữ Railway

| Lúc nào | Biến | Giá trị | Ghi chú |
|---|---|---|---|
| Khi deploy Phần 3 (tùy chọn) | `RANK_ENABLED` | `false` | Thiếu biến cũng là tắt; đặt rõ để người sau biết công tắc ở đâu |
| Khi Space HF của Phần 4 đã chạy | `RANK_URL` | `https://<space>.hf.space` (không có `/` cuối cũng được) | Không chứa khóa |
| cùng lúc | `RANK_KEY` | chuỗi ngẫu nhiên ≥ 32 ký tự, **giống** secret `RANK_KEY` của Space | Tạo: `node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"`. Không ghi vào repo, chat, log |
| Không cần trừ khi Space chậm | `RANK_TIMEOUT_MS` | `8000` (mặc định) | |
| **Chỉ sau khi qua cổng precision@5** (thiết kế 5, Phần 4: hơn phương án 0 ≥ 0,1 và không hồ sơ nào kém đi > 0,2) | `RANK_ENABLED` | `true` | Trước đó AI chỉ bật ở local / demo |
| Tắt khẩn cấp | `RANK_ENABLED` | `false` | Railway tự khởi động lại, không cần build |

Kiểm sau khi bật: gọi `GET /api/recommend` bằng tài khoản thử, `meta.source` là `ai`; log Railway không có dòng `[Rank] … lỗi`.

## Câu hỏi còn mở (cần người quyết)

1. ~~Danh sách thay đổi có chủ ý sống ở đâu?~~ **Đã chốt 2026-12-02:** `docs/intentionalChanges.md` trên `dev` (Phần 2 tạo, C01–C28); Phần 3 thêm C29. Không đưa `docs/verify/` vào `dev`.
2. **Ngưỡng `level` cho `ai`** (0.6 / 0.3) là tạm; Phần 4 phải trả về ngưỡng chốt cùng ánh xạ điểm của model được chọn.
3. **Chứng chỉ gửi AI (Q5):** có muốn BE thêm `{ type: 'ielts', score }` quy đổi bằng `toIelts` khi người dùng chỉ có TOEFL / TOEIC không? Lợi: AI có lý do "IELTS … đạt yêu cầu"; hại: câu lý do ghi IELTS cho người không có IELTS. Kế hoạch đang **không** quy đổi.
4. **`blockers` trong `recommendMatch.ruleFit`** không còn được dùng (Q7). Xóa ở một PR dọn sau (kèm chuyển test R20 sang `eligibility`), hay giữ cho script phương án 0 của Phần 4?
5. **`profileGaps`** vẫn tính `english_level` là thiếu khi người dùng chỉ khai `certificates` (cột mới của migration 008). Có đổi danh sách trường cốt lõi sang tính cả `certificates` không? Đổi thì ngưỡng 30% của người dùng hiện có cũng đổi.
6. **Khối "Học bổng tương tự" khi `source = rules` mà không có học bổng cùng quốc gia:** trả mảng rỗng (FE ẩn khối). Có cần nới sang "cùng bậc học bất kể quốc gia" không?

## Tự rà kế hoạch so với thiết kế

| Yêu cầu (`aiRecommend.md`) | Task |
|---|---|
| 4.2 `rankClient` một bản dùng chung, `configs/rank.config.js` (`RANK_URL`, `RANK_KEY`, `RANK_TIMEOUT_MS` 8000, `RANK_ENABLED`), `.env.example` | 1, 2 |
| 4.2 `constants/rank.js`: lô 200, giới hạn ký tự, `kind` hợp lệ | 1 |
| 4.2 zod trong `validations/rank.validation.js`, strip | 1 |
| 4.2 trả `null` khi tắt / quá giờ (`AbortSignal`) / HTTP không 2xx / sai zod; không ném lỗi | 2 (ca tắt: Q2) |
| 4.2 log 1 dòng có lý do + request-id, không có hồ sơ; `/health` không chờ, bỏ qua lỗi | 2 |
| 3 quy ước: `text` = title + summary + field ≤ 2.000, không `description`; `contentHash` sha256; `experience` / `bio` qua `removeContactInfo` ≤ 1.000; `gpa4`, `certificates` quy đổi ở BE; chia lô, gộp theo `score` | 2 |
| 3 kiểm soát: zod parse response mẫu; BE dựng đúng `rankRequest.json` | 1, 2 (Q4) |
| 4.3 bước 1: hồ sơ < 30% → lỗi như cũ | 5 |
| 4.3 bước 2: cột nhẹ, `eligibility`, bỏ `fail` | 4 (cột), 5 |
| 4.3 bước 3–4: `rank()` chia lô; `null` → `ruleFit` / `semanticFit`, lý do `{ kind, text }`, `meta.source = "rules"` | 3, 5 |
| 4.3 bước 5: bản ghi hiển thị 3 bước, đúng thứ tự | 5 |
| 4.3 bước 6: tối đa 1 dòng `checks` từ `unknown` | 4, 5 (Q8) |
| 4.3 response mới, bỏ trường cũ, `level` theo ngưỡng riêng `ai` / `rules` trong `constants/recommend.js` | 4, 5 (Q1, Q9) |
| 4.3 ghi vào danh sách thay đổi, FE đổi ở Phần 5 | 9, mục "Thay đổi response" |
| 4.4 `similar`: công khai, cache RAM 1 giờ / 500 mục, ứng viên đang mở trừ chính nó, dự phòng cùng quốc gia + bậc / ngành theo hạn, tối đa 6, `meta.source` | 4 (model), 6 (Q10, Q11) |
| 4.5 contract: `rankClient` parse mẫu, quá giờ / zod sai / HTTP 500 / tắt → `null`, gọi `/health` | 1, 2 |
| 4.5 contract: `recommend` nhánh AI, dự phòng, lọc `fail`, giữ `unknown` | 5 |
| 4.5 contract: `similar` cache trúng, hết hạn, dự phòng | 6 |
| 4.5 integration: server Node trả file mẫu; bật, tắt, chậm hơn timeout; không cần Python | 8 |
| 7 ngoài phạm vi: không cache `/recommend`, không công tắc admin, không lý do LLM | không làm |
| 8 rủi ro: Space ngủ → `meta.source` + đánh thức nền; PII → `removeContactInfo` + cắt + log không nội dung; gọi bừa → khóa nội bộ, ≤ 200 mục; BE cache `similar` | 2, 6 |
| Swagger `/api-docs` | 7 |
| CLAUDE.md: ba lớp, bản dùng chung, `configs/` đọc env, hằng số ở `constants/`, `AppError`, ≤ 3 thao tác / dòng, không async arrow, query 3 bước, không `SELECT *`, service mới có test, giới hạn dòng | mọi task; kiểm ở Task 10 bước 2 |

**Đã chạy thử ngày 2026-12-01** trong thư mục nháp ngoài repo (bản sao `dev` = `cedc045` từ `/Users/hosynguyen/sgAi`, Node 24.22, `node_modules` cùng `package-lock.json`), với 3 file Phần 2 dựng tạm (stub) theo đúng giao diện ở "Điều kiện trước khi bắt đầu" (stub không thuộc Phần 3):

- `npm run test:contract`: **195 test qua, 0 fail** (160 có sẵn + 35 mới: rankValidation 2, rankClient 11, recommendMatch +1, recommendModel 3, recommendService 11 thay 4 cũ, recommend HTTP +3, similar 8);
- `npm run lint`: 0 lỗi (thêm 1 cảnh báo `no-console` ở `rankClient`);
- `node .claude/hooks/ciConventions.mjs`: 19 file nguồn đổi, không vi phạm;
- `rankClient` gọi dịch vụ `ai/` mock chạy thật trên cổng 8011: response khớp `rankResponse.json` / `similarResponse.json`, 450 mục chia đúng 3 lô (200, 200, 50), sai khóa → `null` + log `http_401` + `GET /health` cùng request-id, timeout 1 ms → `null`; đã tắt server sau khi thử;
- test service cũ chạy với `recommend.service` mới thì fail (10/11), đúng kỳ vọng bước FAIL của Task 5;
- **chưa chạy** `test:integration` (máy không có Docker cho Supabase local): file đã qua `node --check` và chế độ tự bỏ qua; job CI Integration sẽ chạy thật.
