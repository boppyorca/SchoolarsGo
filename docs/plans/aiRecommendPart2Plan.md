# AI gợi ý học bổng: Phần 2 (xét điều kiện + khối "Bạn có đủ điều kiện?") — kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Mục tiêu:** BE xét 5 điều kiện cứng (bậc học, GPA, IELTS, quốc tịch, tuổi tối đa) của một học bổng với hồ sơ người dùng qua `GET /scholarships/:id/eligibility`; FE hiện kết quả trong khối "Bạn có đủ điều kiện?" ở trang chi tiết học bổng. Bảng quy đổi điểm (GPA thang 10 / 5 → 4, TOEFL / TOEIC → IELTS) gom về một nơi để Phần 3 dùng lại khi dựng request `/v1/rank`.

**Kiến trúc:** `constants/eligibility.js` giữ tên tiêu chí, trạng thái, danh sách cột và bảng quy đổi. `utils/eligibility.js` có hai hàm thuần `toGpa4`, `toIelts` (dùng ở ≥ 2 file). `services/eligibility.service.js` có `evaluate(profile, scholarship, today)` đồng bộ, thuần (không gọi DB) và `checkScholarship(userId, scholarshipId)` đọc song song hai model rồi gọi `evaluate`. Route `GET /scholarships/:id/eligibility` đi đúng ba lớp. FE: service + hook TanStack Query + 2 helper có test + 2 component, đủ 4 trạng thái, có dữ liệu demo.

**Công nghệ:** Node.js ESM + Express 5, zod 4, Supabase JS, `node:test`; React 18, TanStack Query 5, Redux Toolkit, Tailwind 3 (token dự án), Heroicons.

**Thiết kế gốc:** `docs/plans/aiRecommend.md` mục 2, 4.1, 4.5, 6, 8. Mẫu kế hoạch: `docs/plans/aiRecommendPart1Plan.md`.

---

## Điều kiện trước khi bắt đầu (bắt buộc)

1. **Phần 1 đã merge:** PR #75 vào `dev`, commit merge `cedc045` (đã có `contracts/rank/`, `ai/`). Task 0 kiểm bằng lệnh; không thấy thì **dừng**.
2. Nhánh làm việc `feat/aiEligibility` tạo từ `upstream/dev`, trong **worktree riêng** `/Users/hosynguyen/sgEligibility`. Không làm ở thư mục chính `/Users/hosynguyen/SchoolarsGo` (đang có file nháp chưa track của người dùng, ví dụ `docs/plans/input.md`).
3. **Không push, không mở PR khi chưa được yêu cầu.** Khi được yêu cầu: PR vào `dev`, CI xanh đủ các check bắt buộc rồi mới merge (CLAUDE.md 1.1).
4. `git add` luôn ghi rõ đường dẫn, không `git add -A`.
5. Phần 3 (agent khác) phụ thuộc giao diện ở mục "Giao diện cố định cho Phần 3": **không đổi tên, không đổi chữ ký**.

---

## Lệch so với spec và các quyết định đã chốt trong kế hoạch

Code thật có vài chỗ khác với giả định của spec. Giao diện cố định vẫn giữ nguyên tên; dưới đây là chỗ lệch và cách xử lý.

| # | Chỗ lệch | Xử lý trong kế hoạch |
|---|---|---|
| L1 | Repo **đã có** `backend/src/utils/gpa.js` xuất `toGpa4(gpa, scale)` trả `undefined` khi sai, dùng ở `profile.service.js` và `cvExtract.service.js`, kèm hằng `GPA_TARGET_SCALE`, `GPA_DECIMALS` trong `constants/cv.js`. Giao diện cố định đòi `utils/eligibility.js` có `toGpa4(value, scale)` trả `null`. | Spec 4.1 nói bảng quy đổi là "nơi quy đổi duy nhất", nên **gộp**: viết `toGpa4` mới trong `utils/eligibility.js`, chuyển 2 chỗ gọi sang, xóa `utils/gpa.js` và 2 hằng trong `constants/cv.js` (Task 2). `cvExtract` giữ hành vi cũ bằng `toGpa4(...) ?? undefined`: bản nháp CV gửi `null` thì FE gửi lại, `z.coerce.number(null)` thành GPA 0. Test hiện có (`cvExtract`, `profileUpdate`) bảo vệ hành vi. |
| L2 | "Bảng quy đổi GPA thang 10 / 5 → 4": code hiện tại (R33, mã có chủ ý C10) quy đổi **tuyến tính** `gpa / thang × 4` (8.5/10 → 3.4, có test). | Giữ tuyến tính, không đổi sang bảng bậc thang (A/B/C). Đổi sang bảng bậc thang là quyết định của vai trò AI (câu hỏi mở Q2). |
| L3 | `utils/helpers.js extractIeltsScore` đang tự có bảng TOEFL → IELTS riêng (94 → 7.5, 79 → 7, 40 → 5…), lệch bảng ETS công bố (94–101 → 7.0, 79–93 → 6.5, 46–59 → 5.5…). | Cho `extractIeltsScore` gọi `toIelts` (một bảng duy nhất, theo ETS). **Thay đổi hành vi có chủ ý:** gợi ý hiện tại (`recommendMatch`) đọc IELTS từ `english_level` dạng "TOEFL iBT 100" sẽ nhận 7.0 thay vì 7.5. Ghi vào CHANGELOG và mục "Thay đổi có chủ ý" (Task 12). |
| L4 | `scholarships.eligible_nationalities` và `max_age` (migration 008) **không có nguồn nào ghi**: ingestion (`ingestion/toRow.js`) và form admin (`validations/admin.validation.js`) đều không có hai cột này. Migration 008 ghi chú "NULL = nhận mọi quốc tịch", còn spec 4.1 nói học bổng không ghi yêu cầu thì `unknown`. | Theo **spec** (giao diện cố định cũng chốt luật `overall`): NULL / mảng rỗng → `unknown`. Hệ quả: với dữ liệu hiện nay hầu hết học bổng có `overall = unknown` (không bao giờ `eligible`), trừ khi có `fail`. Câu hỏi mở Q1. Ghi vào `docs/pendingWork.md` (Task 12). |
| L5 | Hồ sơ chỉ có `birth_year`, không có ngày sinh. | `maxAge` có thêm một nhánh `unknown`: sát tuổi (đủ hay không tùy ngày sinh). Chỉ `fail` khi tuổi nhỏ nhất có thể (`năm nay − năm sinh − 1`) vẫn > `max_age`, đúng luật `recommendMatch #age` đang chạy. |
| L6 | Spec chỉ nói "không tìm thấy học bổng thì 404". | `findEligibilityById` dùng cùng điều kiện với trang chi tiết (`is_active = true` và chưa quá hạn): học bổng đã tắt / hết hạn cũng 404, để trang chi tiết và khối điều kiện nhất quán. |
| L7 | Spec mục 6: "hook TanStack Query trong `hooks/`". | Hook chỉ một trang dùng nên đặt ở `pages/scholarshipDetail/hooks/useEligibility.js` (R11). Hàm gọi API đặt ở `services/scholarship.service.js` như spec. |
| L8 | Hồ sơ có **hai** nguồn điểm tiếng Anh: `english_level` (chữ tự do, "IELTS 7.0") và `certificates` (JSONB `[{ type, score }]`, migration 008). | `evaluate` lấy điểm IELTS **cao nhất** từ cả hai nguồn; `have` ghi rõ nếu là điểm quy đổi: `"7.0 (quy đổi từ TOEFL iBT 100)"`. |
| L9 | `profiles.gpa` đã lưu theo thang 4 (`profile.service #normalizeGpa`, `gpa_scale` luôn `'4.0'`). | `evaluate` gọi `toGpa4(profile.gpa)` (thang mặc định 4) chỉ để kiểm khoảng 0–4 và làm tròn; không đọc `gpa_scale`. |
| L10 | Bản demo GitHub Pages hiện **tự đăng xuất ngay sau khi tải**: `useSessionBootstrap` gọi `GET /auth/me`, `demoAdapter` không có route này nên trả lỗi → `loggedOut()`. Không sửa thì khối mới chỉ hiện trạng thái "khách" trên demo. | Thêm route `/auth/me` vào `demoAdapter` (Task 11). Lỗi có từ trước, ghi vào Nhật ký quy tắc. |
| L11 | Phát hiện khi chạy thử: `cn()` (tailwind-merge) **bỏ cỡ chữ tự đặt** `text-label` khi gộp với class màu `text-open-fg` (`twMerge('text-label … text-open-fg')` → mất `text-label`). | Nhãn trạng thái ghép class bằng template string, không qua `cn()`; ghi vào Nhật ký quy tắc (Task 12). |
| L12 | Spec 4.1 nhắc "kèm gợi ý điền hồ sơ" cho `unknown` do hồ sơ thiếu, nhưng giao diện cố định chỉ có `{ criterion, status, need, have }`. | Quy ước đọc: `need === null` = học bổng không ghi yêu cầu; `have === null` = hồ sơ thiếu. FE (`hasProfileGap`) hiện link "Bổ sung hồ sơ để xét đủ" khi có `unknown` với `need` khác null và `have` null. Không thêm trường mới. |

---

## Giao diện cố định cho Phần 3 (đúng từng chữ)

| Thứ | Nội dung |
|---|---|
| `backend/src/constants/eligibility.js` | `CRITERION = { DEGREE: 'degree', GPA: 'gpa', IELTS: 'ielts', NATIONALITY: 'nationality', MAX_AGE: 'maxAge' }`, `STATUS = { PASS: 'pass', FAIL: 'fail', UNKNOWN: 'unknown' }`, `OVERALL = { ELIGIBLE: 'eligible', INELIGIBLE: 'ineligible', UNKNOWN: 'unknown' }` (đều `Object.freeze`), `ELIGIBILITY_PROFILE_COLUMNS`, `ELIGIBILITY_SCHOLARSHIP_COLUMNS`, bảng quy đổi `IELTS_EQUIVALENTS` + `GPA4_SCALE`, `GPA4_DECIMALS`, `CERTIFICATE`, `IELTS_MAX_SCORE`, chữ hiển thị `DEGREE_LABELS`, `ELIGIBILITY_TEXT` |
| `backend/src/utils/eligibility.js` | `toGpa4(value, scale = 4)` → số thang 4 làm tròn 2 chữ số, hoặc `null` khi thiếu / không phải số / âm / lớn hơn thang / thang ≤ 0. `toIelts(type, score)` → IELTS tương đương hoặc `null` (loại không quy đổi được, thiếu điểm, ngoài thang). `type` không phân biệt hoa thường, bỏ ký tự ngoài a–z: `"TOEFL iBT"`, `"toefl-ibt"`, `"IELTS Academic"` đều nhận |
| `backend/src/services/eligibility.service.js` | `export default new EligibilityService();` có `evaluate(profile, scholarship, today)` **đồng bộ, thuần** → `{ overall, checks: [{ criterion, status, need, have }] }`, `checks` luôn đủ 5 mục theo thứ tự degree, gpa, ielts, nationality, maxAge. `today` là chuỗi `'YYYY-MM-DD'` giờ VN (`vnToday()` ở `utils/deadline.js`). Thêm `async checkScholarship(userId, scholarshipId)` cho route |
| `overall` | `ineligible` nếu có ≥ 1 `fail`; `unknown` nếu không có `fail` nhưng có `unknown`; còn lại `eligible` |
| `need` / `have` | Chuỗi tiếng Việt hoặc `null`. `need === null`: học bổng không ghi yêu cầu. `have === null`: hồ sơ thiếu giá trị |
| Route | `GET /api/scholarships/:id/eligibility` (`auth`, `validate(scholarshipIdParamsSchema, 'params')`) → `res.success({ overall, checks })`; 400 `VALIDATION_ERROR` khi `id` không phải UUID; 401 khi chưa đăng nhập; 404 `SCHOLARSHIP_NOT_FOUND` |

**Cột `evaluate` đọc** (Phần 3 phải SELECT đủ; hằng là chuỗi cách nhau dấu phẩy, dùng thẳng cho `.select()` của Supabase):

- `ELIGIBILITY_PROFILE_COLUMNS = 'gpa, english_level, certificates, target_degree, nationality, birth_year'`
- `ELIGIBILITY_SCHOLARSHIP_COLUMNS = 'id, degree, degree_source, min_gpa, min_ielts, eligible_nationalities, max_age'`

Ghi chú cho Phần 3: `evaluate` nhận được cả số lẫn chuỗi số (pg trả `numeric` thành chuỗi, `"0.00"` vẫn coi là không có yêu cầu), nhưng `recommend.model.findCandidates` nên giữ `min_gpa::float8`, `min_ielts::float8` như hiện nay. `findCandidates` hiện đã SELECT đủ các cột học bổng ở trên. `findProfileByUserId` đọc `PROFILE_UPDATABLE_FIELDS` nên đã có đủ cột hồ sơ.

**Bảng trạng thái từng tiêu chí** (đã cài và có test):

| Tiêu chí | `pass` | `fail` | `unknown` |
|---|---|---|---|
| `degree` (so `profiles.target_degree` với `scholarships.degree`) | học bổng `Any`; hoặc hồ sơ `Any`; hoặc trùng bậc | khác bậc **và** `degree_source` ∈ `RECOMMEND_TRUSTED_DEGREE_SOURCES` (`category`, `title`, `admin`) | học bổng không ghi bậc; hồ sơ chưa có `target_degree`; khác bậc nhưng nguồn chưa tin (`body`, `ai`, NULL) — khi đó `need` có đuôi "(chưa chắc, xem bài gốc)" |
| `gpa` (`profiles.gpa` thang 4 với `min_gpa`) | `gpa ≥ min_gpa` | `gpa < min_gpa` | `min_gpa` NULL / 0; hồ sơ chưa có GPA |
| `ielts` (điểm cao nhất từ `certificates` + `english_level`) | `≥ min_ielts` | `< min_ielts` | `min_ielts` NULL / 0; hồ sơ không có điểm quy đổi được (CEFR, PTE…) |
| `nationality` (`profiles.nationality` trong `eligible_nationalities`, không phân biệt hoa thường) | có trong danh sách | không có | danh sách NULL / rỗng; hồ sơ chưa có quốc tịch |
| `maxAge` (`birth_year`, `max_age`, năm của `today`) | `năm nay − năm sinh ≤ max_age` | `năm nay − năm sinh − 1 > max_age` | `max_age` NULL; hồ sơ chưa có năm sinh; sát tuổi (tùy ngày sinh) |

---

## Bản đồ file

| File | Việc |
|---|---|
| `backend/src/constants/eligibility.js` (mới) | Tiêu chí, trạng thái, cột, bảng quy đổi, chữ hiển thị |
| `backend/src/utils/eligibility.js` (mới) | `toGpa4`, `toIelts` |
| `backend/src/utils/gpa.js` (xóa) | Gộp vào `utils/eligibility.js` (L1) |
| `backend/src/constants/cv.js` | Bỏ `GPA_TARGET_SCALE`, `GPA_DECIMALS` (không còn nơi dùng) |
| `backend/src/services/profile.service.js`, `backend/src/services/cvExtract.service.js` | Import `toGpa4` từ `utils/eligibility.js` |
| `backend/src/utils/helpers.js` | `extractIeltsScore` dùng `toIelts` (L3) |
| `backend/src/models/scholarship.model.js` | `findEligibilityById(id)` |
| `backend/src/models/profile.model.js` | `findEligibilityByUserId(userId)` |
| `backend/src/services/eligibility.service.js` (mới) | `evaluate`, `checkScholarship` |
| `backend/src/validations/scholarship.validation.js` | `scholarshipIdParamsSchema` |
| `backend/src/controllers/scholarship.controller.js` | `getEligibility` |
| `backend/src/routes/scholarships.routes.js` | `GET /:id/eligibility` |
| `backend/src/docs/swagger/scholarships.paths.js` | Đặc tả `/api/scholarships/{id}/eligibility` |
| `backend/tests/contracts/eligibilityConvert.contract.test.js` (mới) | `toGpa4`, `toIelts`, `extractIeltsScore` |
| `backend/tests/contracts/eligibility.contract.test.js` (mới) | `evaluate` (mỗi tiêu chí đủ 3 trạng thái), `checkScholarship` (đúng, hồ sơ rỗng, không tìm thấy) |
| `backend/tests/contracts/eligibilityRoute.contract.test.js` (mới) | Router thật: 401, 400 (UUID sai), 404, 200 |
| `backend/tests/integration/eligibility.test.js` (mới) | Supabase local: đúng tên cột, học bổng tắt → 404 |
| `frontend/src/services/scholarship.service.js` | `getEligibility(id)` |
| `frontend/src/utils/session.js` (+ test), `frontend/src/components/common/ProtectedRoute.jsx` | `buildLoginPath` dùng chung (R2) |
| `frontend/src/pages/scholarshipDetail/constants/eligibility.js` (mới) + `constants/index.js` | Nhãn tiêu chí, trạng thái + tông màu, câu kết luận |
| `frontend/src/pages/scholarshipDetail/helpers/buildEligibilityRows.js`, `hasProfileGap.js` (mới, có test) + `helpers/index.js` | Dựng dòng hiển thị; có thiếu hồ sơ không |
| `frontend/src/pages/scholarshipDetail/hooks/useEligibility.js` (mới) + `hooks/index.js` | TanStack Query, chỉ gọi khi đã đăng nhập |
| `frontend/src/pages/scholarshipDetail/components/eligibilityPanel/index.jsx`, `eligibilityList/index.jsx` (mới) | Khối 4 trạng thái; danh sách kết quả |
| `frontend/src/pages/scholarshipDetail/index.jsx` | Gắn khối vào cột phụ |
| `frontend/src/hooks/useProfile.js` | Sửa hồ sơ thì làm mới `['eligibility']` |
| `frontend/src/utils/demo/demoData.js`, `demoAdapter.js` | Dữ liệu demo + route `/scholarships/:id/eligibility`, `/auth/me` |
| `docs/api.md`, `CHANGELOG.md`, `docs/pendingWork.md`, `docs/frontendRules/frontendRules.md` | Tài liệu |

Giới hạn số dòng sau khi sửa (đã đo): `eligibility.service.js` 163 / 200, `scholarship.model.js` 143 / 250, `scholarship.controller.js` 30 / 100, `eligibilityPanel` 49 / 200, `eligibilityList` 38 / 200, `useEligibility.js` 31 / 150.

---

### Task 0: Worktree và nhánh làm việc

- [ ] **Bước 1: Kiểm Phần 1 đã vào `dev`, tạo worktree từ `upstream/dev`**

```bash
cd /Users/hosynguyen/SchoolarsGo
git fetch upstream
git merge-base --is-ancestor cedc045 upstream/dev && echo "dev đã có Phần 1"
git worktree add -b feat/aiEligibility /Users/hosynguyen/sgEligibility upstream/dev
cd /Users/hosynguyen/sgEligibility
git status --short
```

Kỳ vọng: in `dev đã có Phần 1`; `git status --short` rỗng. Không có dòng đó thì **dừng**.

- [ ] **Bước 2: Cài phụ thuộc, chạy mốc**

```bash
cd /Users/hosynguyen/sgEligibility/backend && npm ci && npm run test:contract 2>&1 | grep -E "^ℹ (tests|fail)" && npm run lint 2>&1 | grep problems
cd /Users/hosynguyen/sgEligibility/frontend && npm ci && npm test 2>&1 | grep -E "^ℹ (tests|fail)"
```

Kỳ vọng (mốc `dev` ngày 2026-12-01): BE `tests 160`, `fail 0`, lint `42 problems (0 errors, 42 warnings)`; FE `tests 136`, `fail 0`. Số khác thì ghi lại làm mốc mới, không dừng.

Mọi lệnh bên dưới chạy trong `/Users/hosynguyen/sgEligibility`.

---

### Task 1: Bảng quy đổi và hàm `toGpa4`, `toIelts`

**Files:**
- Create: `backend/src/constants/eligibility.js`
- Create: `backend/src/utils/eligibility.js`
- Test: `backend/tests/contracts/eligibilityConvert.contract.test.js`

- [ ] **Bước 1: Viết test (chưa có code)**

`backend/tests/contracts/eligibilityConvert.contract.test.js`:

```js
import test from 'node:test';
import assert from 'node:assert/strict';

import { toGpa4, toIelts } from '~/utils/eligibility.js';
import { extractIeltsScore } from '~/utils/helpers.js';

test('toGpa4: thang 10 / 5 / 4 quy về thang 4, làm tròn 2 chữ số', () => {
  assert.equal(toGpa4(8.5, 10), 3.4);
  assert.equal(toGpa4(4.2, 5), 3.36);
  assert.equal(toGpa4(3.456, 4), 3.46);
  assert.equal(toGpa4('3.40'), 3.4, 'pg trả numeric thành chuỗi; thiếu thang thì là thang 4');
});

test('toGpa4: thiếu, âm, vượt thang hoặc thang sai thì null', () => {
  assert.equal(toGpa4(null, 4), null);
  assert.equal(toGpa4(undefined), null);
  assert.equal(toGpa4('', 10), null);
  assert.equal(toGpa4('abc', 10), null);
  assert.equal(toGpa4(-1, 10), null);
  assert.equal(toGpa4(5, 4), null);
  assert.equal(toGpa4(3, 0), null);
  assert.equal(toGpa4(3, null), null);
});

test('toIelts: IELTS giữ nguyên, TOEFL iBT theo bảng ETS, TOEIC theo cận dưới', () => {
  assert.equal(toIelts('IELTS', 7), 7);
  assert.equal(toIelts('ielts academic', '6.5'), 6.5);
  assert.equal(toIelts('TOEFL iBT', 120), 9);
  assert.equal(toIelts('TOEFL', 100), 7);
  assert.equal(toIelts('toefl-ibt', 94), 7);
  assert.equal(toIelts('TOEFL', 93), 6.5);
  assert.equal(toIelts('TOEFL', 0), 4);
  assert.equal(toIelts('TOEIC', 990), 7.5);
  assert.equal(toIelts('TOEIC', 800), 6.5);
  assert.equal(toIelts('TOEIC', 600), 4);
});

test('toIelts: loại không quy đổi được, thiếu điểm, điểm ngoài thang thì null', () => {
  assert.equal(toIelts('CEFR', 5), null);
  assert.equal(toIelts(null, 7), null);
  assert.equal(toIelts('IELTS', undefined), null);
  assert.equal(toIelts('IELTS', 9.5), null);
  assert.equal(toIelts('TOEFL', 121), null);
  assert.equal(toIelts('TOEIC', 5), null);
  assert.equal(toIelts('IELTS', -1), null);
});
```

Dòng `import { extractIeltsScore } …` chưa dùng ở task này; Task 2 thêm test dùng nó. ESLint không quét `tests/` nên không báo.

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/eligibilityConvert.contract.test.js`
Kỳ vọng: lỗi không tìm thấy module `src/utils/eligibility.js` (`ERR_MODULE_NOT_FOUND`).

- [ ] **Bước 3: Viết code**

`backend/src/constants/eligibility.js`:

```js
// Hằng số xét điều kiện học bổng (eligibility.service, utils/eligibility.js) và bảng quy đổi điểm.
// Nơi quy đổi duy nhất: xét điều kiện (GET /scholarships/:id/eligibility) và dựng request /v1/rank cùng đọc ở đây.

const CRITERION = Object.freeze({ DEGREE: 'degree', GPA: 'gpa', IELTS: 'ielts', NATIONALITY: 'nationality', MAX_AGE: 'maxAge' });
const STATUS = Object.freeze({ PASS: 'pass', FAIL: 'fail', UNKNOWN: 'unknown' });
const OVERALL = Object.freeze({ ELIGIBLE: 'eligible', INELIGIBLE: 'ineligible', UNKNOWN: 'unknown' });

// Cột evaluate() đọc. Model nào đưa bản ghi vào evaluate() phải SELECT đủ các cột này
const ELIGIBILITY_PROFILE_COLUMNS = 'gpa, english_level, certificates, target_degree, nationality, birth_year';
const ELIGIBILITY_SCHOLARSHIP_COLUMNS = 'id, degree, degree_source, min_gpa, min_ielts, eligible_nationalities, max_age';

// GPA lưu và so theo thang 4 (profiles.gpa có CHECK 0–4, scholarships.min_gpa thang 4). Thang 5 / 10 quy đổi tuyến tính
const GPA4_SCALE = 4;
const GPA4_DECIMALS = 2;

// Loại chứng chỉ quy đổi được sang IELTS. Khóa so với `type` đã bỏ ký tự ngoài a–z ("TOEFL iBT" → "toeflibt")
const CERTIFICATE = Object.freeze({ IELTS: 'ielts', TOEFL: 'toefl', TOEIC: 'toeic' });
const IELTS_MAX_SCORE = 9;

// Bảng quy đổi sang IELTS: bands = [điểm tối thiểu, IELTS tương đương], xếp giảm dần. Điểm ngoài thang → không quy đổi
const IELTS_EQUIVALENTS = Object.freeze({
  // TOEFL iBT (0–120): bảng so sánh ETS công bố
  [CERTIFICATE.TOEFL]: Object.freeze({
    max: 120,
    bands: [[118, 9], [115, 8.5], [110, 8], [102, 7.5], [94, 7], [79, 6.5], [60, 6], [46, 5.5], [35, 5], [32, 4.5], [0, 4]],
  }),
  // TOEIC Listening & Reading (10–990): không có bảng chính thức; lấy cận dưới bảng phổ biến để không báo "Đạt" nhầm
  [CERTIFICATE.TOEIC]: Object.freeze({
    max: 990,
    bands: [[905, 7.5], [785, 6.5], [605, 5], [405, 4], [10, 3]],
  }),
});

// Chữ hiển thị need / have (tiếng Việt)
const DEGREE_LABELS = Object.freeze({ Bachelor: 'Đại học', Master: 'Thạc sĩ', PhD: 'Tiến sĩ', Any: 'Mọi bậc học' });
const ELIGIBILITY_TEXT = Object.freeze({
  untrustedDegree: label => `${label} (chưa chắc, xem bài gốc)`,
  gpa: score => `${score}/4`,
  convertedIelts: (ielts, type, score) => `${ielts} (quy đổi từ ${type} ${score})`,
  maxAge: age => `tối đa ${age} tuổi`,
  birthYear: year => `sinh năm ${year}`,
});

export {
  CRITERION, STATUS, OVERALL,
  ELIGIBILITY_PROFILE_COLUMNS, ELIGIBILITY_SCHOLARSHIP_COLUMNS,
  GPA4_SCALE, GPA4_DECIMALS, CERTIFICATE, IELTS_MAX_SCORE, IELTS_EQUIVALENTS,
  DEGREE_LABELS, ELIGIBILITY_TEXT,
};
```

`backend/src/utils/eligibility.js`:

```js
import { GPA4_SCALE, GPA4_DECIMALS, CERTIFICATE, IELTS_MAX_SCORE, IELTS_EQUIVALENTS } from '~/constants/eligibility.js';

// Quy đổi điểm dùng chung: xét điều kiện (eligibility.service), hồ sơ (profile.service), CV (cvExtract.service),
// chữ english_level (utils/helpers.js) và dựng request /v1/rank. Bảng số ở constants/eligibility.js.

// Rỗng (null, undefined, '') hoặc không phải số → null. pg trả numeric thành chuỗi nên nhận cả chuỗi số
function toNumberOrNull(value) {
  if (value === null || value === undefined || value === '') return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

/** GPA theo thang `scale` (mặc định 4) → thang 4, làm tròn 2 chữ số. Thiếu, âm, lớn hơn thang hoặc thang sai → null. */
function toGpa4(value, scale = GPA4_SCALE) {
  const gpa = toNumberOrNull(value);
  const maxScore = toNumberOrNull(scale);
  if (gpa === null || maxScore === null || maxScore <= 0) return null;
  if (gpa < 0 || gpa > maxScore) return null;
  const converted = (gpa / maxScore) * GPA4_SCALE;
  return Number(converted.toFixed(GPA4_DECIMALS));
}

// "IELTS Academic", "TOEFL iBT", "toeic" → khóa của CERTIFICATE; loại khác (CEFR, PTE…) → null
function certificateKey(type) {
  const lowered = String(type ?? '').toLowerCase();
  const letters = lowered.replace(/[^a-z]/g, '');
  return Object.values(CERTIFICATE).find(key => letters.startsWith(key)) ?? null;
}

/** Điểm chứng chỉ → IELTS tương đương. Loại không quy đổi được, thiếu điểm hoặc điểm ngoài thang → null. */
function toIelts(type, score) {
  const key = certificateKey(type);
  const value = toNumberOrNull(score);
  if (key === null || value === null || value < 0) return null;
  if (key === CERTIFICATE.IELTS) return value <= IELTS_MAX_SCORE ? value : null;
  const table = IELTS_EQUIVALENTS[key];
  if (value > table.max) return null;
  const band = table.bands.find(([minScore]) => value >= minScore);
  return band ? band[1] : null;
}

export { toGpa4, toIelts };
```

- [ ] **Bước 4: Chạy lại, kỳ vọng PASS**

Run: lệnh ở Bước 2.
Kỳ vọng: `tests 4`, `pass 4`, `fail 0`.

- [ ] **Bước 5: Commit**

```bash
git add backend/src/constants/eligibility.js backend/src/utils/eligibility.js backend/tests/contracts/eligibilityConvert.contract.test.js
git commit -m "feat: bảng quy đổi GPA / TOEFL / TOEIC sang thang 4 và IELTS (toGpa4, toIelts)"
```

---

### Task 2: Gộp các chỗ quy đổi cũ về một nơi

**Files:**
- Modify: `backend/src/utils/helpers.js` (hàm `extractIeltsScore`, dòng 1–25)
- Modify: `backend/src/services/profile.service.js:3`
- Modify: `backend/src/services/cvExtract.service.js:6`, `#toDraft`
- Modify: `backend/src/constants/cv.js` (dòng `GPA_TARGET_SCALE`, `GPA_DECIMALS` và danh sách export)
- Delete: `backend/src/utils/gpa.js`
- Test: `backend/tests/contracts/eligibilityConvert.contract.test.js`

- [ ] **Bước 1: Thêm test cho `extractIeltsScore` vào cuối `eligibilityConvert.contract.test.js`**

```js
test('extractIeltsScore đọc english_level qua cùng bảng quy đổi', () => {
  assert.equal(extractIeltsScore('IELTS 7.5'), 7.5);
  assert.equal(extractIeltsScore('IELTS 10'), null);
  assert.equal(extractIeltsScore('TOEFL iBT 100'), 7, 'trước đây 7.5: đổi theo bảng ETS (thay đổi có chủ ý)');
  assert.equal(extractIeltsScore('Tiếng Anh khá'), null);
  assert.equal(extractIeltsScore(null), null);
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/eligibilityConvert.contract.test.js`
Kỳ vọng: 1 test hỏng, `7.5 !== 7` (bảng TOEFL cũ trong `helpers.js`).

- [ ] **Bước 3: Cho `extractIeltsScore` dùng `toIelts`**

Trong `backend/src/utils/helpers.js`, thay toàn bộ đoạn từ đầu file tới hết hàm `extractIeltsScore` (dòng 1–25) bằng:

```js
import { CERTIFICATE } from '~/constants/eligibility.js';
import { toIelts } from '~/utils/eligibility.js';

/** Lấy điểm IELTS từ chuỗi như "IELTS 7.5" hoặc "TOEFL iBT 100" (quy đổi theo constants/eligibility.js). Không nhận ra → null. */
const extractIeltsScore = englishLevel => {
  if (!englishLevel) return null;

  const ieltsMatch = englishLevel.match(/IELTS\s*(\d+\.?\d*)/i);
  if (ieltsMatch) return toIelts(CERTIFICATE.IELTS, ieltsMatch[1]);

  const toeflMatch = englishLevel.match(/TOEFL\s*i?BT?\s*(\d+)/i);
  if (toeflMatch) return toIelts(CERTIFICATE.TOEFL, toeflMatch[1]);

  return null;
};
```

Các hàm `formatCurrency`, `formatDeadline`, `isUuid` và dòng `export` giữ nguyên.

- [ ] **Bước 4: Chuyển `toGpa4` sang `utils/eligibility.js`, xóa `utils/gpa.js`**

`backend/src/services/profile.service.js` dòng 3:

```js
import { toGpa4 } from '~/utils/eligibility.js';
```

`backend/src/services/cvExtract.service.js`: dòng 6 đổi thành `import { toGpa4 } from '~/utils/eligibility.js';` và `#toDraft` thành:

```js
  #toDraft(parsed) {
    const gpa4 = toGpa4(parsed.gpa, parsed.gpa_scale);
    return {
      // Không đọc được thì bỏ hẳn trường (undefined), không gửi null: FE gửi lại null thì z.coerce biến thành GPA 0
      gpa: gpa4 ?? undefined,
      certificates: parsed.certificates?.filter(certificate => this.#hasValidScore(certificate)),
      birth_year: parsed.birth_year,
      current_degree: parsed.current_degree,
      major: parsed.major,
      experience: parsed.experience,
    };
  }
```

`backend/src/constants/cv.js`: xóa hai dòng

```js
const GPA_TARGET_SCALE = 4;
const GPA_DECIMALS = 2;
```

và trong `export { … }` đổi dòng `CV_IELTS_NAME, CV_IELTS_MAX_SCORE, GPA_TARGET_SCALE, GPA_DECIMALS,` thành `CV_IELTS_NAME, CV_IELTS_MAX_SCORE,`.

```bash
git rm backend/src/utils/gpa.js
grep -rn "utils/gpa\|GPA_TARGET_SCALE\|GPA_DECIMALS" backend/src backend/tests
```

Kỳ vọng: `grep` không in gì.

- [ ] **Bước 5: Chạy toàn bộ test BE + lint**

```bash
cd backend && npm run test:contract 2>&1 | grep -E "^ℹ (tests|pass|fail)" && npm run test:ingestion 2>&1 | grep -E "^ℹ (pass|fail)" && npm run lint 2>&1 | grep problems
```

Kỳ vọng: contract `tests 165`, `fail 0` (gồm `cvExtract`: GPA 8.5/10 → 3.4, GPA 5 thang 4 → `undefined`); ingestion `fail 0`; lint `0 errors, 42 warnings`.

- [ ] **Bước 6: Commit**

```bash
git add backend/src/utils/helpers.js backend/src/services/profile.service.js backend/src/services/cvExtract.service.js backend/src/constants/cv.js backend/tests/contracts/eligibilityConvert.contract.test.js
git commit -m "refactor: một nơi quy đổi điểm, extractIeltsScore và toGpa4 dùng constants/eligibility.js"
```

(`git rm` ở Bước 4 đã đưa việc xóa `utils/gpa.js` vào commit.)

---

### Task 3: Model đọc cột xét điều kiện

**Files:**
- Modify: `backend/src/models/scholarship.model.js` (import + method mới sau `findByIdOrSlug`)
- Modify: `backend/src/models/profile.model.js` (import + method mới cuối class)

Model chỉ truy vấn, không có nghiệp vụ. Test qua model giả ở Task 4 và qua DB thật ở Task 7.

- [ ] **Bước 1: `scholarship.model.js`**

Thêm import sau dòng `import * as database from '~/configs/database.config.js';`:

```js
import { ELIGIBILITY_SCHOLARSHIP_COLUMNS } from '~/constants/eligibility.js';
```

Thêm method ngay sau `findByIdOrSlug` (trước `#notExpired`):

```js
  /** Cột xét điều kiện của một học bổng đang mở (cùng điều kiện với trang chi tiết). Không có / đã tắt / hết hạn → null. */
  async findEligibilityById(id) {
    const { data, error } = await getSupabase()
      .from('scholarships')
      .select(ELIGIBILITY_SCHOLARSHIP_COLUMNS)
      .eq('id', id)
      .eq('is_active', true)
      .or(this.#notExpired())
      .maybeSingle();
    if (error) throw error;
    return data;
  }
```

- [ ] **Bước 2: `profile.model.js`**

Thêm import sau dòng `import { PROFILE_UPDATABLE_FIELDS } from '~/constants/profile.js';`:

```js
import { ELIGIBILITY_PROFILE_COLUMNS } from '~/constants/eligibility.js';
```

Thêm method cuối class (sau `upsertProfile`):

```js
  /** Cột xét điều kiện của hồ sơ. Chưa có hồ sơ → null (không tạo hồ sơ rỗng như findByUserId). */
  async findEligibilityByUserId(userId) {
    const { data, error } = await getSupabase()
      .from('profiles')
      .select(ELIGIBILITY_PROFILE_COLUMNS)
      .eq('user_id', userId)
      .maybeSingle();
    if (error) throw error;
    return data;
  }
```

Index: `scholarships.id` là khóa chính, `profiles.user_id` đã có `idx_profiles_user_id` (000_baseline). Không cần migration.

- [ ] **Bước 3: Lint**

Run: `cd backend && npx eslint src/models/scholarship.model.js src/models/profile.model.js`
Kỳ vọng: 0 lỗi (14 cảnh báo `no-param-reassign` cũ của `#applyFilters`).

- [ ] **Bước 4: Commit**

```bash
git add backend/src/models/scholarship.model.js backend/src/models/profile.model.js
git commit -m "feat: model đọc cột xét điều kiện của học bổng và hồ sơ"
```

---

### Task 4: `eligibility.service`

**Files:**
- Create: `backend/src/services/eligibility.service.js`
- Test: `backend/tests/contracts/eligibility.contract.test.js`

- [ ] **Bước 1: Viết test**

`backend/tests/contracts/eligibility.contract.test.js` (mỗi tiêu chí đủ `pass` / `fail` / `unknown`; `checkScholarship`: đúng, hồ sơ chưa có, không tìm thấy):

```js
import test from 'node:test';
import assert from 'node:assert/strict';

import { mockService, srcUrl } from './helpers/mockService.js';

// Service gọi model đã import nên giả lập cả hai model trước khi nạp service
const scholarshipModelRef = mockService(srcUrl('models/scholarship.model.js'));
const profileModelRef = mockService(srcUrl('models/profile.model.js'));
const { default: eligibilityService } = await import('~/services/eligibility.service.js');

const TODAY = '2026-12-01';

const PROFILE = {
  gpa: 3.4, english_level: null, certificates: [{ type: 'IELTS', score: 7 }],
  target_degree: 'Master', nationality: 'vn', birth_year: 2000,
};

const SCHOLARSHIP = {
  id: '3f2504e0-4f89-41d3-9a0c-0305e82c3301', degree: 'Master', degree_source: 'title',
  min_gpa: 3, min_ielts: 6.5, eligible_nationalities: ['VN', 'LA'], max_age: 35,
};

function checkOf(profile, scholarship, criterion) {
  const result = eligibilityService.evaluate(profile, scholarship, TODAY);
  return result.checks.find(check => check.criterion === criterion);
}

test('evaluate: hồ sơ đạt đủ 5 tiêu chí thì eligible, đúng thứ tự và chữ need / have', () => {
  const result = eligibilityService.evaluate(PROFILE, SCHOLARSHIP, TODAY);
  assert.equal(result.overall, 'eligible');
  assert.deepEqual(result.checks, [
    { criterion: 'degree', status: 'pass', need: 'Thạc sĩ', have: 'Thạc sĩ' },
    { criterion: 'gpa', status: 'pass', need: '3.0/4', have: '3.4/4' },
    { criterion: 'ielts', status: 'pass', need: '6.5', have: '7.0' },
    { criterion: 'nationality', status: 'pass', need: 'VN, LA', have: 'VN' },
    { criterion: 'maxAge', status: 'pass', need: 'tối đa 35 tuổi', have: 'sinh năm 2000' },
  ]);
});

test('degree: pass / fail (nguồn tin cậy) / unknown (nguồn chưa tin, học bổng hoặc hồ sơ thiếu)', () => {
  assert.equal(checkOf(PROFILE, { ...SCHOLARSHIP, degree: 'Any' }, 'degree').status, 'pass');
  assert.equal(checkOf({ ...PROFILE, target_degree: 'Any' }, SCHOLARSHIP, 'degree').status, 'pass');

  const fail = checkOf(PROFILE, { ...SCHOLARSHIP, degree: 'PhD' }, 'degree');
  assert.deepEqual(fail, { criterion: 'degree', status: 'fail', need: 'Tiến sĩ', have: 'Thạc sĩ' });

  const untrusted = checkOf(PROFILE, { ...SCHOLARSHIP, degree: 'PhD', degree_source: 'body' }, 'degree');
  assert.deepEqual(untrusted, { criterion: 'degree', status: 'unknown', need: 'Tiến sĩ (chưa chắc, xem bài gốc)', have: 'Thạc sĩ' });
  assert.equal(checkOf(PROFILE, { ...SCHOLARSHIP, degree: 'PhD', degree_source: null }, 'degree').status, 'unknown');
  assert.equal(checkOf(PROFILE, { ...SCHOLARSHIP, degree: null }, 'degree').status, 'unknown');
  assert.deepEqual(checkOf({ ...PROFILE, target_degree: null }, SCHOLARSHIP, 'degree'),
    { criterion: 'degree', status: 'unknown', need: 'Thạc sĩ', have: null });
});

test('gpa: pass / fail / unknown; min_gpa 0 hoặc chuỗi số từ pg vẫn đúng', () => {
  assert.equal(checkOf(PROFILE, { ...SCHOLARSHIP, min_gpa: '3.40' }, 'gpa').status, 'pass');
  assert.deepEqual(checkOf(PROFILE, { ...SCHOLARSHIP, min_gpa: 3.5 }, 'gpa'),
    { criterion: 'gpa', status: 'fail', need: '3.5/4', have: '3.4/4' });
  assert.deepEqual(checkOf(PROFILE, { ...SCHOLARSHIP, min_gpa: 0 }, 'gpa'),
    { criterion: 'gpa', status: 'unknown', need: null, have: '3.4/4' });
  assert.deepEqual(checkOf({ ...PROFILE, gpa: null }, SCHOLARSHIP, 'gpa'),
    { criterion: 'gpa', status: 'unknown', need: '3.0/4', have: null });
  assert.equal(checkOf({ ...PROFILE, gpa: 3.25 }, { ...SCHOLARSHIP, min_gpa: 3.25 }, 'gpa').have, '3.25/4');
});

test('ielts: lấy điểm cao nhất từ chứng chỉ (có quy đổi) và english_level', () => {
  const toefl = { ...PROFILE, certificates: [{ type: 'TOEFL iBT', score: 100 }, { type: 'CEFR', level: 'B2' }] };
  assert.deepEqual(checkOf(toefl, SCHOLARSHIP, 'ielts'),
    { criterion: 'ielts', status: 'pass', need: '6.5', have: '7.0 (quy đổi từ TOEFL iBT 100)' });

  const textOnly = { ...PROFILE, certificates: [], english_level: 'IELTS 6.0' };
  assert.deepEqual(checkOf(textOnly, SCHOLARSHIP, 'ielts'),
    { criterion: 'ielts', status: 'fail', need: '6.5', have: '6.0' });

  const both = { ...PROFILE, certificates: [{ type: 'IELTS', score: 6 }], english_level: 'IELTS 7.5' };
  assert.equal(checkOf(both, SCHOLARSHIP, 'ielts').have, '7.5');
});

test('ielts: unknown khi học bổng không ghi hoặc hồ sơ không có điểm quy đổi được', () => {
  assert.equal(checkOf(PROFILE, { ...SCHOLARSHIP, min_ielts: null }, 'ielts').status, 'unknown');
  const noScore = { ...PROFILE, certificates: [{ type: 'CEFR', level: 'C1' }], english_level: 'Khá' };
  assert.deepEqual(checkOf(noScore, SCHOLARSHIP, 'ielts'),
    { criterion: 'ielts', status: 'unknown', need: '6.5', have: null });
  assert.equal(checkOf({ ...PROFILE, certificates: null }, SCHOLARSHIP, 'ielts').status, 'unknown');
});

test('nationality: pass / fail / unknown, không phân biệt hoa thường', () => {
  assert.equal(checkOf(PROFILE, { ...SCHOLARSHIP, eligible_nationalities: ['vn'] }, 'nationality').status, 'pass');
  assert.deepEqual(checkOf(PROFILE, { ...SCHOLARSHIP, eligible_nationalities: ['JP', 'KR'] }, 'nationality'),
    { criterion: 'nationality', status: 'fail', need: 'JP, KR', have: 'VN' });
  assert.deepEqual(checkOf(PROFILE, { ...SCHOLARSHIP, eligible_nationalities: null }, 'nationality'),
    { criterion: 'nationality', status: 'unknown', need: null, have: 'VN' });
  assert.equal(checkOf(PROFILE, { ...SCHOLARSHIP, eligible_nationalities: [] }, 'nationality').status, 'unknown');
  assert.equal(checkOf({ ...PROFILE, nationality: null }, SCHOLARSHIP, 'nationality').status, 'unknown');
});

test('maxAge: chỉ có năm sinh nên sát tuổi là unknown, chắc chắn quá tuổi mới fail', () => {
  // Sinh 2000, năm 2026: 25 hoặc 26 tuổi tùy đã qua sinh nhật chưa
  assert.equal(checkOf(PROFILE, { ...SCHOLARSHIP, max_age: 26 }, 'maxAge').status, 'pass');
  assert.equal(checkOf(PROFILE, { ...SCHOLARSHIP, max_age: 25 }, 'maxAge').status, 'unknown');
  assert.deepEqual(checkOf(PROFILE, { ...SCHOLARSHIP, max_age: 24 }, 'maxAge'),
    { criterion: 'maxAge', status: 'fail', need: 'tối đa 24 tuổi', have: 'sinh năm 2000' });
  assert.equal(checkOf(PROFILE, { ...SCHOLARSHIP, max_age: null }, 'maxAge').status, 'unknown');
  assert.deepEqual(checkOf({ ...PROFILE, birth_year: null }, SCHOLARSHIP, 'maxAge'),
    { criterion: 'maxAge', status: 'unknown', need: 'tối đa 35 tuổi', have: null });
});

test('overall: có fail thì ineligible kể cả còn unknown; không fail mà có unknown thì unknown', () => {
  const failAndUnknown = { ...SCHOLARSHIP, min_gpa: 3.9, max_age: null };
  assert.equal(eligibilityService.evaluate(PROFILE, failAndUnknown, TODAY).overall, 'ineligible');
  const onlyUnknown = { ...SCHOLARSHIP, eligible_nationalities: null };
  assert.equal(eligibilityService.evaluate(PROFILE, onlyUnknown, TODAY).overall, 'unknown');
});

test('evaluate: hồ sơ rỗng thì mọi tiêu chí unknown, have null', () => {
  const result = eligibilityService.evaluate({}, SCHOLARSHIP, TODAY);
  assert.equal(result.overall, 'unknown');
  assert.ok(result.checks.every(check => check.status === 'unknown' && check.have === null));
});

test('checkScholarship: đọc hai model song song theo đúng id, xét theo hôm nay giờ VN', async () => {
  const calls = [];
  scholarshipModelRef.current = {
    findEligibilityById: async (id) => {
      calls.push(['scholarship', id]);
      return SCHOLARSHIP;
    },
  };
  profileModelRef.current = {
    findEligibilityByUserId: async (userId) => {
      calls.push(['profile', userId]);
      return PROFILE;
    },
  };
  const result = await eligibilityService.checkScholarship('user-1', SCHOLARSHIP.id);
  assert.deepEqual(calls, [['scholarship', SCHOLARSHIP.id], ['profile', 'user-1']]);
  assert.equal(result.overall, 'eligible');
  assert.equal(result.checks.length, 5);
});

test('checkScholarship: chưa có hồ sơ thì xét như hồ sơ rỗng, không lỗi', async () => {
  scholarshipModelRef.current = { findEligibilityById: async () => SCHOLARSHIP };
  profileModelRef.current = { findEligibilityByUserId: async () => null };
  const result = await eligibilityService.checkScholarship('user-1', SCHOLARSHIP.id);
  assert.equal(result.overall, 'unknown');
});

test('checkScholarship: không có học bổng (hoặc đã tắt / hết hạn) thì 404 SCHOLARSHIP_NOT_FOUND', async () => {
  scholarshipModelRef.current = { findEligibilityById: async () => null };
  profileModelRef.current = { findEligibilityByUserId: async () => PROFILE };
  await assert.rejects(
    eligibilityService.checkScholarship('user-1', SCHOLARSHIP.id),
    error => error.statusCode === 404 && error.code === 'SCHOLARSHIP_NOT_FOUND',
  );
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/eligibility.contract.test.js`
Kỳ vọng: lỗi không tìm thấy module `src/services/eligibility.service.js`.

- [ ] **Bước 3: Viết service**

`backend/src/services/eligibility.service.js`:

```js
import { AppError, scholarship as scholarshipErrors } from '~/constants/errors.js';
import { CRITERION, STATUS, OVERALL, CERTIFICATE, DEGREE_LABELS, ELIGIBILITY_TEXT } from '~/constants/eligibility.js';
import { RECOMMEND_ANY_DEGREE, RECOMMEND_TRUSTED_DEGREE_SOURCES } from '~/constants/recommend.js';
import { toGpa4, toIelts } from '~/utils/eligibility.js';
import { extractIeltsScore } from '~/utils/helpers.js';
import { vnToday } from '~/utils/deadline.js';
import profileModel from '~/models/profile.model.js';
import scholarshipModel from '~/models/scholarship.model.js';

/**
 * Xét 5 điều kiện cứng của học bổng với hồ sơ: bậc học, GPA, IELTS, quốc tịch, tuổi tối đa.
 * evaluate() là hàm thuần (không gọi DB) để recommend.service dùng lại khi bỏ học bổng có tiêu chí `fail`.
 * `unknown` không loại học bổng: học bổng không ghi yêu cầu, bậc học từ nguồn chưa tin, hoặc hồ sơ thiếu giá trị.
 */
class EligibilityService {
  async checkScholarship(userId, scholarshipId) {
    const [scholarship, profile] = await Promise.all([
      scholarshipModel.findEligibilityById(scholarshipId),
      profileModel.findEligibilityByUserId(userId),
    ]);
    if (!scholarship) throw new AppError(scholarshipErrors.NOT_FOUND);
    // Chưa có hồ sơ thì xét như hồ sơ rỗng: tiêu chí nào học bổng có ghi yêu cầu đều "Chưa rõ"
    return this.evaluate(profile ?? {}, scholarship, vnToday());
  }

  /** profile, scholarship: bản ghi thô (cột trong ELIGIBILITY_*_COLUMNS). today: 'YYYY-MM-DD' theo giờ Việt Nam. */
  evaluate(profile, scholarship, today) {
    const checks = [
      this.#degree(profile, scholarship),
      this.#gpa(profile, scholarship),
      this.#ielts(profile, scholarship),
      this.#nationality(profile, scholarship),
      this.#maxAge(profile, scholarship, today),
    ];
    return { overall: this.#overall(checks), checks };
  }

  #overall(checks) {
    const statuses = checks.map(check => check.status);
    if (statuses.includes(STATUS.FAIL)) return OVERALL.INELIGIBLE;
    if (statuses.includes(STATUS.UNKNOWN)) return OVERALL.UNKNOWN;
    return OVERALL.ELIGIBLE;
  }

  #check(criterion, status, need, have) {
    return { criterion, status, need, have };
  }

  // Yêu cầu / giá trị bằng 0 hoặc không ghi coi như không có (C18: min_gpa 0 không phải yêu cầu)
  #positiveOrNull(value) {
    const number = Number(value);
    return number > 0 ? number : null;
  }

  #atLeast(have, need) {
    if (need === null || have === null) return STATUS.UNKNOWN;
    return have >= need ? STATUS.PASS : STATUS.FAIL;
  }

  // 3 → "3.0", 3.25 → "3.25": giống cách ghi trên bảng điểm / chứng chỉ
  #formatScore(value) {
    const hundredths = Math.round(value * 100);
    const decimals = hundredths % 10 === 0 ? 1 : 2;
    return value.toFixed(decimals);
  }

  #degreeLabel(value) {
    if (!value) return null;
    return DEGREE_LABELS[value] ?? value;
  }

  // Bậc học đủ tin (R20) mới được báo "Thiếu"; bậc đoán từ thân bài / AI chỉ là "Chưa rõ"
  #degree(profile, scholarship) {
    const required = scholarship.degree || null;
    const label = this.#degreeLabel(required);
    const trusted = RECOMMEND_TRUSTED_DEGREE_SOURCES.includes(scholarship.degree_source);
    const unsure = required !== null && required !== RECOMMEND_ANY_DEGREE && !trusted;
    const need = unsure ? ELIGIBILITY_TEXT.untrustedDegree(label) : label;
    const status = this.#degreeStatus(profile.target_degree, required, trusted);
    return this.#check(CRITERION.DEGREE, status, need, this.#degreeLabel(profile.target_degree));
  }

  #degreeStatus(target, required, trusted) {
    if (!required) return STATUS.UNKNOWN;
    if (required === RECOMMEND_ANY_DEGREE) return STATUS.PASS;
    if (!target) return STATUS.UNKNOWN;
    if (target === required || target === RECOMMEND_ANY_DEGREE) return STATUS.PASS;
    return trusted ? STATUS.FAIL : STATUS.UNKNOWN;
  }

  // profiles.gpa đã lưu theo thang 4 (profile.service quy đổi trước khi lưu)
  #gpa(profile, scholarship) {
    const required = this.#positiveOrNull(scholarship.min_gpa);
    const gpa4 = toGpa4(profile.gpa);
    const need = required === null ? null : ELIGIBILITY_TEXT.gpa(this.#formatScore(required));
    const have = gpa4 === null ? null : ELIGIBILITY_TEXT.gpa(this.#formatScore(gpa4));
    return this.#check(CRITERION.GPA, this.#atLeast(gpa4, required), need, have);
  }

  #ielts(profile, scholarship) {
    const required = this.#positiveOrNull(scholarship.min_ielts);
    const best = this.#bestEnglish(profile);
    const need = required === null ? null : this.#formatScore(required);
    const status = this.#atLeast(best.ielts, required);
    return this.#check(CRITERION.IELTS, status, need, best.text);
  }

  // Điểm IELTS cao nhất của hồ sơ: từ chứng chỉ (IELTS / TOEFL / TOEIC đã quy đổi) hoặc chữ english_level ("IELTS 7.0")
  #bestEnglish(profile) {
    const scores = this.#englishScores(profile);
    const highest = Math.max(...scores.map(score => score.ielts));
    return scores.find(score => score.ielts === highest) ?? { ielts: null, text: null };
  }

  #englishScores(profile) {
    const certificates = Array.isArray(profile.certificates) ? profile.certificates : [];
    const scores = certificates.map(certificate => this.#certificateScore(certificate));
    const fromText = extractIeltsScore(profile.english_level);
    if (fromText !== null) scores.push({ ielts: fromText, text: this.#formatScore(fromText) });
    return scores.filter(score => score.ielts !== null);
  }

  #certificateScore({ type, score }) {
    const ielts = toIelts(type, score);
    if (ielts === null) return { ielts, text: null };
    const shown = this.#formatScore(ielts);
    const isIelts = String(type).toLowerCase().startsWith(CERTIFICATE.IELTS);
    return { ielts, text: isIelts ? shown : ELIGIBILITY_TEXT.convertedIelts(shown, type, score) };
  }

  // Mã quốc gia nhập tay, không có CHECK: so không phân biệt hoa thường
  #nationality(profile, scholarship) {
    const allowed = Array.isArray(scholarship.eligible_nationalities) ? scholarship.eligible_nationalities : [];
    const codes = allowed.map(code => String(code).toUpperCase());
    const have = profile.nationality ? String(profile.nationality).toUpperCase() : null;
    const need = codes.length > 0 ? codes.join(', ') : null;
    return this.#check(CRITERION.NATIONALITY, this.#nationalityStatus(have, codes), need, have);
  }

  #nationalityStatus(have, codes) {
    if (codes.length === 0 || have === null) return STATUS.UNKNOWN;
    return codes.includes(have) ? STATUS.PASS : STATUS.FAIL;
  }

  // Hồ sơ chỉ có năm sinh: tuổi thật là (năm nay - năm sinh) hoặc kém 1 (chưa tới sinh nhật).
  // Chắc chắn quá tuổi mới "Thiếu"; đủ hay không tùy ngày sinh thì "Chưa rõ" (cùng luật recommendMatch #age)
  #maxAge(profile, scholarship, today) {
    const maxAge = this.#positiveOrNull(scholarship.max_age);
    const birthYear = this.#positiveOrNull(profile.birth_year);
    const need = maxAge === null ? null : ELIGIBILITY_TEXT.maxAge(maxAge);
    const have = birthYear === null ? null : ELIGIBILITY_TEXT.birthYear(birthYear);
    return this.#check(CRITERION.MAX_AGE, this.#ageStatus(birthYear, maxAge, today), need, have);
  }

  #ageStatus(birthYear, maxAge, today) {
    if (maxAge === null || birthYear === null) return STATUS.UNKNOWN;
    const oldestAge = Number(today.slice(0, 4)) - birthYear;
    if (oldestAge <= maxAge) return STATUS.PASS;
    return oldestAge - 1 > maxAge ? STATUS.FAIL : STATUS.UNKNOWN;
  }
}

export default new EligibilityService();
```

Quy ước đã áp: class xuất một bản dùng chung, hàm phụ là `#private`, không `try/catch`, lỗi qua `AppError(scholarship.NOT_FOUND)` có sẵn, đọc song song bằng `Promise.all`, "hôm nay" theo `vnToday()`, mỗi dòng ≤ 3 thao tác.

- [ ] **Bước 4: Chạy lại, kỳ vọng PASS**

Run: lệnh ở Bước 2.
Kỳ vọng: `tests 12`, `pass 12`, `fail 0`.

- [ ] **Bước 5: Commit**

```bash
git add backend/src/services/eligibility.service.js backend/tests/contracts/eligibility.contract.test.js
git commit -m "feat: eligibility.service xét bậc học, GPA, IELTS, quốc tịch, tuổi tối đa"
```

---

### Task 5: Route `GET /scholarships/:id/eligibility`

**Files:**
- Modify: `backend/src/validations/scholarship.validation.js` (cuối file)
- Modify: `backend/src/controllers/scholarship.controller.js`
- Modify: `backend/src/routes/scholarships.routes.js`
- Test: `backend/tests/contracts/eligibilityRoute.contract.test.js`

- [ ] **Bước 1: Viết test (dùng router thật, service giả)**

`backend/tests/contracts/eligibilityRoute.contract.test.js`:

```js
import test from 'node:test';
import assert from 'node:assert/strict';
import jwt from 'jsonwebtoken';

import { mockService, srcUrl } from './helpers/mockService.js';
import { createJsonApp, withServer, requestJson } from './helpers/http.js';
import { AppError, scholarship } from '~/constants/errors.js';

// Controller dùng bản eligibility.service xuất sẵn: giả lập trước khi nạp router thật của /scholarships
const serviceRef = mockService(srcUrl('services/eligibility.service.js'));
const { default: scholarshipsRouter } = await import('~/routes/scholarships.routes.js');

const SCHOLARSHIP_ID = '3f2504e0-4f89-41d3-9a0c-0305e82c3301';
const RESULT = { overall: 'unknown', checks: [{ criterion: 'gpa', status: 'unknown', need: '3.0/4', have: null }] };

const buildToken = () =>
  jwt.sign({ sub: 'user-123', sid: 'session-1', role: 'user' }, process.env.JWT_ACCESS_SECRET, { algorithm: 'HS256' });

function buildApp(service) {
  serviceRef.current = service;
  return createJsonApp((app) => app.use('/api/scholarships', scholarshipsRouter));
}

test('GET /api/scholarships/:id/eligibility: chưa đăng nhập thì 401', async () => {
  const app = buildApp({ checkScholarship: async () => RESULT });
  await withServer(app, async ({ baseUrl }) => {
    const response = await requestJson(baseUrl, `/api/scholarships/${SCHOLARSHIP_ID}/eligibility`);
    assert.equal(response.status, 401);
    assert.equal(response.json.success, false);
  });
});

test('GET /api/scholarships/:id/eligibility: id không phải UUID (kể cả slug) thì 400 VALIDATION_ERROR', async () => {
  const app = buildApp({ checkScholarship: async () => RESULT });
  await withServer(app, async ({ baseUrl }) => {
    const response = await requestJson(baseUrl, '/api/scholarships/chevening-scholarship/eligibility', { token: buildToken() });
    assert.equal(response.status, 400);
    assert.equal(response.json.error, 'VALIDATION_ERROR');
    assert.equal(response.json.errors[0].field, 'id');
  });
});

test('GET /api/scholarships/:id/eligibility: không tìm thấy học bổng thì 404', async () => {
  const app = buildApp({
    checkScholarship: async () => {
      throw new AppError(scholarship.NOT_FOUND);
    },
  });
  await withServer(app, async ({ baseUrl }) => {
    const response = await requestJson(baseUrl, `/api/scholarships/${SCHOLARSHIP_ID}/eligibility`, { token: buildToken() });
    assert.equal(response.status, 404);
    assert.equal(response.json.code, 'SCHOLARSHIP_NOT_FOUND');
  });
});

test('GET /api/scholarships/:id/eligibility: truyền user từ token + id, trả { overall, checks }', async () => {
  const calls = [];
  const app = buildApp({
    checkScholarship: async (userId, scholarshipId) => {
      calls.push([userId, scholarshipId]);
      return RESULT;
    },
  });
  await withServer(app, async ({ baseUrl }) => {
    const response = await requestJson(baseUrl, `/api/scholarships/${SCHOLARSHIP_ID}/eligibility`, { token: buildToken() });
    assert.equal(response.status, 200);
    assert.equal(response.json.success, true);
    assert.deepEqual(response.json.data, RESULT);
  });
  assert.deepEqual(calls, [['user-123', SCHOLARSHIP_ID]]);
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/eligibilityRoute.contract.test.js`
Kỳ vọng: 4 test hỏng (route chưa có: Express trả 404 dạng HTML, `response.json()` ném `SyntaxError`).

- [ ] **Bước 3: Validation**

Cuối `backend/src/validations/scholarship.validation.js`, thay dòng `export { scholarshipQuerySchema, DEGREES };` bằng:

```js
// GET /scholarships/:id/eligibility chỉ nhận UUID (trang chi tiết đã có id sau khi tải theo slug)
const scholarshipIdParamsSchema = z.object({
  id: z.string().uuid('id học bổng phải là UUID hợp lệ'),
});

export { scholarshipQuerySchema, scholarshipIdParamsSchema, DEGREES };
```

- [ ] **Bước 4: Controller**

`backend/src/controllers/scholarship.controller.js`: thêm import sau dòng import `scholarshipService`:

```js
import eligibilityService from '~/services/eligibility.service.js';
```

và method sau `getById`:

```js
  async getEligibility(req, res) {
    const data = await eligibilityService.checkScholarship(req.user.id, req.params.id);
    return res.success(data);
  }
```

- [ ] **Bước 5: Route**

`backend/src/routes/scholarships.routes.js`: đổi hai dòng import

```js
import { auth, optionalAuth } from '~/middlewares/auth.js';
import { scholarshipQuerySchema, scholarshipIdParamsSchema } from '~/validations/scholarship.validation.js';
```

và thêm trước `export default router;`:

```js
// Xét hồ sơ của người đang đăng nhập với điều kiện học bổng: bậc học, GPA, IELTS, quốc tịch, tuổi
router.get('/:id/eligibility', auth, validate(scholarshipIdParamsSchema, 'params'), scholarshipController.getEligibility);
```

`/:id/eligibility` có 2 đoạn đường dẫn nên không đụng `/:id`, `/featured`, `/countries`.

- [ ] **Bước 6: Chạy lại, kỳ vọng PASS**

Run: lệnh ở Bước 2.
Kỳ vọng: `tests 4`, `pass 4`, `fail 0`. Dòng log `AppError …` in ra là do `errorHandle.controller` ghi lỗi, không phải test hỏng.

- [ ] **Bước 7: Commit**

```bash
git add backend/src/validations/scholarship.validation.js backend/src/controllers/scholarship.controller.js backend/src/routes/scholarships.routes.js backend/tests/contracts/eligibilityRoute.contract.test.js
git commit -m "feat: GET /scholarships/:id/eligibility (auth, id UUID, 404 khi không có học bổng)"
```

---

### Task 6: Swagger và `docs/api.md`

**Files:**
- Modify: `backend/src/docs/swagger/scholarships.paths.js`
- Modify: `docs/api.md` (sau mục `### GET /api/scholarships/:id`, và bảng "Endpoint Status")

- [ ] **Bước 1: Swagger**

Đầu `backend/src/docs/swagger/scholarships.paths.js`, thay khối import bằng:

```js
import { CRITERION, OVERALL, STATUS } from '~/constants/eligibility.js';
import {
  BEARER_AUTH,
  NULLABLE_STRING,
  PAGE_PARAM,
  UNAUTHORIZED,
  envelope,
  jsonContent,
  jsonResponse,
  limitParam,
  queryParam,
  ref,
  uuidPathParam,
} from './shared.js';
```

Thêm ngay trước `const scholarshipPaths = {`:

```js
// Enum lấy từ constants/eligibility.js để tài liệu không lệch khi thêm tiêu chí
const eligibilityCheck = {
  type: 'object',
  properties: {
    criterion: { type: 'string', enum: Object.values(CRITERION) },
    status: { type: 'string', enum: Object.values(STATUS) },
    need: { ...NULLABLE_STRING, description: 'Yêu cầu của học bổng, null = học bổng không ghi', example: '6.5' },
    have: { ...NULLABLE_STRING, description: 'Giá trị của hồ sơ, null = hồ sơ chưa có', example: '7.0 (quy đổi từ TOEFL iBT 100)' },
  },
};

const eligibilityResult = {
  type: 'object',
  properties: {
    overall: { type: 'string', enum: Object.values(OVERALL) },
    checks: { type: 'array', items: eligibilityCheck },
  },
};
```

Trong `scholarshipPaths`, thêm sau mục `'/api/scholarships/{id}'`:

```js
  '/api/scholarships/{id}/eligibility': {
    get: {
      summary: 'Xét hồ sơ người đang đăng nhập với điều kiện học bổng (bậc học, GPA, IELTS, quốc tịch, tuổi)',
      description:
        'overall = ineligible nếu có tiêu chí fail; unknown nếu không có fail nhưng có unknown; còn lại eligible. ' +
        'unknown: học bổng không ghi yêu cầu (need null), hồ sơ thiếu giá trị (have null) hoặc bậc học từ nguồn chưa tin.',
      tags: ['Scholarships'],
      security: BEARER_AUTH,
      parameters: [uuidPathParam('id')],
      responses: {
        200: jsonResponse('Kết quả từng tiêu chí', envelope(eligibilityResult)),
        400: { description: 'id không phải UUID' },
        401: UNAUTHORIZED,
        404: { description: 'Không tìm thấy học bổng (không có, đã tắt hoặc đã hết hạn)' },
      },
    },
  },
```

- [ ] **Bước 2: Kiểm đặc tả dựng được**

```bash
cd backend && node --import ./register.js --input-type=module -e "const { swaggerSpec } = await import('~/docs/swagger/index.js'); const p = swaggerSpec.paths['/api/scholarships/{id}/eligibility']; console.log(Object.keys(p.get.responses), p.get.responses[200].content['application/json'].schema.properties.data.properties.checks.items.properties.criterion.enum)"
```

Kỳ vọng: `[ '200', '400', '401', '404' ] [ 'degree', 'gpa', 'ielts', 'nationality', 'maxAge' ]`.

- [ ] **Bước 3: `docs/api.md`**

Thêm sau mục `### GET /api/scholarships/:id` (trước dòng `---` kế tiếp):

````markdown
---

### GET /api/scholarships/:id/eligibility
Xét hồ sơ người đang đăng nhập với 5 điều kiện cứng của học bổng (auth required). `:id` là UUID (slug → 400).

**Response 200:**
```json
{
  "success": true,
  "data": {
    "overall": "ineligible",
    "checks": [
      { "criterion": "degree", "status": "pass", "need": "Thạc sĩ", "have": "Thạc sĩ" },
      { "criterion": "gpa", "status": "fail", "need": "3.5/4", "have": "3.4/4" },
      { "criterion": "ielts", "status": "pass", "need": "6.5", "have": "7.0 (quy đổi từ TOEFL iBT 100)" },
      { "criterion": "nationality", "status": "unknown", "need": null, "have": "VN" },
      { "criterion": "maxAge", "status": "unknown", "need": "tối đa 35 tuổi", "have": null }
    ]
  }
}
```

- `status`: `pass` | `fail` | `unknown`. `overall`: `ineligible` nếu có `fail`; `unknown` nếu không có `fail` nhưng có `unknown`; còn lại `eligible`.
- `need: null` = học bổng không ghi yêu cầu; `have: null` = hồ sơ chưa có giá trị.
- Lỗi: 400 `VALIDATION_ERROR` (id không phải UUID), 401, 404 `SCHOLARSHIP_NOT_FOUND` (không có, đã tắt hoặc đã hết hạn).
````

Trong bảng "Endpoint Status", thêm dòng sau `| GET | /api/scholarships/:id | …`:

```markdown
| GET | /api/scholarships/:id/eligibility | ✅ Implemented (AI gợi ý Phần 2) | Auth. Xét bậc học, GPA, IELTS, quốc tịch, tuổi: pass / fail / unknown |
```

- [ ] **Bước 4: Commit**

```bash
git add backend/src/docs/swagger/scholarships.paths.js docs/api.md
git commit -m "docs: đặc tả GET /scholarships/:id/eligibility (swagger + api.md)"
```

---

### Task 7: Test integration trên Supabase local

**Files:**
- Create: `backend/tests/integration/eligibility.test.js`

Test contract dùng model giả nên không bắt được tên cột sai; test này chạy model thật trên Supabase local (`docs/lab.md`). Thiếu biến môi trường thì `helpers/app.js` tự bỏ qua.

- [ ] **Bước 1: Viết test**

`backend/tests/integration/eligibility.test.js`:

```js
// Đặc tả xét điều kiện trên DB thật: model đọc đúng tên cột (profiles, scholarships), học bổng đã tắt → 404.
import { after, before, describe, it } from 'node:test';
import assert from 'node:assert/strict';

import { closeDb, createClient, createScholarship, registerUser, startServer, stopServer } from './helpers/app.js';

let user;

before(async () => {
  await startServer();
  user = await registerUser('eligibility');
});

after(async () => {
  await stopServer();
  await closeDb();
});

describe('GET /api/scholarships/:id/eligibility', () => {
  it('chưa đăng nhập thì 401', async () => {
    const scholarship = await createScholarship();
    const res = await createClient().request('GET', `/api/scholarships/${scholarship.id}/eligibility`);
    assert.equal(res.status, 401);
  });

  it('đọc hồ sơ đã lưu (GPA thang 10, TOEFL) và cột yêu cầu của học bổng: đạt / thiếu / chưa rõ', async () => {
    const saved = await user.client.request('PUT', '/api/profile', {
      body: {
        gpa: 8.5, gpa_scale: 10, target_degree: 'Master', nationality: 'vn', birth_year: 2000,
        certificates: [{ type: 'TOEFL iBT', score: 100 }],
      },
    });
    assert.equal(saved.status, 200, JSON.stringify(saved.json));
    const scholarship = await createScholarship({
      degree: 'Master', degree_source: 'admin', min_gpa: 3.5, min_ielts: 6.5, eligible_nationalities: ['VN'],
    });

    const res = await user.client.request('GET', `/api/scholarships/${scholarship.id}/eligibility`);
    assert.equal(res.status, 200, JSON.stringify(res.json));
    const statuses = Object.fromEntries(res.json.data.checks.map(check => [check.criterion, check.status]));
    assert.deepEqual(statuses, { degree: 'pass', gpa: 'fail', ielts: 'pass', nationality: 'pass', maxAge: 'unknown' });
    assert.equal(res.json.data.overall, 'ineligible');
  });

  it('học bổng đã tắt thì 404 như trang chi tiết', async () => {
    const scholarship = await createScholarship({ is_active: false });
    const res = await user.client.request('GET', `/api/scholarships/${scholarship.id}/eligibility`);
    assert.equal(res.status, 404);
  });
});
```

- [ ] **Bước 2: Chạy trên Supabase local**

```bash
cd backend && npm run test:integration 2>&1 | grep -E "^ℹ (tests|pass|fail)"
```

Kỳ vọng: `fail 0`, có 3 test mới của `GET /api/scholarships/:id/eligibility`. Máy không có Docker / Supabase local thì job CI "Integration (Supabase local)" chạy thay; ghi vào mô tả PR là chưa chạy tại máy.

- [ ] **Bước 3: Commit**

```bash
git add backend/tests/integration/eligibility.test.js
git commit -m "test: xét điều kiện trên Supabase local (đúng cột, học bổng tắt trả 404)"
```

---

### Task 8: FE — hàm gọi API và đường dẫn đăng nhập dùng chung

**Files:**
- Modify: `frontend/src/services/scholarship.service.js`
- Modify: `frontend/src/utils/session.js`, `frontend/src/utils/session.test.js`
- Modify: `frontend/src/components/common/ProtectedRoute.jsx`

`ProtectedRoute` đang tự ghép `${ROUTES.login}?redirect=…`; khối mới cũng cần link "Đăng nhập để kiểm tra" quay lại đúng trang. Gom thành `buildLoginPath` (R2) thay vì chép lần hai.

- [ ] **Bước 1: Viết test**

`frontend/src/utils/session.test.js`: đổi dòng import thành

```js
import { buildLoginPath, buildLoginUrl, safeRedirectPath } from './session.js';
```

và thêm trước `describe('buildLoginUrl', () => {`:

```js
describe('buildLoginPath', () => {
  it('giữ cả query của trang đang xem để đăng nhập xong quay lại đúng chỗ', () => {
    assert.equal(buildLoginPath('/scholarships/chevening', '?tab=1'), `/login?redirect=${encodeURIComponent('/scholarships/chevening?tab=1')}`);
  });

  it('không có query thì chỉ còn pathname', () => {
    assert.equal(buildLoginPath('/saved'), `/login?redirect=${encodeURIComponent('/saved')}`);
  });
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd frontend && npm test 2>&1 | grep -E "^ℹ (tests|fail)|buildLoginPath"`
Kỳ vọng: 2 test hỏng, `buildLoginPath is not a function` (hoặc lỗi import không có export).

- [ ] **Bước 3: Viết code**

`frontend/src/utils/session.js`, thêm ngay sau dòng `import { ROUTES } from './routes.js';`:

```js
/** Đường dẫn trong app tới trang đăng nhập, đăng nhập xong quay lại `pathname + search` (dùng với <Link> / <Navigate>). */
export function buildLoginPath(pathname, search = '') {
  const redirect = encodeURIComponent(`${pathname}${search}`);
  return `${ROUTES.login}?redirect=${redirect}`;
}
```

`frontend/src/components/common/ProtectedRoute.jsx`: đổi `import { ROUTES } from '~/utils/routes';` thành `import { buildLoginPath } from '~/utils/session';` và dòng `<Navigate …>` thành:

```jsx
    return <Navigate to={buildLoginPath(location.pathname, location.search)} replace />;
```

`frontend/src/services/scholarship.service.js`, thêm vào object `scholarshipService` sau `getCountries`:

```js
  // Cần đăng nhập; id là UUID (không nhận slug)
  getEligibility: (id) => api.get(`/scholarships/${id}/eligibility`),
```

- [ ] **Bước 4: Chạy lại, kỳ vọng PASS**

Run: `cd frontend && npm test 2>&1 | grep -E "^ℹ (tests|fail)" && npm run lint`
Kỳ vọng: `tests 138`, `fail 0`; lint không lỗi.

- [ ] **Bước 5: Commit**

```bash
git add frontend/src/utils/session.js frontend/src/utils/session.test.js frontend/src/components/common/ProtectedRoute.jsx frontend/src/services/scholarship.service.js
git commit -m "feat: buildLoginPath dùng chung và hàm gọi API xét điều kiện"
```

---

### Task 9: FE — hằng số và helper của khối điều kiện

**Files:**
- Create: `frontend/src/pages/scholarshipDetail/constants/eligibility.js`
- Modify: `frontend/src/pages/scholarshipDetail/constants/index.js`
- Create: `frontend/src/pages/scholarshipDetail/helpers/buildEligibilityRows.js`, `buildEligibilityRows.test.js`
- Create: `frontend/src/pages/scholarshipDetail/helpers/hasProfileGap.js`, `hasProfileGap.test.js`
- Modify: `frontend/src/pages/scholarshipDetail/helpers/index.js`

- [ ] **Bước 1: Viết test**

`frontend/src/pages/scholarshipDetail/helpers/buildEligibilityRows.test.js`:

```js
import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { buildEligibilityRows } from './buildEligibilityRows.js';

describe('buildEligibilityRows', () => {
  it('đạt / thiếu / chưa rõ ra đúng nhãn, tông màu và chi tiết', () => {
    const rows = buildEligibilityRows([
      { criterion: 'ielts', status: 'pass', need: '6.5', have: '7.0' },
      { criterion: 'gpa', status: 'fail', need: '3.5/4', have: '3.4/4' },
      { criterion: 'nationality', status: 'unknown', need: null, have: 'VN' },
      { criterion: 'maxAge', status: 'unknown', need: 'tối đa 35 tuổi', have: null },
    ]);
    assert.deepEqual(rows, [
      { criterion: 'ielts', label: 'IELTS', statusLabel: 'Đạt', tone: 'open', detail: 'Yêu cầu: 6.5 · Hồ sơ: 7.0' },
      { criterion: 'gpa', label: 'GPA', statusLabel: 'Thiếu', tone: 'urgent', detail: 'Yêu cầu: 3.5/4 · Hồ sơ: 3.4/4' },
      { criterion: 'nationality', label: 'Quốc tịch', statusLabel: 'Chưa rõ', tone: 'neutral', detail: 'Học bổng không ghi yêu cầu' },
      { criterion: 'maxAge', label: 'Tuổi', statusLabel: 'Chưa rõ', tone: 'neutral', detail: 'Yêu cầu: tối đa 35 tuổi · Hồ sơ chưa có thông tin này' },
    ]);
  });

  it('tiêu chí hoặc trạng thái lạ không làm vỡ trang: giữ tên gốc, coi như chưa rõ', () => {
    const [row] = buildEligibilityRows([{ criterion: 'income', status: 'maybe', need: 'x', have: 'y' }]);
    assert.equal(row.label, 'income');
    assert.equal(row.statusLabel, 'Chưa rõ');
    assert.equal(row.tone, 'neutral');
  });

  it('không có dữ liệu thì mảng rỗng', () => {
    assert.deepEqual(buildEligibilityRows(), []);
  });
});
```

`frontend/src/pages/scholarshipDetail/helpers/hasProfileGap.test.js`:

```js
import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { hasProfileGap } from './hasProfileGap.js';

describe('hasProfileGap', () => {
  it('chưa rõ vì hồ sơ thiếu (have null, need có) thì true', () => {
    assert.equal(hasProfileGap([{ criterion: 'gpa', status: 'unknown', need: '3.0/4', have: null }]), true);
  });

  it('chưa rõ vì học bổng không ghi yêu cầu thì false', () => {
    assert.equal(hasProfileGap([{ criterion: 'nationality', status: 'unknown', need: null, have: null }]), false);
  });

  it('đạt / thiếu hoặc không có dữ liệu thì false', () => {
    assert.equal(hasProfileGap([{ criterion: 'gpa', status: 'fail', need: '3.5/4', have: '3.4/4' }]), false);
    assert.equal(hasProfileGap(), false);
  });
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd frontend && npm test 2>&1 | grep -E "^ℹ (tests|fail)"`
Kỳ vọng: 2 file test hỏng vì không tìm thấy `./buildEligibilityRows.js`, `./hasProfileGap.js`.

- [ ] **Bước 3: Viết code**

`frontend/src/pages/scholarshipDetail/constants/eligibility.js`:

```js
// Khối "Bạn có đủ điều kiện?" (R3). Khóa trùng giá trị API GET /scholarships/:id/eligibility
export const ELIGIBILITY_CRITERION_LABELS = {
  degree: 'Bậc học',
  gpa: 'GPA',
  ielts: 'IELTS',
  nationality: 'Quốc tịch',
  maxAge: 'Tuổi',
};

// tone là khóa của TONE_CLASS (utils/palette.js): open / urgent / neutral (chữ fg-muted)
export const ELIGIBILITY_STATUS = {
  pass: { label: 'Đạt', tone: 'open' },
  fail: { label: 'Thiếu', tone: 'urgent' },
  unknown: { label: 'Chưa rõ', tone: 'neutral' },
};

export const ELIGIBILITY_OVERALL = {
  eligible: 'Hồ sơ của bạn đạt các điều kiện cơ bản của học bổng này.',
  ineligible: 'Hồ sơ của bạn chưa đạt một số điều kiện bên dưới.',
  unknown: 'Chưa đủ thông tin để kết luận, xem từng mục bên dưới.',
};

export const ELIGIBILITY_DETAIL = {
  noRequirement: 'Học bổng không ghi yêu cầu',
  noProfileValue: 'Hồ sơ chưa có thông tin này',
};

// Số dòng khung chờ = số tiêu chí API trả về
export const ELIGIBILITY_SKELETON_ROWS = 5;
```

Thêm vào cuối `frontend/src/pages/scholarshipDetail/constants/index.js`:

```js
export {
  ELIGIBILITY_CRITERION_LABELS,
  ELIGIBILITY_STATUS,
  ELIGIBILITY_OVERALL,
  ELIGIBILITY_DETAIL,
  ELIGIBILITY_SKELETON_ROWS,
} from './eligibility.js';
```

`frontend/src/pages/scholarshipDetail/helpers/buildEligibilityRows.js`:

```js
import { ELIGIBILITY_CRITERION_LABELS, ELIGIBILITY_DETAIL, ELIGIBILITY_STATUS } from '../constants';

// "Yêu cầu: 6.5 · Hồ sơ: 7.0"; need null = học bổng không ghi, have null = hồ sơ thiếu
function describeCheck({ need, have }) {
  if (need === null) return ELIGIBILITY_DETAIL.noRequirement;
  if (have === null) return `Yêu cầu: ${need} · ${ELIGIBILITY_DETAIL.noProfileValue}`;
  return `Yêu cầu: ${need} · Hồ sơ: ${have}`;
}

// Mỗi tiêu chí một dòng: tên, nhãn + tông màu trạng thái, chi tiết. Trạng thái lạ coi như "Chưa rõ"
export function buildEligibilityRows(checks = []) {
  return checks.map((check) => {
    const status = ELIGIBILITY_STATUS[check.status] ?? ELIGIBILITY_STATUS.unknown;
    return {
      criterion: check.criterion,
      label: ELIGIBILITY_CRITERION_LABELS[check.criterion] ?? check.criterion,
      statusLabel: status.label,
      tone: status.tone,
      detail: describeCheck(check),
    };
  });
}
```

`frontend/src/pages/scholarshipDetail/helpers/hasProfileGap.js`:

```js
// Có tiêu chí "Chưa rõ" vì hồ sơ thiếu (học bổng có ghi yêu cầu nhưng hồ sơ chưa có) → hiện link cập nhật hồ sơ
export function hasProfileGap(checks = []) {
  return checks.some((check) => check.status === 'unknown' && check.need !== null && check.have === null);
}
```

Thêm vào cuối `frontend/src/pages/scholarshipDetail/helpers/index.js`:

```js
export { buildEligibilityRows } from './buildEligibilityRows';
export { hasProfileGap } from './hasProfileGap';
```

Màu: `tone` là khóa của `TONE_CLASS` (`utils/palette.js`): `open` → `bg-open-bg text-open-fg`, `urgent` → `bg-urgent-bg text-urgent-fg`, `neutral` → `bg-hover text-fg-muted`. Đúng 3 token spec yêu cầu (`open` / `urgent` / `fg-muted`), không thêm bản đồ màu thứ hai.

- [ ] **Bước 4: Chạy lại, kỳ vọng PASS**

Run: `cd frontend && npm test 2>&1 | grep -E "^ℹ (tests|fail)" && npm run lint`
Kỳ vọng: `tests 144`, `fail 0`; lint không lỗi.

- [ ] **Bước 5: Commit**

```bash
git add frontend/src/pages/scholarshipDetail/constants/eligibility.js frontend/src/pages/scholarshipDetail/constants/index.js frontend/src/pages/scholarshipDetail/helpers/buildEligibilityRows.js frontend/src/pages/scholarshipDetail/helpers/buildEligibilityRows.test.js frontend/src/pages/scholarshipDetail/helpers/hasProfileGap.js frontend/src/pages/scholarshipDetail/helpers/hasProfileGap.test.js frontend/src/pages/scholarshipDetail/helpers/index.js
git commit -m "feat: nhãn và helper hiển thị kết quả xét điều kiện"
```

---

### Task 10: FE — hook, component, gắn vào trang chi tiết

**Files:**
- Create: `frontend/src/pages/scholarshipDetail/hooks/useEligibility.js`
- Modify: `frontend/src/pages/scholarshipDetail/hooks/index.js`
- Create: `frontend/src/pages/scholarshipDetail/components/eligibilityList/index.jsx`
- Create: `frontend/src/pages/scholarshipDetail/components/eligibilityPanel/index.jsx`
- Modify: `frontend/src/pages/scholarshipDetail/index.jsx` (import + `<aside>`)
- Modify: `frontend/src/hooks/useProfile.js` (`useUpdateProfile.onSuccess`)

**4 trạng thái của khối** (CLAUDE.md 1.3): đang tải → 5 dòng `Skeleton`; lỗi → câu báo + nút "Thử lại" (`role="alert"`); có dữ liệu → kết luận + 5 dòng; "rỗng" = hồ sơ chưa điền → các dòng "Chưa rõ" kèm link "Bổ sung hồ sơ để xét đủ". Thêm trạng thái khách: câu giới thiệu + nút "Đăng nhập để kiểm tra" (không gọi API vì route bắt buộc `auth`). Nút dùng `variant="outline"` vì cột phụ đã có nút chính (nộp hồ sơ) trong `ActionPanel`.

- [ ] **Bước 1: Hook**

`frontend/src/pages/scholarshipDetail/hooks/useEligibility.js`:

```js
import { useQuery } from '@tanstack/react-query';
import { useSelector } from 'react-redux';
import { useLocation } from 'react-router-dom';
import { selectIsAuthenticated } from '~/store/slices/authSlice';
import { scholarshipService } from '~/services/scholarship.service';
import { buildLoginPath } from '~/utils/session';

/**
 * Dữ liệu khối "Bạn có đủ điều kiện?". API bắt buộc đăng nhập nên khách không gọi,
 * chỉ nhận đường dẫn đăng nhập quay lại đúng trang này.
 */
export function useEligibility(scholarshipId) {
  const isAuthenticated = useSelector(selectIsAuthenticated);
  const { pathname, search } = useLocation();
  const query = useQuery({
    queryKey: ['eligibility', scholarshipId],
    queryFn: () => scholarshipService.getEligibility(scholarshipId).then((res) => res.data),
    enabled: isAuthenticated && Boolean(scholarshipId),
    // 404 (học bổng vừa bị gỡ) thì thử lại cũng vô ích
    retry: (failureCount, error) => error?.status !== 404 && failureCount < 2,
  });

  return {
    isAuthenticated,
    loginPath: buildLoginPath(pathname, search),
    result: query.data?.data,
    isLoading: query.isLoading,
    isError: query.isError,
    refetch: query.refetch,
  };
}
```

Thêm vào cuối `frontend/src/pages/scholarshipDetail/hooks/index.js`:

```js
export { useEligibility } from './useEligibility';
```

- [ ] **Bước 2: Component danh sách**

`frontend/src/pages/scholarshipDetail/components/eligibilityList/index.jsx`:

```jsx
import { Link } from 'react-router-dom';
import { TONE_CLASS } from '~/utils/palette';
import { ROUTES } from '~/utils/routes';
import { ELIGIBILITY_OVERALL } from '~/pages/scholarshipDetail/constants';
import { buildEligibilityRows, hasProfileGap } from '~/pages/scholarshipDetail/helpers';

// Kết quả xét điều kiện: câu kết luận, mỗi tiêu chí một dòng (Đạt / Thiếu / Chưa rõ), link bổ sung hồ sơ khi thiếu
export default function EligibilityList({ result }) {
  const rows = buildEligibilityRows(result.checks);

  return (
    <>
      <p className="mt-1 text-label text-fg-muted">{ELIGIBILITY_OVERALL[result.overall]}</p>
      <ul className="mt-3 flex flex-col gap-3">
        {rows.map((row) => (
          <li key={row.criterion} className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="text-sm font-semibold text-heading">{row.label}</p>
              <p className="break-words text-label text-fg-muted">{row.detail}</p>
            </div>
            {/* Không gộp bằng cn(): tailwind-merge coi text-label (cỡ chữ tự đặt) và text-open-fg (màu) là cùng nhóm nên bỏ cỡ chữ */}
            <span className={`inline-flex h-6 shrink-0 items-center rounded-control px-2 text-label font-semibold ${TONE_CLASS[row.tone].box}`}>
              {row.statusLabel}
            </span>
          </li>
        ))}
      </ul>
      {hasProfileGap(result.checks) && (
        <Link
          to={ROUTES.profile}
          className="mt-4 inline-flex rounded-control text-label font-semibold text-brand-600 outline-none hover:text-brand-700 hover:underline focus-visible:ring-2 focus-visible:ring-brand-600/40"
        >
          Bổ sung hồ sơ để xét đủ
        </Link>
      )}
    </>
  );
}
```

Chú ý: nhãn trạng thái **không** ghép class bằng `cn()` (L11).

- [ ] **Bước 3: Component khối**

`frontend/src/pages/scholarshipDetail/components/eligibilityPanel/index.jsx`:

```jsx
import { Link } from 'react-router-dom';
import { Button } from '~/components/ui/button';
import { Card } from '~/components/ui/card';
import { Skeleton } from '~/components/ui/skeleton';
import EligibilityList from '~/pages/scholarshipDetail/components/eligibilityList';
import { ELIGIBILITY_SKELETON_ROWS } from '~/pages/scholarshipDetail/constants';
import { useEligibility } from '~/pages/scholarshipDetail/hooks';

// Khối "Bạn có đủ điều kiện?" ở cột phụ trang chi tiết. 4 trạng thái: khách (mời đăng nhập), đang tải,
// lỗi (thử lại), có kết quả. "Rỗng" ở đây là hồ sơ chưa điền: mọi dòng "Chưa rõ" kèm link bổ sung hồ sơ.
export default function EligibilityPanel({ scholarshipId }) {
  const { isAuthenticated, loginPath, result, isLoading, isError, refetch } = useEligibility(scholarshipId);

  return (
    <Card role="region" aria-labelledby="eligibilityTitle" className="p-5">
      <h2 id="eligibilityTitle" className="text-block-title text-heading">
        Bạn có đủ điều kiện?
      </h2>

      {!isAuthenticated && (
        <>
          <p className="mt-1 text-label text-fg-muted">So hồ sơ của bạn với yêu cầu bậc học, GPA, IELTS, quốc tịch và tuổi.</p>
          <Button asChild variant="outline" className="mt-4 h-10 w-full text-sm">
            <Link to={loginPath}>Đăng nhập để kiểm tra</Link>
          </Button>
        </>
      )}

      {isLoading && (
        <div aria-hidden="true" className="mt-3 flex flex-col gap-3">
          {Array.from({ length: ELIGIBILITY_SKELETON_ROWS }, (_, i) => (
            <Skeleton key={i} className="h-9 w-full rounded-inner" />
          ))}
        </div>
      )}

      {isError && !result && (
        <div role="alert">
          <p className="mt-1 text-label text-fg-muted">Không tải được kết quả xét điều kiện.</p>
          <Button type="button" variant="outline" onClick={() => refetch()} className="mt-4 h-10 w-full text-sm">
            Thử lại
          </Button>
        </div>
      )}

      {result && <EligibilityList result={result} />}
    </Card>
  );
}
```

- [ ] **Bước 4: Gắn vào trang**

`frontend/src/pages/scholarshipDetail/index.jsx`: thêm import sau dòng import `DetailSkeleton`:

```jsx
import EligibilityPanel from '~/pages/scholarshipDetail/components/eligibilityPanel';
```

và thay khối `<aside>` bằng:

```jsx
        <aside aria-label="Hành động" className="order-first mt-6 flex flex-col gap-3.5 lg:sticky lg:top-sticky lg:order-none">
          <ActionPanel scholarship={scholarship} />
          <EligibilityPanel scholarshipId={scholarship.id} />
        </aside>
```

`gap-3.5` trùng khoảng cách giữa các khối trong `ActionPanel`.

- [ ] **Bước 5: Sửa hồ sơ thì tính lại**

`frontend/src/hooks/useProfile.js`, trong `useUpdateProfile` → `onSuccess`, thêm sau `queryClient.setQueryData(['profile'], response.data);`:

```js
      // Kết quả "Bạn có đủ điều kiện?" tính từ hồ sơ nên phải tính lại
      queryClient.invalidateQueries({ queryKey: ['eligibility'] });
```

(Đăng xuất / đổi người dùng đã gọi `queryClient.clear()` ở `hooks/useAuth.js`, không cần thêm.)

- [ ] **Bước 6: Lint, test, build, quét quy ước**

```bash
cd frontend && npm run lint && npm test 2>&1 | grep -E "^ℹ (tests|fail)" && npm run build 2>&1 | tail -1
cd .. && grep -rnE "\[[0-9.]+px\]|#[0-9a-fA-F]{3,8}\b|navigate\('/|to=\"/" frontend/src/pages/scholarshipDetail/components/eligibility* frontend/src/pages/scholarshipDetail/hooks/useEligibility.js
```

Kỳ vọng: lint không lỗi; `tests 144`, `fail 0`; `✓ built`; `grep` không in gì.

- [ ] **Bước 7: Commit**

```bash
git add frontend/src/pages/scholarshipDetail/hooks/useEligibility.js frontend/src/pages/scholarshipDetail/hooks/index.js frontend/src/pages/scholarshipDetail/components/eligibilityList/index.jsx frontend/src/pages/scholarshipDetail/components/eligibilityPanel/index.jsx frontend/src/pages/scholarshipDetail/index.jsx frontend/src/hooks/useProfile.js
git commit -m "feat: khối \"Bạn có đủ điều kiện?\" ở trang chi tiết học bổng"
```

---

### Task 11: FE — dữ liệu demo (GitHub Pages)

**Files:**
- Modify: `frontend/src/utils/demo/demoData.js` (thêm trước khối "Đơn ứng tuyển minh họa")
- Modify: `frontend/src/utils/demo/demoAdapter.js` (import, route eligibility trước route chi tiết, route `/auth/me`)

- [ ] **Bước 1: Dữ liệu demo**

Trong `frontend/src/utils/demo/demoData.js`, thêm ngay trước dòng `// Đơn ứng tuyển minh họa đủ 3 chặng (chuẩn bị, chờ kết quả, đã có kết quả).`:

```js
// Kết quả "Bạn có đủ điều kiện?" theo DEMO_PROFILE (Thạc sĩ, GPA 3.4, IELTS 6.5), cùng dạng GET /scholarships/:id/eligibility.
// d1 đạt đủ, d9 thiếu bậc học (Tiến sĩ), học bổng khác dùng bản mặc định "Chưa rõ" (thiếu quốc tịch, tuổi trong hồ sơ)
const check = (criterion, status, need, have) => ({ criterion, status, need, have });
export const DEMO_ELIGIBILITY = {
  d1: {
    overall: 'eligible',
    checks: [
      check('degree', 'pass', 'Thạc sĩ', 'Thạc sĩ'),
      check('gpa', 'pass', '3.0/4', '3.4/4'),
      check('ielts', 'pass', '6.5', '6.5'),
      check('nationality', 'pass', 'VN', 'VN'),
      check('maxAge', 'pass', 'tối đa 35 tuổi', 'sinh năm 2000'),
    ],
  },
  d9: {
    overall: 'ineligible',
    checks: [
      check('degree', 'fail', 'Tiến sĩ', 'Thạc sĩ'),
      check('gpa', 'unknown', null, '3.4/4'),
      check('ielts', 'unknown', null, '6.5'),
      check('nationality', 'unknown', null, null),
      check('maxAge', 'unknown', 'tối đa 30 tuổi', null),
    ],
  },
};
export const DEMO_ELIGIBILITY_DEFAULT = {
  overall: 'unknown',
  checks: [
    check('degree', 'pass', 'Mọi bậc học', 'Thạc sĩ'),
    check('gpa', 'unknown', null, '3.4/4'),
    check('ielts', 'pass', '6.0', '6.5'),
    check('nationality', 'unknown', 'VN', null),
    check('maxAge', 'unknown', null, null),
  ],
};
```

- [ ] **Bước 2: Route demo**

`frontend/src/utils/demo/demoAdapter.js`, thay dòng import `demoData` bằng:

```js
import {
  DEMO_APPLICATIONS,
  DEMO_DOCUMENTS,
  DEMO_ELIGIBILITY,
  DEMO_ELIGIBILITY_DEFAULT,
  DEMO_PROFILE,
  DEMO_SCHOLARSHIPS,
  DEMO_USER,
} from '~/utils/demo/demoData';
```

Thêm **trước** dòng `const detail = url.match(/^\/scholarships\/([\w-]+)$/);`:

```js
  const eligibility = url.match(/^\/scholarships\/([\w-]+)\/eligibility$/);
  if (method === 'GET' && eligibility) {
    const data = DEMO_ELIGIBILITY[eligibility[1]] ?? DEMO_ELIGIBILITY_DEFAULT;
    return ok(config, { success: true, data });
  }
```

Thêm **trước** dòng `if (method === 'GET' && url === '/profile') …` (L10):

```js
  // useSessionBootstrap gọi /auth/me khi có phiên lưu sẵn: thiếu route này thì bản demo tự đăng xuất ngay sau khi tải
  if (method === 'GET' && url === '/auth/me') return ok(config, { success: true, data: DEMO_USER });
```

- [ ] **Bước 3: Build demo và xem thử**

```bash
cd frontend && npm run lint && npm run build:pages 2>&1 | tail -1
npx vite preview --mode pages --port 4179 --strictPort
```

Mở và kiểm bằng mắt (tắt server bằng Ctrl+C sau khi xem):
- `http://localhost:4179/SchoolarsGo/scholarships/chevening-scholarship`: góc phải có tài khoản "Hoàng Anh" (không còn nút "Đăng nhập"); khối ghi "đạt các điều kiện cơ bản", 5 dòng "Đạt" màu xanh.
- `…/scholarships/eiffel-excellence`: "Thiếu" (đỏ) ở Bậc học, 4 dòng "Chưa rõ" (xám), có link "Bổ sung hồ sơ để xét đủ".
- `…/scholarships/hoc-bong-vallet`: bản mặc định "Chưa rõ" + link bổ sung hồ sơ.
- Thu cửa sổ về 360 / 768 / 1024 / 1280px: không cuộn ngang (`document.documentElement.scrollWidth === clientWidth`), nhãn trạng thái cỡ chữ 12px (không phình to).

- [ ] **Bước 4: Commit**

```bash
git add frontend/src/utils/demo/demoData.js frontend/src/utils/demo/demoAdapter.js
git commit -m "feat: dữ liệu demo xét điều kiện, sửa bản demo tự đăng xuất (thiếu /auth/me)"
```

---

### Task 12: Tài liệu: Nhật ký quy tắc, CHANGELOG, việc tồn đọng, thay đổi có chủ ý

**Files:**
- Modify: `docs/frontendRules/frontendRules.md` (đầu bảng "Nhật ký quy tắc")
- Modify: `CHANGELOG.md` (mục mới trên cùng)
- Modify: `docs/pendingWork.md` (mục 6)

- [ ] **Bước 1: Nhật ký quy tắc** — thêm 2 dòng lên **đầu** bảng (ngày đổi thành ngày làm thật nếu khác):

```markdown
| 2026-12-01 | Nhãn trạng thái ghép `cn('… text-label …', 'bg-open-bg text-open-fg')` mất cỡ chữ: tailwind-merge coi `text-label` (cỡ chữ tự đặt trong `tailwind.config.js`) và `text-open-fg` (màu) là cùng nhóm `text-*` nên giữ class sau | Không gộp bằng `cn()` một class cỡ chữ tự đặt (`text-label`, `text-ui`, `text-stat`…) với class màu `text-*` của token; ghép bằng template string hoặc đặt cỡ chữ ở thẻ cha. Kiểm bằng `twMerge(...)` khi nghi ngờ | `pages/scholarshipDetail/components/eligibilityList` |
| 2026-12-01 | Bản demo GitHub Pages tự đăng xuất ngay sau khi tải (`useSessionBootstrap` gọi `/auth/me`, `demoAdapter` không có route này); link đăng nhập kèm `?redirect=` ghép tay ở `ProtectedRoute` | Route nào hook chạy lúc khởi động gọi thì `demoAdapter` phải có; đường dẫn đăng nhập quay lại trang hiện tại dựng bằng `buildLoginPath()` (`utils/session.js`), không ghép tay | `utils/demo/demoAdapter.js`, `utils/session.js`, `components/common/ProtectedRoute.jsx` |
```

- [ ] **Bước 2: CHANGELOG** — thêm ngay dưới đoạn mở đầu (trên mục `## 11/2026 — Lịch deadline mới…`):

```markdown
## 12/2026 — Xét điều kiện học bổng (AI gợi ý, Phần 2)

- API mới `GET /api/scholarships/:id/eligibility` (cần đăng nhập): xét bậc học, GPA, IELTS, quốc tịch, tuổi tối đa; mỗi tiêu chí `pass` / `fail` / `unknown`, kèm `overall`.
- Trang chi tiết học bổng có khối "Bạn có đủ điều kiện?" (Đạt / Thiếu / Chưa rõ); khách thấy nút "Đăng nhập để kiểm tra". Bản demo có dữ liệu minh họa.
- Một nơi quy đổi điểm: `backend/src/constants/eligibility.js` + `utils/eligibility.js` (`toGpa4`, `toIelts`); bỏ `utils/gpa.js`.
- **Thay đổi hành vi có chủ ý:** TOEFL iBT → IELTS theo bảng ETS (94–101 → 7.0, 79–93 → 6.5, 46–59 → 5.5…) thay cho bảng cũ trong `extractIeltsScore` (94 → 7.5, 79 → 7…); gợi ý theo luật đọc "TOEFL iBT …" trong `english_level` nhận điểm IELTS mới.
- Bản demo không còn tự đăng xuất sau khi tải.
```

- [ ] **Bước 3: Việc tồn đọng** — thêm vào cuối mục `## 6. Việc nhỏ ghi lại để khỏi quên` của `docs/pendingWork.md`:

```markdown
- Xét điều kiện (AI gợi ý Phần 2): `scholarships.eligible_nationalities` và `max_age` chưa có nguồn ghi (ingestion và form admin đều không có), nên hai tiêu chí này luôn "Chưa rõ" và `overall` gần như không bao giờ là `eligible`. Cần thêm vào form admin và / hoặc bước AI trích xuất của ingestion.
- `extractIeltsScore` chỉ nhận "TOEFL iBT 100" / "TOEFL IBT 100": regex bắt buộc chữ `B` nên "TOEFL 100" trả `null`.
- Bảng TOEIC → IELTS trong `constants/eligibility.js` là số tạm (không có bảng chính thức), chờ vai trò AI duyệt.
```

- [ ] **Bước 4: Thay đổi có chủ ý** — danh sách mã `C##` ở `docs/verify/evidence/intentionalChanges.md` hiện chỉ có trên nhánh `verify/post-refactor` (không có trên `dev`). Không sửa nhánh đó trong PR này. Ghi vào mô tả PR mục "Thay đổi có chủ ý (đề xuất C26–C27)":
  - C26: TOEFL iBT → IELTS theo bảng ETS (`utils/helpers.js extractIeltsScore` dùng `toIelts`), ảnh hưởng điểm gợi ý theo luật.
  - C27: route mới `GET /api/scholarships/:id/eligibility` (auth; 400 id không phải UUID; 404 học bổng không có / tắt / hết hạn).
  Hỏi người phụ trách kiểm định có cần thêm vào `intentionalChanges.md` (câu hỏi mở Q5).

- [ ] **Bước 5: Commit**

```bash
git add docs/frontendRules/frontendRules.md CHANGELOG.md docs/pendingWork.md
git commit -m "docs: nhật ký quy tắc, CHANGELOG và việc tồn đọng của xét điều kiện"
```

---

### Task 13: Kiểm tra cuối và bàn giao

- [ ] **Bước 1: Cổng kiểm tra toàn bộ**

```bash
cd /Users/hosynguyen/sgEligibility/backend && npm run lint 2>&1 | grep problems && npm run test:contract 2>&1 | grep -E "^ℹ (tests|fail)" && npm run test:ingestion 2>&1 | grep -E "^ℹ (tests|fail)"
cd /Users/hosynguyen/sgEligibility/frontend && npm run lint && npm test 2>&1 | grep -E "^ℹ (tests|fail)" && npm run build 2>&1 | tail -1 && npm run build:pages 2>&1 | tail -1
cd /Users/hosynguyen/sgEligibility && node .claude/hooks/ciConventions.mjs upstream/dev
```

Kỳ vọng: BE lint `0 errors, 42 warnings` (không tăng), contract `tests 181`, `fail 0`, ingestion `fail 0`; FE lint không lỗi, `tests 144`, `fail 0`, hai bản build `✓ built`; `ciConventions` không báo vi phạm mới (`select('*')` ở `findByIdOrSlug` là dòng cũ, không tính). Sau đó chạy `/verify` và `/review-diff upstream/dev` (be-reviewer, fe-reviewer, security-reviewer) theo `docs/harness.md`, sửa phát hiện thật rồi commit.

- [ ] **Bước 2: Checklist CLAUDE.md 1.3**

```
□ Số dòng: service 163/200, model 143/250, controller 30/100, component 49 và 38/200, hook 31/150
□ FE: R1–R11 (không ternary lồng, TONE_CLASS là bản đồ màu duy nhất, nhãn trong constants/, không [Npx], ROUTES, helper có test, hook ở lại trang)
□ FE màn hình: skeleton, rỗng (hồ sơ chưa điền), lỗi có "Thử lại", có dữ liệu; 360/768/1024/1280px không cuộn ngang
□ BE route mới: auth; dữ liệu theo req.user.id (không nhận user_id từ client); validate params
□ BE query: chọn cột cụ thể, đọc song song Promise.all, không N+1; service mới có test
□ Không console.log, import thừa, code bị comment
```

- [ ] **Bước 3: Dừng và báo người dùng**

Báo: số commit, kết quả Bước 1, Task 7 đã chạy trên Supabase local hay chưa, các câu hỏi mở. **Chưa push, chưa mở PR.** Khi được yêu cầu: `git push -u origin feat/aiEligibility`, mở PR vào `dev` của upstream (`HoangAnh-ToiChoi/SchoolarsGo`), mô tả gồm "Lệch so với spec", "Thay đổi có chủ ý (đề xuất C26–C27)", ảnh chụp 3 trạng thái của khối; chỉ merge khi CI xanh đủ các check bắt buộc.

---

## Câu hỏi mở cần người quyết

| # | Câu hỏi | Mặc định trong kế hoạch |
|---|---|---|
| Q1 | `eligible_nationalities` / `max_age` không có nguồn ghi → gần như mọi học bổng `overall = unknown`. Giữ đúng spec, hay coi NULL là "không giới hạn" theo ghi chú migration 008, hay bổ sung 2 cột vào form admin / bước AI của ingestion trước? | Giữ đúng spec (NULL → `unknown`), ghi việc bổ sung nguồn vào `pendingWork.md` |
| Q2 | GPA thang 10 / 5 → 4: giữ tuyến tính (hiện hành, C10) hay đổi sang bảng bậc thang (8.5–10 → 4.0, 7.0–8.4 → 3.0…)? Spec ghi "vai trò AI cung cấp số liệu" | Giữ tuyến tính |
| Q3 | Bảng TOEIC → IELTS (cận dưới bảng phổ biến) và đổi TOEFL sang bảng ETS (đổi điểm gợi ý theo luật): vai trò AI duyệt số trước khi merge? | Dùng bảng trong kế hoạch, ghi là thay đổi có chủ ý C26 |
| Q4 | Kết luận khi `overall = unknown`: câu "Chưa đủ thông tin để kết luận…" có đủ rõ, hay muốn hiện "Đạt các điều kiện đã biết" khi không có `fail` và mọi `unknown` đều do học bổng không ghi? (giao diện cố định không đổi, chỉ đổi chữ FE) | Câu hiện tại |
| Q5 | Thêm C26–C27 vào `docs/verify/evidence/intentionalChanges.md` (nhánh `verify/post-refactor`) hay chỉ ghi trong PR + CHANGELOG? | Chỉ ghi trong PR + CHANGELOG |

---

## Tự rà kế hoạch so với thiết kế

| Yêu cầu (`aiRecommend.md` + giao việc) | Task |
|---|---|
| Bảng quy đổi `constants/eligibility.js`: GPA 10 / 5 → 4, TOEFL / TOEIC → IELTS, nơi quy đổi duy nhất | 1, 2 |
| `utils/eligibility.js` `toGpa4`, `toIelts` (giao diện cố định 2) | 1 |
| `eligibility.service` hàm thuần, 5 tiêu chí, pass / fail / unknown theo bảng 4.1, `RECOMMEND_TRUSTED_DEGREE_SOURCES` | 4 |
| `evaluate(profile, scholarship, today)` đồng bộ, `overall` theo luật cố định, `ELIGIBILITY_*_COLUMNS` | 1, 4 |
| `GET /scholarships/:id/eligibility`: auth, zod UUID, 404 | 3, 5 |
| Doc swagger cho route | 6 |
| Test contract: mỗi tiêu chí đủ 3 trạng thái, đầu vào sai, không tìm thấy | 4 (trạng thái, hồ sơ rỗng, 404), 5 (401, 400, 404, 200), 1–2 (quy đổi, đầu vào sai) |
| Test trên DB thật | 7 |
| FE khối "Bạn có đủ điều kiện?": Đạt / Thiếu / Chưa rõ bằng `open` / `urgent` / `fg-muted`; khách "Đăng nhập để kiểm tra" | 9, 10 |
| FE service + hook TanStack Query, helpers có test, 4 trạng thái | 8, 9, 10 |
| `demoData` cho GitHub Pages | 11 |
| Đối chiếu frontendRules R1–R11, ghi Nhật ký quy tắc | 10 (Bước 6), 12, 13 |
| Danh sách thay đổi có chủ ý | 12 (Bước 2, 4) |
| Không push / PR khi chưa được yêu cầu; PR vào `dev`, CI xanh rồi merge | Điều kiện trước khi bắt đầu, 13 |

Toàn bộ code BE, FE và test trong kế hoạch được lấy nguyên từ bản đã chạy thử ngày 2026-12-01 trên ảnh chụp `upstream/dev` (`6cae1fc`, đã chứa `cedc045`) trong thư mục nháp ngoài repo:
- BE: `npm run test:contract` **181 test qua** (160 cũ + 21 mới: 5 quy đổi, 12 service, 4 route), `npm run test:ingestion` 80 qua, `npm run lint` 0 lỗi / 42 cảnh báo (bằng mốc), đặc tả swagger dựng được, quét quy ước (`.claude/hooks/lib/conventions.mjs`) không có vi phạm mới.
- FE: `npm test` **144 test qua** (136 cũ + 8 mới), `npm run lint` 0 lỗi, `npm run build` và `npm run build:pages` qua; xem bản demo ở 360 / 768 / 1024 / 1280px không cuộn ngang, đủ trạng thái khách / đang tải / có kết quả.
- Chưa chạy: `tests/integration/eligibility.test.js` trên Supabase local (máy nháp không bật Docker); khi thiếu môi trường file tự bỏ qua đúng như các test integration khác.
