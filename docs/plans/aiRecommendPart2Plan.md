# AI gợi ý học bổng: Phần 2 (xét điều kiện + khối "Bạn có đủ điều kiện?") — kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Mục tiêu:** BE xét 5 điều kiện cứng (bậc học, GPA, IELTS, quốc tịch, tuổi tối đa) của một học bổng với hồ sơ người dùng qua `GET /scholarships/:id/eligibility`; FE hiện kết quả trong khối "Bạn có đủ điều kiện?" ở trang chi tiết học bổng. Admin nhập được quốc tịch được nhận / tuổi tối đa của học bổng, người dùng nhập được quốc tịch / năm sinh trong hồ sơ, để hai tiêu chí này có dữ liệu. Bảng quy đổi điểm (GPA thang 10 / 5 → 4, TOEFL / TOEIC → IELTS) gom về một nơi để Phần 3 dùng lại khi dựng request `/v1/rank`.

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

## Quyết định đã chốt

| # | Câu hỏi | Quyết định | Ngày |
|---|---|---|---|
| Q1 | `eligible_nationalities` / `max_age` không có nguồn ghi | **Bổ sung vào cả form admin và form hồ sơ** (Task 6, 7, 13, 14). Luật xét **giữ đúng spec**: NULL = `unknown` ("Chưa rõ"), không phải "không giới hạn". Bộ kéo học bổng **không** tự điền (không thêm trích xuất). Ghi chú cũ trong migration 008 không sửa (migration đã chạy), nghĩa đúng ghi ở `docs/database.md` (Task 16) | 2026-12-01 |
| Q2 | GPA thang 10 / 5 → 4 | Giữ tuyến tính (hiện hành, C10) | 2026-12-01 |
| Q3 | Bảng TOEFL / TOEIC → IELTS | **Đã duyệt 2026-12-01:** TOEFL theo bảng ETS (94 → 7.0), TOEIC theo bảng trong `constants/eligibility.js`. Đổi điểm gợi ý theo luật ghi là thay đổi có chủ ý **C26** | 2026-12-01 |
| Q4 | Câu kết luận khi `overall = unknown` | Giữ câu hiện tại ("Chưa đủ thông tin để kết luận, xem từng mục bên dưới.") | 2026-12-02 |
| Q5 | Danh sách thay đổi có chủ ý ở đâu | **Đưa vào `dev`:** tạo `docs/intentionalChanges.md` trên nhánh này, chép C01–C25 có lọc (Task 16), thêm C26–C28. Cũng ghi ở CHANGELOG, `docs/api.md`, mô tả PR. Phần 3 đánh mã từ C29 | 2026-12-02 |
| — | Trang `/recommend` cũ trong Phần 3 (POST dạng cũ, GET dạng mới, Phần 5 xóa lớp chuyển đổi) | Đã duyệt; không ảnh hưởng Phần 2 | 2026-12-02 |

## Lệch so với spec và cách xử lý

Code thật có vài chỗ khác với giả định của spec. Giao diện cố định vẫn giữ nguyên tên; dưới đây là chỗ lệch và cách xử lý.

| # | Chỗ lệch | Xử lý trong kế hoạch |
|---|---|---|
| L1 | Repo **đã có** `backend/src/utils/gpa.js` xuất `toGpa4(gpa, scale)` trả `undefined` khi sai, dùng ở `profile.service.js` và `cvExtract.service.js`, kèm hằng `GPA_TARGET_SCALE`, `GPA_DECIMALS` trong `constants/cv.js`. Giao diện cố định đòi `utils/eligibility.js` có `toGpa4(value, scale)` trả `null`. | Spec 4.1 nói bảng quy đổi là "nơi quy đổi duy nhất", nên **gộp**: viết `toGpa4` mới trong `utils/eligibility.js`, chuyển 2 chỗ gọi sang, xóa `utils/gpa.js` và 2 hằng trong `constants/cv.js` (Task 2). `cvExtract` giữ hành vi cũ bằng `toGpa4(...) ?? undefined`: bản nháp CV gửi `null` thì FE gửi lại, `z.coerce.number(null)` thành GPA 0. Test hiện có (`cvExtract`, `profileUpdate`) bảo vệ hành vi. |
| L2 | "Bảng quy đổi GPA thang 10 / 5 → 4": code hiện tại (mã có chủ ý C10) quy đổi **tuyến tính** `gpa / thang × 4` (8.5/10 → 3.4, có test). | Giữ tuyến tính, không đổi sang bảng bậc thang (Q2 đã chốt). |
| L3 | `utils/helpers.js extractIeltsScore` đang tự có bảng TOEFL → IELTS riêng (94 → 7.5, 79 → 7, 40 → 5…), lệch bảng ETS công bố (94–101 → 7.0, 79–93 → 6.5, 46–59 → 5.5…). | Cho `extractIeltsScore` gọi `toIelts` (một bảng duy nhất, theo ETS). **Thay đổi hành vi có chủ ý:** gợi ý hiện tại (`recommendMatch`) đọc IELTS từ `english_level` dạng "TOEFL iBT 100" sẽ nhận 7.0 thay vì 7.5. Đã duyệt 2026-12-01 (Q3); ghi là C26 trong `docs/intentionalChanges.md` (Task 16) và CHANGELOG (Task 17). |
| L4 | `scholarships.eligible_nationalities` và `max_age` (migration 008) **không có nguồn nào ghi**: ingestion (`ingestion/toRow.js`) và form admin (`validations/admin.validation.js`) đều không có hai cột này. Migration 008 ghi chú "NULL = nhận mọi quốc tịch", còn spec 4.1 nói học bổng không ghi yêu cầu thì `unknown`. | Theo **spec**: NULL / mảng rỗng → `unknown` (Q1). Thêm nguồn ghi: form admin (Task 6, 13). Bộ kéo học bổng vẫn không điền nên học bổng kéo về luôn "Chưa rõ" ở hai tiêu chí này cho tới khi admin nhập; ghi vào `docs/pendingWork.md` (Task 17). Nghĩa đúng của NULL ghi ở `docs/database.md`, không sửa migration 008 (Task 16). |
| L5 | Hồ sơ chỉ có `birth_year`, không có ngày sinh. | `maxAge` có thêm một nhánh `unknown`: sát tuổi (đủ hay không tùy ngày sinh). Chỉ `fail` khi tuổi nhỏ nhất có thể (`năm nay − năm sinh − 1`) vẫn > `max_age`, đúng luật `recommendMatch #age` đang chạy. |
| L6 | Spec chỉ nói "không tìm thấy học bổng thì 404". | `findEligibilityById` dùng cùng điều kiện với trang chi tiết (`is_active = true` và chưa quá hạn): học bổng đã tắt / hết hạn cũng 404, để trang chi tiết và khối điều kiện nhất quán. |
| L7 | Spec mục 6: "hook TanStack Query trong `hooks/`". | Hook chỉ một trang dùng nên đặt ở `pages/scholarshipDetail/hooks/useEligibility.js` (R11). Hàm gọi API đặt ở `services/scholarship.service.js` như spec. |
| L8 | Hồ sơ có **hai** nguồn điểm tiếng Anh: `english_level` (chữ tự do, "IELTS 7.0") và `certificates` (JSONB `[{ type, score }]`, migration 008). | `evaluate` lấy điểm IELTS **cao nhất** từ cả hai nguồn; `have` ghi rõ nếu là điểm quy đổi: `"7.0 (quy đổi từ TOEFL iBT 100)"`. |
| L9 | `profiles.gpa` đã lưu theo thang 4 (`profile.service #normalizeGpa`, `gpa_scale` luôn `'4.0'`). | `evaluate` gọi `toGpa4(profile.gpa)` (thang mặc định 4) chỉ để kiểm khoảng 0–4 và làm tròn; không đọc `gpa_scale`. |
| L10 | Bản demo GitHub Pages hiện **tự đăng xuất ngay sau khi tải**: `useSessionBootstrap` gọi `GET /auth/me`, `demoAdapter` không có route này nên trả lỗi → `loggedOut()`. Không sửa thì khối mới chỉ hiện trạng thái "khách" trên demo. | Thêm route `/auth/me` vào `demoAdapter` (Task 15). Lỗi có từ trước, ghi vào Nhật ký quy tắc. |
| L11 | Phát hiện khi chạy thử: `cn()` (tailwind-merge) **bỏ cỡ chữ tự đặt** `text-label` khi gộp với class màu `text-open-fg` (`twMerge('text-label … text-open-fg')` → mất `text-label`). | Nhãn trạng thái ghép class bằng template string, không qua `cn()`; ghi vào Nhật ký quy tắc (Task 17). |
| L13 | Form hồ sơ FE: "Quốc tịch", "Năm sinh" hiện chỉ là ô **khóa** "Sắp ra mắt" (`pages/profile/constants/futureSignalFields.js`), dù BE (`profile.validation.js`, `constants/profile.js`) đã nhận hai trường. | Thành ô thật (Task 14): quốc tịch chọn từ danh sách mã ISO, năm sinh là số; validate năm sinh ở FE (1940 – năm nay). **Độ hoàn thiện hồ sơ không đổi**: FE chỉ đếm `PROFILE_SIGNAL_FIELDS`, BE `RECOMMEND_CORE_PROFILE_FIELDS` / `SUPPORTING` không có hai trường này. |
| L14 | `PUT /profile` không xóa được `nationality` / `birth_year`: `''` sai regex / bị `z.coerce` thành 0, `null` cũng bị từ chối. | Cho `.nullable()` (Task 7); FE gửi `null` khi xóa (`toProfilePayload`, Task 14). Thay đổi có chủ ý C28. |
| L15 | Admin: `createScholarship` / `updateScholarship` dựng SQL theo khóa đã qua zod và trả `RETURNING *` (có từ trước); form sửa đọc bản đầy đủ qua `GET /scholarships/:id` (`select('*')` có từ trước). Nhóm `/api/admin/*` chưa có swagger. | Không cần sửa model admin: thêm trường vào zod là ghi được (pg nhận mảng JS cho `TEXT[]`). Không đổi `RETURNING *` / `select('*')` cũ trong PR này (ngoài phạm vi, đã có trong danh sách quét quy ước). Swagger chỉ thêm cột vào schema `ScholarshipDetail`, `Profile`, `ProfileUpdate` (Task 8). |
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
| `backend/src/constants/admin.js`, `backend/src/validations/admin.validation.js` (+ `adminValidation`, `adminService` test) | Admin nhập `eligible_nationalities`, `max_age` |
| `backend/src/validations/profile.validation.js` (+ `profileUpdate` test) | `nationality`, `birth_year` nhận `null` để xóa |
| `backend/src/docs/swagger/schemas.js` | Cột mới ở `ScholarshipDetail`, `Profile`, `ProfileUpdate` |
| `frontend/src/pages/admin/scholarships/constants/*`, `helpers/parseCountryCodes.js` (mới, có test), `helpers/toScholarshipForm.js`, `toScholarshipPayload.js` (+ test), `components/scholarshipFormFields` | Ô "Quốc tịch được nhận", "Tuổi tối đa" ở form admin |
| `frontend/src/pages/profile/constants/nationalityOptions.js`, `eligibilityFields.js` (mới), `futureSignalFields.js`, `helpers/validateBirthYear.js`, `toProfilePayload.js` (mới, có test), `components/profileForm` | Ô "Quốc tịch", "Năm sinh" thật trong hồ sơ |
| `docs/intentionalChanges.md` (mới) | Danh sách thay đổi có chủ ý trên `dev`: C01–C25 chép có lọc + C26–C28 |
| `docs/api.md`, `docs/database.md`, `CHANGELOG.md`, `docs/pendingWork.md`, `docs/frontendRules/frontendRules.md` | Tài liệu |

Giới hạn số dòng sau khi sửa (đã đo): `eligibility.service.js` 163 / 200, `scholarship.model.js` 143 / 250, `scholarship.controller.js` 30 / 100, `eligibilityPanel` 49 / 200, `eligibilityList` 38 / 200, `useEligibility.js` 31 / 150, `profileForm` 180 / 200, `scholarshipFormFields` 70 / 200.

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

Model chỉ truy vấn, không có nghiệp vụ. Test qua model giả ở Task 4 và qua DB thật ở Task 9.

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

### Task 6: Admin nhập quốc tịch được nhận và tuổi tối đa (BE)

**Files:**
- Modify: `backend/src/constants/admin.js`
- Modify: `backend/src/validations/admin.validation.js`
- Test: `backend/tests/contracts/adminValidation.contract.test.js`, `backend/tests/contracts/adminService.contract.test.js`

Bộ kéo học bổng (`ingestion/toRow.js`, `ingestion/store.js`) **không** điền `eligible_nationalities`, `max_age` và kế hoạch này không thêm trích xuất: hai cột chỉ do admin nhập tay. Ghi / đọc không cần sửa model: `adminModel.createScholarship` / `updateScholarship` dựng `INSERT` / `UPDATE` theo đúng các khóa đã qua zod (pg nhận mảng JS cho cột `TEXT[]`), còn form sửa của admin tải bản đầy đủ qua `GET /scholarships/:id` (`findByIdOrSlug`) nên đã có hai cột. `RETURNING *` của hai hàm admin có từ trước, không đổi trong PR này.

- [ ] **Bước 1: Viết test**

Thêm vào cuối `backend/tests/contracts/adminValidation.contract.test.js`:

```js
test('yêu cầu xét điều kiện: quốc tịch (mã ISO, chữ hoa, bỏ trùng) và tuổi tối đa 10–100', () => {
  const data = adminCreateScholarshipSchema.parse({ ...BASE, eligible_nationalities: ['vn', 'LA', 'VN'], max_age: '35' });
  assert.deepEqual(data.eligible_nationalities, ['VN', 'LA']);
  assert.equal(data.max_age, 35);
});

test('yêu cầu xét điều kiện: danh sách rỗng hoặc null lưu NULL (Chưa rõ); tuổi null là xóa, rỗng là không gửi', () => {
  assert.deepEqual(adminUpdateScholarshipSchema.parse({ eligible_nationalities: [] }), { eligible_nationalities: null });
  assert.deepEqual(adminUpdateScholarshipSchema.parse({ eligible_nationalities: null, max_age: null }), { eligible_nationalities: null, max_age: null });
  assert.equal(adminCreateScholarshipSchema.parse({ ...BASE, max_age: '' }).max_age, undefined);
});

test('yêu cầu xét điều kiện: mã quốc gia hoặc tuổi sai miền bị từ chối', () => {
  const bad = [
    { eligible_nationalities: ['VNM'] }, { eligible_nationalities: ['V1'] }, { eligible_nationalities: 'VN' },
    { eligible_nationalities: Array.from({ length: 51 }, () => 'VN') },
    { max_age: 9 }, { max_age: 101 }, { max_age: 30.5 }, { max_age: 'abc' },
  ];
  // Kèm một trường hợp lệ: nếu zod bỏ lặng lẽ trường sai thì parse vẫn thành công và test phải báo
  for (const data of bad) {
    assert.equal(adminUpdateScholarshipSchema.safeParse({ title: 'A', ...data }).success, false, JSON.stringify(data));
  }
});
```

Thêm vào cuối `backend/tests/contracts/adminService.contract.test.js`:

```js
test('tạo / sửa học bổng: quốc tịch và tuổi tối đa admin nhập được chuyển nguyên xuống model', async () => {
  const calls = recordingModel({ id: 's1' });
  await adminService.addScholarship({ title: 'A', eligible_nationalities: ['VN'], max_age: 35 });
  await adminService.modifyScholarship('s1', { eligible_nationalities: null, max_age: null });
  assert.deepEqual(calls[0][1].eligible_nationalities, ['VN']);
  assert.equal(calls[0][1].max_age, 35);
  assert.deepEqual(calls[1][2], { eligible_nationalities: null, max_age: null });
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/adminValidation.contract.test.js tests/contracts/adminService.contract.test.js`
Kỳ vọng: 3 test validation hỏng (zod bỏ trường lạ nên `eligible_nationalities` / `max_age` là `undefined`, giá trị sai vẫn `success: true`). Test service đã qua (service chuyển nguyên dữ liệu), giữ làm lưới cho lần sửa sau.

- [ ] **Bước 3: Hằng số**

`backend/src/constants/admin.js`, thay dòng `export { ADMIN_DEGREE_SOURCE, ADMIN_VALID_ROLES };` bằng:

```js
// Yêu cầu xét điều kiện admin nhập tay (bộ kéo học bổng không điền). Tuổi khớp CHECK của migration 008
const ADMIN_MAX_AGE_MIN = 10;
const ADMIN_MAX_AGE_MAX = 100;
const ADMIN_MAX_NATIONALITIES = 50;

export { ADMIN_DEGREE_SOURCE, ADMIN_VALID_ROLES, ADMIN_MAX_AGE_MIN, ADMIN_MAX_AGE_MAX, ADMIN_MAX_NATIONALITIES };
```

- [ ] **Bước 4: Validation**

`backend/src/validations/admin.validation.js`:

1. Thêm import sau dòng `import { DEGREES } from './scholarship.validation.js';`:

```js
import { ADMIN_MAX_AGE_MIN, ADMIN_MAX_AGE_MAX, ADMIN_MAX_NATIONALITIES } from '~/constants/admin.js';
import { PROFILE_NATIONALITY_PATTERN } from '~/constants/profile.js';
```

2. Đổi tên `parseAmount` thành `parseNumber` (dùng chung cho số tiền và tuổi):

```js
const parseNumber = (value) => toNumber(emptyToUndefined(value));
const amountField = z.preprocess(parseNumber, z.number().min(0).max(MAX_AMOUNT).nullable().optional());
```

3. Thêm ngay trước dòng `// Ô ngày của trình duyệt …`:

```js
// Tuổi tối đa (migration 008). Rỗng là "không gửi", null là xóa (về "Chưa rõ")
const maxAgeField = z.preprocess(
  parseNumber,
  z.number().int().min(ADMIN_MAX_AGE_MIN).max(ADMIN_MAX_AGE_MAX).nullable().optional()
);

// Mã ISO 2 chữ, đổi chữ hoa, bỏ trùng. Danh sách rỗng lưu NULL: học bổng không ghi quốc tịch → xét điều kiện "Chưa rõ"
function toNationalityList(codes) {
  const upper = codes.map((code) => code.toUpperCase());
  const unique = [...new Set(upper)];
  return unique.length > 0 ? unique : null;
}
const nationalitiesField = z
  .array(z.string().regex(PROFILE_NATIONALITY_PATTERN, 'Mã quốc gia là 2 chữ cái, ví dụ VN'))
  .max(ADMIN_MAX_NATIONALITIES)
  .transform(toNationalityList)
  .nullable()
  .optional();
```

4. Trong `scholarshipFields`, thêm sau dòng `min_ielts: …`:

```js
  eligible_nationalities: nationalitiesField,
  max_age: maxAgeField,
```

`adminUpdateScholarshipSchema` (`.partial()` + `dropUndefined`) tự nhận hai trường mới; `null` được giữ để xóa giá trị.

- [ ] **Bước 5: Chạy lại, kỳ vọng PASS**

Run: lệnh ở Bước 2, rồi `npm run test:contract 2>&1 | grep -E "^ℹ (tests|fail)"`.
Kỳ vọng: file vừa chạy `fail 0`; toàn bộ contract `tests 185`, `fail 0`.

- [ ] **Bước 6: Commit**

```bash
git add backend/src/constants/admin.js backend/src/validations/admin.validation.js backend/tests/contracts/adminValidation.contract.test.js backend/tests/contracts/adminService.contract.test.js
git commit -m "feat: admin nhập quốc tịch được nhận và tuổi tối đa của học bổng"
```

---

### Task 7: Hồ sơ cho xóa quốc tịch và năm sinh (BE)

**Files:**
- Modify: `backend/src/validations/profile.validation.js` (2 dòng `nationality`, `birth_year`)
- Test: `backend/tests/contracts/profileUpdate.contract.test.js`

`PUT /profile` đã nhận `nationality`, `birth_year` (migration 008), nhưng không xóa được: chuỗi rỗng sai regex / `z.coerce` thành 0 (dưới 1940) nên 400, còn `null` cũng 400. Ô hồ sơ ở Task 14 gửi `null` khi người dùng xóa. `profile.model.upsertProfile` đã ghi cả giá trị `null` (chỉ bỏ `undefined`).

- [ ] **Bước 1: Viết test** — thêm vào `backend/tests/contracts/profileUpdate.contract.test.js`, ngay trước test `'PUT /profile từ chối giá trị sai miền của trường mới'`:

```js
test('PUT /profile: gửi null để xóa quốc tịch / năm sinh (không bị đổi thành 0 hay chuỗi rỗng)', () => {
  assert.deepEqual(profileUpdateSchema.parse({ nationality: null, birth_year: null }), { nationality: null, birth_year: null });
  assert.ok(fails({ nationality: '' }));
  assert.ok(fails({ birth_year: '' }));
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd backend && node --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --test tests/contracts/profileUpdate.contract.test.js`
Kỳ vọng: 1 test hỏng (`ZodError` với `nationality: null`).

- [ ] **Bước 3: Validation** — trong `backend/src/validations/profile.validation.js`, thay 2 dòng `nationality: …` và `birth_year: …` bằng:

```js
  // null = người dùng xóa giá trị (xét điều kiện về "Chưa rõ"); nullable đứng ngoài nên null không bị coerce thành 0
  nationality: z.string().regex(PROFILE_NATIONALITY_PATTERN, 'nationality là mã quốc gia 2 chữ cái, ví dụ VN').transform(toUpperCase).nullable().optional(),
  birth_year: z.coerce.number().int().min(PROFILE_BIRTH_YEAR_MIN).max(PROFILE_BIRTH_YEAR_MAX).nullable().optional(),
```

- [ ] **Bước 4: Chạy lại, kỳ vọng PASS**

Run: lệnh ở Bước 2, rồi `npm run test:contract 2>&1 | grep -E "^ℹ (tests|fail)"`.
Kỳ vọng: `fail 0`; toàn bộ contract `tests 186`.

- [ ] **Bước 5: Commit**

```bash
git add backend/src/validations/profile.validation.js backend/tests/contracts/profileUpdate.contract.test.js
git commit -m "feat: PUT /profile nhận null để xóa quốc tịch và năm sinh"
```

---

### Task 8: Swagger và `docs/api.md`

**Files:**
- Modify: `backend/src/docs/swagger/scholarships.paths.js`
- Modify: `backend/src/docs/swagger/schemas.js` (`ScholarshipDetail`, `Profile`, `ProfileUpdate`)
- Modify: `docs/api.md` (sau mục `### GET /api/scholarships/:id`, và bảng "Endpoint Status")

Nhóm route `/api/admin/*` chưa có trong swagger (`docs/swagger/index.js` không có file `admin.paths.js`); kế hoạch không thêm cả nhóm, chỉ khai báo hai cột mới ở schema học bổng mà form admin đọc lại qua `GET /scholarships/:id`.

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

- [ ] **Bước 1b: Schema cột mới (`schemas.js`)**

Thêm sau dòng `const BOOLEAN = { type: 'boolean' };`:

```js
// Cột của migration 008 dùng để xét điều kiện: null = chưa rõ (không phải "không giới hạn")
const NULLABLE_COUNTRY_CODES = {
  type: 'array',
  items: { type: 'string', example: 'VN' },
  nullable: true,
  description: 'Mã ISO 2 chữ của quốc tịch được nhận; null = học bổng không ghi',
};
const NULLABLE_INTEGER = { type: 'integer', nullable: true };
```

Trong `ScholarshipDetail.properties`, thêm sau `min_ielts: NULLABLE_NUMBER,`:

```js
      eligible_nationalities: NULLABLE_COUNTRY_CODES,
      max_age: { ...NULLABLE_INTEGER, minimum: 10, maximum: 100, description: 'Tuổi tối đa; null = không ghi' },
```

Trong `Profile.properties`, thêm sau `target_intake: NULLABLE_STRING,`:

```js
      nationality: { type: 'string', nullable: true, example: 'VN' },
      birth_year: NULLABLE_INTEGER,
```

Trong `ProfileUpdate.properties`, thêm sau `target_intake: STRING,`:

```js
      nationality: { type: 'string', nullable: true, description: 'Mã ISO 2 chữ; null để xóa', example: 'VN' },
      birth_year: { type: 'integer', nullable: true, description: '1940 tới năm nay; null để xóa' },
```

- [ ] **Bước 2: Kiểm đặc tả dựng được**

```bash
cd backend && node --import ./register.js --input-type=module -e "const { swaggerSpec } = await import('~/docs/swagger/index.js'); const p = swaggerSpec.paths['/api/scholarships/{id}/eligibility']; console.log(Object.keys(p.get.responses), p.get.responses[200].content['application/json'].schema.properties.data.properties.checks.items.properties.criterion.enum)"
```

Kỳ vọng: `[ '200', '400', '401', '404' ] [ 'degree', 'gpa', 'ielts', 'nationality', 'maxAge' ]`.

```bash
cd backend && node --import ./register.js --input-type=module -e "const { swaggerSpec } = await import('~/docs/swagger/index.js'); console.log(Object.keys(swaggerSpec.schemas.ScholarshipDetail.properties).filter(k => ['eligible_nationalities', 'max_age'].includes(k)), Object.keys(swaggerSpec.schemas.ProfileUpdate.properties).slice(-2))"
```

Kỳ vọng: `[ 'eligible_nationalities', 'max_age' ] [ 'nationality', 'birth_year' ]` (schema nằm ở `schemas` gốc như các schema cũ, xem `docs/pendingWork.md`).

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
- Quốc tịch / tuổi tối đa của học bổng (`eligible_nationalities`, `max_age`) chỉ do admin nhập qua `POST` / `PATCH /api/admin/scholarships`; bộ kéo học bổng không điền, nên để trống là "Chưa rõ". `PUT /api/profile` nhận `nationality: null`, `birth_year: null` để xóa giá trị.
- Thay đổi có chủ ý của phần này: C26–C28 trong `docs/intentionalChanges.md`.
````

Trong bảng "Endpoint Status", thêm dòng sau `| GET | /api/scholarships/:id | …`:

```markdown
| GET | /api/scholarships/:id/eligibility | ✅ Implemented (AI gợi ý Phần 2) | Auth. Xét bậc học, GPA, IELTS, quốc tịch, tuổi: pass / fail / unknown |
```

- [ ] **Bước 4: Commit**

```bash
git add backend/src/docs/swagger/scholarships.paths.js backend/src/docs/swagger/schemas.js docs/api.md
git commit -m "docs: đặc tả GET /scholarships/:id/eligibility (swagger + api.md)"
```

---

### Task 9: Test integration trên Supabase local

**Files:**
- Create: `backend/tests/integration/eligibility.test.js`

Test contract dùng model giả nên không bắt được tên cột sai hay lỗi ghi mảng `TEXT[]`; test này chạy model thật trên Supabase local (`docs/lab.md`). Thiếu biến môi trường thì `helpers/app.js` tự bỏ qua.

- [ ] **Bước 1: Viết test**

`backend/tests/integration/eligibility.test.js`:

```js
// Đặc tả xét điều kiện trên DB thật: model đọc đúng tên cột (profiles, scholarships), học bổng đã tắt → 404.
import { after, before, describe, it } from 'node:test';
import assert from 'node:assert/strict';

import {
  closeDb,
  createClient,
  createScholarship,
  registerAdmin,
  registerUser,
  startServer,
  stopServer,
} from './helpers/app.js';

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

  it('admin nhập quốc tịch / tuổi tối đa qua API, xét điều kiện đọc lại được; người dùng xóa quốc tịch thì về Chưa rõ', async () => {
    const admin = await registerAdmin('eligibilityAdmin');
    const created = await admin.client.request('POST', '/api/admin/scholarships', {
      body: {
        title: `Điều kiện ${Date.now()}`, provider: 'X', country: 'Japan', degree: 'Master',
        eligible_nationalities: ['vn', 'la'], max_age: 20,
      },
    });
    assert.equal(created.status, 201, JSON.stringify(created.json));
    assert.deepEqual(created.json.data.eligible_nationalities, ['VN', 'LA']);
    await user.client.request('PUT', '/api/profile', { body: { nationality: 'VN', birth_year: 2000 } });

    const url = `/api/scholarships/${created.json.data.id}/eligibility`;
    const before = await user.client.request('GET', url);
    const checkOf = (res, criterion) => res.json.data.checks.find(check => check.criterion === criterion);
    assert.equal(checkOf(before, 'nationality').status, 'pass');
    assert.equal(checkOf(before, 'maxAge').status, 'fail');

    const cleared = await user.client.request('PUT', '/api/profile', { body: { nationality: null } });
    assert.equal(cleared.status, 200, JSON.stringify(cleared.json));
    const after = await user.client.request('GET', url);
    assert.deepEqual(checkOf(after, 'nationality'), { criterion: 'nationality', status: 'unknown', need: 'VN, LA', have: null });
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

Kỳ vọng: `fail 0`, có 4 test mới của `GET /api/scholarships/:id/eligibility` (gồm ca admin nhập quốc tịch / tuổi qua API thật và người dùng xóa quốc tịch). Chạy sau Task 6, 7. Máy không có Docker / Supabase local thì job CI "Integration (Supabase local)" chạy thay; ghi vào mô tả PR là chưa chạy tại máy.

- [ ] **Bước 3: Commit**

```bash
git add backend/tests/integration/eligibility.test.js
git commit -m "test: xét điều kiện trên Supabase local (đúng cột, học bổng tắt trả 404)"
```

---

### Task 10: FE — hàm gọi API và đường dẫn đăng nhập dùng chung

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

### Task 11: FE — hằng số và helper của khối điều kiện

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

### Task 12: FE — hook, component, gắn vào trang chi tiết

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

### Task 13: FE — form admin nhập quốc tịch được nhận và tuổi tối đa

**Files:**
- Modify: `frontend/src/pages/admin/scholarships/constants/emptyForm.js`, `constants/formOptions.js`, `constants/index.js`
- Create: `frontend/src/pages/admin/scholarships/helpers/parseCountryCodes.js`, `parseCountryCodes.test.js`
- Modify: `frontend/src/pages/admin/scholarships/helpers/toScholarshipForm.js` (+ test), `toScholarshipPayload.js` (+ test), `helpers/index.js`
- Modify: `frontend/src/pages/admin/scholarships/components/scholarshipFormFields/index.jsx`

Form sửa đã tải bản đầy đủ qua `useScholarshipDetail` (`GET /scholarships/:id`), nên hiện lại được giá trị cũ. Ô quốc tịch là ô chữ "VN, LA, KH" (mã ISO 2 chữ, `pattern` của trình duyệt chặn mã sai trước khi gửi); để trống = "Chưa rõ". Trạng thái tải / lỗi / thử lại của hộp thoại sửa có sẵn ở `editScholarshipModal`.

- [ ] **Bước 1: Viết test**

`frontend/src/pages/admin/scholarships/helpers/parseCountryCodes.test.js`:

```js
import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { parseCountryCodes } from './parseCountryCodes.js';

describe('parseCountryCodes', () => {
  it('tách theo dấu phẩy, bỏ khoảng trắng, đổi chữ hoa, bỏ trùng', () => {
    assert.deepEqual(parseCountryCodes(' vn, la ,KH,VN'), ['VN', 'LA', 'KH']);
  });

  it('ô trống hoặc chỉ có dấu phẩy thì mảng rỗng', () => {
    assert.deepEqual(parseCountryCodes(''), []);
    assert.deepEqual(parseCountryCodes(' , '), []);
    assert.deepEqual(parseCountryCodes(undefined), []);
  });
});
```

`frontend/src/pages/admin/scholarships/helpers/toScholarshipForm.test.js`: trong test `'thêm mới thì mọi ô trống'` đổi `assert.equal(Object.keys(form).length, 10);` thành:

```js
    assert.equal(Object.keys(form).length, 12);
    assert.equal(form.eligible_nationalities, '');
```

và thêm test cuối `describe`:

```js
  it('sửa: danh sách quốc tịch thành chữ "VN, LA", tuổi tối đa giữ số; null thì ô trống', () => {
    const filled = toScholarshipForm({ id: 1, eligible_nationalities: ['VN', 'LA'], max_age: 35 });
    assert.equal(filled.eligible_nationalities, 'VN, LA');
    assert.equal(filled.max_age, 35);
    const empty = toScholarshipForm({ id: 1, eligible_nationalities: null, max_age: null });
    assert.equal(empty.eligible_nationalities, '');
    assert.equal(empty.max_age, '');
  });
```

`frontend/src/pages/admin/scholarships/helpers/toScholarshipPayload.test.js`: thêm trước test `'sửa: xóa số tiền / hạn nộp gửi null…'`:

```js
  it('quốc tịch gửi mảng mã chữ hoa, tuổi tối đa gửi số; thêm mới bỏ ô trống', () => {
    const payload = toScholarshipPayload({ title: 'A', eligible_nationalities: 'vn, la', max_age: '35' });
    assert.deepEqual(payload, { title: 'A', eligible_nationalities: ['VN', 'LA'], max_age: 35 });
    assert.deepEqual(toScholarshipPayload({ title: 'A', eligible_nationalities: '', max_age: '' }), { title: 'A' });
  });

  it('sửa: xóa quốc tịch gửi [] (server lưu NULL), xóa tuổi tối đa gửi null', () => {
    const initial = { title: 'A', eligible_nationalities: 'VN', max_age: 35 };
    const payload = toScholarshipPayload({ ...initial, eligible_nationalities: '', max_age: '' }, { id: 7, initial });
    assert.deepEqual(payload, { id: 7, eligible_nationalities: [], max_age: null });
  });
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd frontend && npm test 2>&1 | grep -E "^ℹ (tests|fail)"`
Kỳ vọng: hỏng ở `parseCountryCodes` (không tìm thấy module), `toScholarshipForm` (10 ≠ 12), `toScholarshipPayload` (gửi chuỗi `'vn, la'`, `'35'`).

- [ ] **Bước 3: Hằng số**

`constants/emptyForm.js`, thêm dòng cuối object:

```js
  eligible_nationalities: '', max_age: '',
```

`constants/formOptions.js`, thêm trước `export const DEGREE_OPTIONS`:

```js
// Yêu cầu xét điều kiện (admin.validation): tuổi tối đa 10–100; quốc tịch là mã ISO 2 chữ cách nhau dấu phẩy
export const MAX_AGE_RANGE = { min: 10, max: 100 };
export const NATIONALITY_INPUT_PATTERN = '\\s*[A-Za-z]{2}(\\s*,\\s*[A-Za-z]{2})*\\s*';
```

`constants/index.js`, đổi dòng `formOptions` thành:

```js
export { COVERAGE_OPTIONS, DEGREE_OPTIONS, MAX_AGE_RANGE, MAX_LONG_TEXT, NATIONALITY_INPUT_PATTERN } from './formOptions';
```

- [ ] **Bước 4: Helper**

`helpers/parseCountryCodes.js`:

```js
// "vn, la ,KH" → ['VN', 'LA', 'KH'], bỏ trùng; ô trống → [] (server lưu NULL = chưa rõ quốc tịch)
export function parseCountryCodes(text) {
  const parts = String(text ?? '').split(',');
  const codes = parts.map((part) => part.trim().toUpperCase()).filter(Boolean);
  return [...new Set(codes)];
}
```

`helpers/index.js`, thêm `export { parseCountryCodes } from './parseCountryCodes';`.

`helpers/toScholarshipForm.js`, thêm sau dòng `requirements: …`:

```js
    // Cột mảng mã quốc gia → ô chữ "VN, LA"; null (chưa rõ) → ô trống
    eligible_nationalities: (scholarship.eligible_nationalities ?? []).join(', '),
    max_age: scholarship.max_age ?? '',
```

`helpers/toScholarshipPayload.js` (cả file sau khi sửa):

```js
import { parseCountryCodes } from './parseCountryCodes';

// Bắt buộc ở server: để trống thì không gửi thay vì ghi chuỗi rỗng
const REQUIRED_FIELDS = ['title', 'provider', 'country', 'degree'];
// Cột số / ngày: xóa giá trị phải gửi null
const NULLABLE_FIELDS = ['amount', 'deadline', 'max_age'];
const NUMBER_FIELDS = ['amount', 'max_age'];

function toApiValue(key, value) {
  // Ô trống gửi [] để server lưu NULL (chưa rõ quốc tịch)
  if (key === 'eligible_nationalities') return parseCountryCodes(value);
  if (value === '') return NULLABLE_FIELDS.includes(key) ? null : '';
  return NUMBER_FIELDS.includes(key) ? Number(value) : value;
}

function isSent(key, value, initial) {
  if (!initial) return value !== '';
  if (value === '' && REQUIRED_FIELDS.includes(key)) return false;
  return String(value) !== String(initial[key] ?? '');
}

// Thêm mới gửi mọi ô đã điền. Sửa chỉ gửi trường đã đổi: trường admin không đụng tới giữ nguyên trong DB
export function toScholarshipPayload(form, { id, initial } = {}) {
  const changed = Object.entries(form).filter(([key, value]) => isSent(key, value, initial));
  const payload = Object.fromEntries(changed.map(([key, value]) => [key, toApiValue(key, value)]));
  return id ? { id, ...payload } : payload;
}
```

- [ ] **Bước 5: Ô nhập**

`components/scholarshipFormFields/index.jsx`: đổi dòng import constants thành

```jsx
import { DEGREE_OPTIONS, MAX_AGE_RANGE, MAX_LONG_TEXT, NATIONALITY_INPUT_PATTERN } from '~/pages/admin/scholarships/constants';
```

và thêm trước `<FormField label="Mô tả" className={WIDE}>`:

```jsx
      {/* Bộ kéo học bổng không điền hai ô này: để trống thì trang chi tiết hiện "Chưa rõ" */}
      <FormField label="Quốc tịch được nhận">
        <input
          {...bind('eligible_nationalities')}
          pattern={NATIONALITY_INPUT_PATTERN}
          title="Mã quốc gia 2 chữ, cách nhau dấu phẩy, ví dụ VN, LA"
          className="input"
          placeholder="VN, LA, KH (trống = chưa rõ)"
        />
      </FormField>
      <FormField label="Tuổi tối đa">
        <input
          type="number"
          min={MAX_AGE_RANGE.min}
          max={MAX_AGE_RANGE.max}
          step="1"
          {...bind('max_age')}
          className="input"
          placeholder="35 (trống = chưa rõ)"
        />
      </FormField>
```

- [ ] **Bước 6: Chạy lại, kỳ vọng PASS**

Run: `cd frontend && npm test 2>&1 | grep -E "^ℹ (tests|fail)" && npx eslint src/pages/admin/scholarships`
Kỳ vọng: `tests 149`, `fail 0`; eslint không lỗi.

- [ ] **Bước 7: Commit**

```bash
git add frontend/src/pages/admin/scholarships/constants/emptyForm.js frontend/src/pages/admin/scholarships/constants/formOptions.js frontend/src/pages/admin/scholarships/constants/index.js frontend/src/pages/admin/scholarships/helpers/parseCountryCodes.js frontend/src/pages/admin/scholarships/helpers/parseCountryCodes.test.js frontend/src/pages/admin/scholarships/helpers/toScholarshipForm.js frontend/src/pages/admin/scholarships/helpers/toScholarshipForm.test.js frontend/src/pages/admin/scholarships/helpers/toScholarshipPayload.js frontend/src/pages/admin/scholarships/helpers/toScholarshipPayload.test.js frontend/src/pages/admin/scholarships/helpers/index.js frontend/src/pages/admin/scholarships/components/scholarshipFormFields/index.jsx
git commit -m "feat: form admin nhập quốc tịch được nhận và tuổi tối đa"
```

---

### Task 14: FE — ô quốc tịch và năm sinh trong hồ sơ

**Files:**
- Create: `frontend/src/pages/profile/constants/nationalityOptions.js`, `constants/eligibilityFields.js`
- Modify: `frontend/src/pages/profile/constants/futureSignalFields.js`, `constants/index.js`
- Create: `frontend/src/pages/profile/helpers/validateBirthYear.js`, `toProfilePayload.js` (+ test mỗi file)
- Modify: `frontend/src/pages/profile/helpers/index.js`
- Modify: `frontend/src/pages/profile/components/profileForm/index.jsx`

Hiện tại "Quốc tịch", "Năm sinh" chỉ là ô **khóa** "Sắp ra mắt" (`FUTURE_SIGNAL_FIELDS`), người dùng không nhập được, nên tiêu chí quốc tịch / tuổi luôn "Chưa rõ" từ phía hồ sơ. Task này biến chúng thành ô thật, dùng lại vòng render sẵn có của `profileForm` (select / input number).

**Độ hoàn thiện hồ sơ:** không đổi. FE `calculateCompletionScore` chỉ đếm `PROFILE_SIGNAL_FIELDS` (7 trường + tài liệu), BE `RECOMMEND_CORE_PROFILE_FIELDS` / `SUPPORTING` không có hai trường này. Hai ô mới nằm ở danh sách riêng `ELIGIBILITY_FIELDS` nên % giữ nguyên (đã xem bản demo: vẫn 63% với `DEMO_PROFILE`). Trạng thái tải / lỗi / có dữ liệu của trang hồ sơ có sẵn (`profileSkeleton`, trang `dashboard`); lỗi nhập hiện dưới ô như GPA.

- [ ] **Bước 1: Viết test**

`frontend/src/pages/profile/helpers/validateBirthYear.test.js`:

```js
import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { validateBirthYear } from './validateBirthYear.js';

describe('validateBirthYear', () => {
  it('bỏ trống là hợp lệ', () => {
    assert.equal(validateBirthYear('', 2026), '');
    assert.equal(validateBirthYear(null, 2026), '');
    assert.equal(validateBirthYear(undefined, 2026), '');
  });

  it('năm nguyên từ 1940 tới năm nay là hợp lệ, kể cả chuỗi số và hai đầu mút', () => {
    assert.equal(validateBirthYear('2002', 2026), '');
    assert.equal(validateBirthYear(1940, 2026), '');
    assert.equal(validateBirthYear(2026, 2026), '');
  });

  it('ngoài khoảng, số lẻ hoặc không phải số thì báo lỗi kèm khoảng hợp lệ', () => {
    for (const bad of [1939, 2027, '2002.5', 'abc']) {
      assert.equal(validateBirthYear(bad, 2026), 'Năm sinh từ 1940 đến 2026', String(bad));
    }
  });
});
```

`frontend/src/pages/profile/helpers/toProfilePayload.test.js`:

```js
import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { toProfilePayload } from './toProfilePayload.js';

describe('toProfilePayload', () => {
  it('xóa quốc tịch / năm sinh thì gửi null', () => {
    assert.deepEqual(toProfilePayload({ nationality: '', birth_year: '' }), { nationality: null, birth_year: null });
  });

  it('giá trị đã chọn và trường khác giữ nguyên', () => {
    const form = { nationality: 'VN', birth_year: '2002', bio: '' };
    assert.deepEqual(toProfilePayload(form), form);
  });
});
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd frontend && npm test 2>&1 | grep -E "^ℹ (tests|fail)"`
Kỳ vọng: 2 file test hỏng vì không tìm thấy `./validateBirthYear.js`, `./toProfilePayload.js`.

- [ ] **Bước 3: Hằng số**

`frontend/src/pages/profile/constants/nationalityOptions.js`:

```js
// Quốc tịch chọn được trong hồ sơ: value là mã ISO 2 chữ (cột profiles.nationality, so với eligible_nationalities của học bổng).
// Thiếu nước nào thì thêm dòng { value: mã ISO, label }
export const NATIONALITY_OPTIONS = [
  { value: 'VN', label: 'Việt Nam' },
  { value: 'LA', label: 'Lào' },
  { value: 'KH', label: 'Campuchia' },
  { value: 'TH', label: 'Thái Lan' },
  { value: 'MM', label: 'Myanmar' },
  { value: 'MY', label: 'Malaysia' },
  { value: 'SG', label: 'Singapore' },
  { value: 'ID', label: 'Indonesia' },
  { value: 'PH', label: 'Philippines' },
  { value: 'BN', label: 'Brunei' },
  { value: 'TL', label: 'Đông Timor' },
  { value: 'CN', label: 'Trung Quốc' },
  { value: 'TW', label: 'Đài Loan' },
  { value: 'JP', label: 'Nhật Bản' },
  { value: 'KR', label: 'Hàn Quốc' },
  { value: 'MN', label: 'Mông Cổ' },
  { value: 'IN', label: 'Ấn Độ' },
  { value: 'BD', label: 'Bangladesh' },
  { value: 'NP', label: 'Nepal' },
  { value: 'LK', label: 'Sri Lanka' },
  { value: 'PK', label: 'Pakistan' },
  { value: 'US', label: 'Hoa Kỳ' },
  { value: 'GB', label: 'Vương quốc Anh' },
  { value: 'AU', label: 'Úc' },
  { value: 'CA', label: 'Canada' },
  { value: 'FR', label: 'Pháp' },
  { value: 'DE', label: 'Đức' },
];
```

`frontend/src/pages/profile/constants/eligibilityFields.js`:

```js
import { NATIONALITY_OPTIONS } from './nationalityOptions';

// Năm sinh nhỏ nhất server nhận (PROFILE_BIRTH_YEAR_MIN ở backend/src/constants/profile.js)
export const BIRTH_YEAR_MIN = 1940;

// Hai trường dùng để xét điều kiện học bổng (quốc tịch, tuổi tối đa). Không tính vào % hoàn thiện:
// calculateCompletionScore chỉ đếm PROFILE_SIGNAL_FIELDS, giữ đúng thang điểm hiện có
export const ELIGIBILITY_FIELDS = [
  { key: 'nationality', label: 'Quốc tịch', type: 'select', placeholder: 'Chọn quốc tịch', options: NATIONALITY_OPTIONS, colSpan: 1 },
  { key: 'birth_year', label: 'Năm sinh', type: 'number', placeholder: '2002', step: '1', min: String(BIRTH_YEAR_MIN), colSpan: 1 },
];

// Xóa ô thì gửi null (server ghi NULL = "Chưa rõ"); gửi chuỗi rỗng thì server trả 400
export const CLEARABLE_FIELDS = ['nationality', 'birth_year'];
```

`frontend/src/pages/profile/constants/futureSignalFields.js` (cả file, bỏ 2 ô đã thành thật):

```js
// Slot cấu hình trường tương lai (OCP Extension Slots). Quốc tịch, năm sinh đã thành ô nhập thật (eligibilityFields.js)
export const FUTURE_SIGNAL_FIELDS = [
  { key: 'experience', label: 'Kinh nghiệm làm việc', type: 'text', placeholder: 'VD: 2 năm làm việc...', isFuture: true, colSpan: 1 },
  { key: 'certifications', label: 'Chứng chỉ khác', type: 'text', placeholder: 'VD: SAT 1450, GRE...', isFuture: true, colSpan: 1 },
];
```

Thêm vào cuối `frontend/src/pages/profile/constants/index.js`:

```js
export { BIRTH_YEAR_MIN, CLEARABLE_FIELDS, ELIGIBILITY_FIELDS } from './eligibilityFields';
export { NATIONALITY_OPTIONS } from './nationalityOptions';
```

- [ ] **Bước 4: Helper**

`frontend/src/pages/profile/helpers/validateBirthYear.js`:

```js
import { BIRTH_YEAR_MIN } from '../constants';

// Năm sinh: bỏ trống hợp lệ (không bắt buộc); có thì là số nguyên từ BIRTH_YEAR_MIN tới năm nay
export function validateBirthYear(value, currentYear) {
  if (value === undefined || value === null || value === '') return '';
  const year = Number(value);
  const inRange = Number.isInteger(year) && year >= BIRTH_YEAR_MIN && year <= currentYear;
  return inRange ? '' : `Năm sinh từ ${BIRTH_YEAR_MIN} đến ${currentYear}`;
}
```

`frontend/src/pages/profile/helpers/toProfilePayload.js`:

```js
import { CLEARABLE_FIELDS } from '../constants';

// Dữ liệu gửi PUT /profile: ô quốc tịch / năm sinh bị xóa gửi null thay vì chuỗi rỗng
export function toProfilePayload(form) {
  const entries = Object.entries(form).map(([key, value]) => {
    const cleared = value === '' && CLEARABLE_FIELDS.includes(key);
    return [key, cleared ? null : value];
  });
  return Object.fromEntries(entries);
}
```

Thêm vào cuối `frontend/src/pages/profile/helpers/index.js`:

```js
export { validateBirthYear } from './validateBirthYear';
export { toProfilePayload } from './toProfilePayload';
```

- [ ] **Bước 5: Form hồ sơ** — `frontend/src/pages/profile/components/profileForm/index.jsx`:

1. Đổi 2 dòng import:

```jsx
import { PROFILE_SIGNAL_FIELDS, ELIGIBILITY_FIELDS, FUTURE_SIGNAL_FIELDS, FAST_FILL_SLOT } from '~/pages/profile/constants';
import { validateGPA, validateBirthYear, calculateCompletionScore, toProfilePayload } from '~/pages/profile/helpers';
```

2. Thêm sau hằng `controlClass`:

```jsx
// Ô nhập thật: 7 trường tín hiệu (tính % hoàn thiện) + quốc tịch, năm sinh (xét điều kiện học bổng)
const FORM_FIELDS = [...PROFILE_SIGNAL_FIELDS, ...ELIGIBILITY_FIELDS];
```

3. Trong `handleSubmit`, thêm sau khối kiểm GPA (sau dấu `}` đóng `if (gpaVal …)`):

```jsx
    const birthYearErr = validateBirthYear(form.birth_year, new Date().getFullYear());
    if (birthYearErr) newErrors.birth_year = birthYearErr;
```

4. Đổi `updateProfile.mutate(form);` thành `updateProfile.mutate(toProfilePayload(form));`.

5. Đổi `{PROFILE_SIGNAL_FIELDS.map((field) => {` thành `{FORM_FIELDS.map((field) => {`.

Sau khi sửa file còn 180 / 200 dòng. Chọn "Chọn quốc tịch" (giá trị rỗng) hoặc xóa năm sinh thì gửi `null` (Task 7 cho phép), tiêu chí về "Chưa rõ". `useUpdateProfile` đã làm mới `['eligibility']` (Task 12).

- [ ] **Bước 6: Chạy lại, kỳ vọng PASS**

Run: `cd frontend && npm test 2>&1 | grep -E "^ℹ (tests|fail)" && npm run lint && npm run build 2>&1 | tail -1`
Kỳ vọng: `tests 154`, `fail 0`; lint không lỗi; `✓ built`.

Xem bằng mắt (bản demo, Task 15 Bước 3): tab "Hồ sơ" ở `/dashboard` có ô "Quốc tịch" (select 27 nước + dòng trống) và "Năm sinh" mở được, không còn nhãn "Sắp ra mắt" ở hai ô này; 360px không cuộn ngang.

- [ ] **Bước 7: Commit**

```bash
git add frontend/src/pages/profile/constants/nationalityOptions.js frontend/src/pages/profile/constants/eligibilityFields.js frontend/src/pages/profile/constants/futureSignalFields.js frontend/src/pages/profile/constants/index.js frontend/src/pages/profile/helpers/validateBirthYear.js frontend/src/pages/profile/helpers/validateBirthYear.test.js frontend/src/pages/profile/helpers/toProfilePayload.js frontend/src/pages/profile/helpers/toProfilePayload.test.js frontend/src/pages/profile/helpers/index.js frontend/src/pages/profile/components/profileForm/index.jsx
git commit -m "feat: hồ sơ nhập quốc tịch và năm sinh để xét điều kiện học bổng"
```

---

### Task 15: FE — dữ liệu demo (GitHub Pages)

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
- `…/dashboard`, tab "Hồ sơ": ô "Quốc tịch" (select) và "Năm sinh" mở được, hai ô này không còn nhãn "Sắp ra mắt", "Độ hoàn thiện cho AI Recommend" vẫn 63%.
- Thu cửa sổ về 360 / 768 / 1024 / 1280px: không cuộn ngang (`document.documentElement.scrollWidth === clientWidth`), nhãn trạng thái cỡ chữ 12px (không phình to).

- [ ] **Bước 4: Commit**

```bash
git add frontend/src/utils/demo/demoData.js frontend/src/utils/demo/demoAdapter.js
git commit -m "feat: dữ liệu demo xét điều kiện, sửa bản demo tự đăng xuất (thiếu /auth/me)"
```

---

### Task 16: `docs/intentionalChanges.md` (đưa danh sách thay đổi có chủ ý vào `dev`) và `docs/database.md`

**Files:**
- Create: `docs/intentionalChanges.md`
- Modify: `docs/database.md` (bảng `profiles`, `scholarships`)

**Nguồn và giới hạn khi chép:** chỉ chép **một** file `/Users/hosynguyen/sgVerify/head/docs/verify/evidence/intentionalChanges.md` (nhánh `verify/post-refactor`, chưa push). Repo công khai và nhánh đó còn chi tiết lỗ hổng chưa vá, nên **không** đưa file nào khác từ `docs/verify/`; trong file mới bỏ mọi tham chiếu tới báo cáo kiểm định (`07-viec-con-lai.md`, `evidence/`, mã phát hiện `R##`, `G#`, "Task 4", `BASE`, "Đợt 2", "K3"), không chép giá trị bí mật (file gốc không có). Các dòng đã đổi so với bản gốc:

| Dòng gốc | Đổi thành | Lý do |
|---|---|---|
| Tiêu đề "Thay đổi hành vi có chủ ý (mọi khác biệt ngoài bảng này là hồi quy cho tới khi chứng minh ngược lại)" | Tiêu đề ngắn + đoạn mở đầu nói cách dùng và cách thêm mã | Bỏ ngữ cảnh đợt kiểm định |
| C15 "… (ghi chú Đợt 2 — kiểm xem có chấp nhận được không)" | "id sai dạng UUID ở đường dẫn trả 400 thay vì 404" | Bỏ ghi chú nội bộ của đợt kiểm định |
| C17 "R14 giữ nguyên: access token còn tới 15 phút (không đổi so với BASE)" | "Thời hạn access token giữ 15 phút (không đổi)" | Mã R14 trỏ tới một điểm yếu đã chấp nhận, chưa vá: không nêu |
| Tiêu đề mục "Có chủ ý từ #73, fix/preProd và sau kiểm định — NHÓM ĐÃ XÁC NHẬN 2026-11-30 (K3)" + câu về "các ca Task 4" | Gộp C01–C25 vào một bảng, cột "Commit" để trống cho C01–C17; câu cuối "C18–C25 xác nhận ngày 2026-11-30" | Bỏ tham chiếu báo cáo kiểm định |
| C21 "… `type` không có trong bảng loại (kể cả `constructor`, `__proto__`, `toString`) bị 400 thay vì có thể làm sập tiến trình …" | "… `type` không có trong bảng loại bị 400 …" | Không mô tả cách khai thác (bản production có thể chưa triển khai bản vá) |
| C23 "… Riêng thông điệp sai của `isFeatured` / `isActive` khi gửi sai kiểu KHÔNG nằm trong C23: vẫn là lỗi P3, sửa sau (`07-viec-con-lai.md` dòng C10)" | Bỏ câu này | Lỗi còn mở + trỏ tới báo cáo chưa push |
| C24 "G1: gợi ý đọc `summary` …" | Bỏ tiền tố "G1:" | Mã nội bộ của đợt kiểm định |

Các dòng còn lại giữ nguyên ý (chỉ thêm dấu cách quanh `/`, `≤`). Hash commit C18–C25 (`5ec639e`, `341f6ae`, `e296c97`, `91fefb1`, `8f63b6d`) đều đã có trên `upstream/dev`.

- [ ] **Bước 1: Tạo `docs/intentionalChanges.md`** với nội dung:

```markdown
# Thay đổi hành vi có chủ ý

Danh sách thay đổi hành vi (API, dữ liệu, giao diện) mà nhóm đã xác nhận là cố ý. Khi so hành vi trước và sau một đợt refactor hay một tính năng, khác biệt nằm trong bảng này không tính là hồi quy; khác biệt ngoài bảng thì coi là hồi quy cho tới khi chứng minh ngược lại.

**Cách thêm:** mỗi PR đổi hành vi thêm một dòng ở cuối bảng, mã đánh số tiếp (không dùng lại mã cũ), cột "Commit" ghi hash commit gây ra thay đổi. Mô tả API chi tiết vẫn nằm ở `docs/api.md`.

| Mã | Thay đổi | Commit |
|---|---|---|
| C01 | Chat và gợi ý không gọi LLM; gợi ý không còn trường `ai_reason` do LLM viết | |
| C02 | Chat giới hạn số và độ dài tin nhắn | |
| C03 | Tìm kiếm có dấu phẩy / ngoặc không còn 500 | |
| C04 | Lọc `min_gpa` / `min_ielts` giữ học bổng không yêu cầu | |
| C05 | Upload kiểm byte đầu, lưu MIME theo nội dung; bucket private, `file_url` là link ký; xóa tài liệu xóa file | |
| C06 | Học bổng admin sửa / ẩn không bị bộ kéo ghi đè; khóa chống trùng mới | |
| C07 | Email chữ thường; rate limit tách theo route, đăng nhập theo IP + email | |
| C08 | checklist ≤ 50 mục / ≤ 300 ký tự, `documents_used` ≤ 20 và của chính mình, note ≤ 2000, JSON ≤ 1 MB (413), không tạo đơn cho học bổng tắt | |
| C09 | `/api/health` ping DB (503 khi mất DB), body bọc theo `res.success` | |
| C10 | Hồ sơ nhận GPA thang 4 / 5 / 10, lưu quy về 4 | |
| C11 | Admin: `?status` có tác dụng, thống kê 7 trạng thái, thiếu country / degree → 400, PATCH rỗng → 400 | |
| C12 | Admin học bổng nhận amount số, deadline YYYY-MM-DD, language, coverage, summary, requirements | |
| C13 | Gợi ý chặn theo bậc học (chỉ khi nguồn tin cậy), quốc tịch, tuổi | |
| C14 | Hạn nộp ISO có múi giờ tính theo ngày Asia/Ho_Chi_Minh | |
| C15 | id sai dạng UUID ở đường dẫn trả 400 thay vì 404 | |
| C16 | FE: xóa cache khi đổi người dùng; chặn open redirect; ErrorBoundary tự hết lỗi khi đổi trang | |
| C17 | Thời hạn access token giữ 15 phút (không đổi) | |
| C18 | Gợi ý đọc `min_gpa` / `min_ielts` qua `::float8` (số thật thay vì chuỗi `"0.00"`): giá trị 0 không còn tính là yêu cầu, lý do hiện "3" thay vì "3.00" | 5ec639e |
| C19 | Gemini bị hủy do quá giờ đặt tên `AiTimeoutError`; `resolveError` trả 504 `AI_TIMEOUT` thay vì 500 | 5ec639e |
| C20 | `POST /auth/forgotPassword` thêm `forgotPasswordIpLimiter`: 20 lần / giờ / IP ở production (dev 1000 / phút), đứng trước limiter theo email | 341f6ae |
| C21 | Upload tài liệu: `type` không có trong bảng loại bị 400; multipart (tài liệu và CV) tối đa 5 field, 1024 byte mỗi field, tên field 100, 6 phần; vượt thì 400 `UPLOAD_LIMIT_EXCEEDED` | 341f6ae |
| C22 | Migration 015 chỉ đổi chữ thường email không trùng (không kể hoa / thường) với tài khoản khác, nhóm trùng giữ nguyên; `migrate.js` giữ khóa advisory theo transaction (chờ tối đa 5 phút) và in `RAISE WARNING` | 341f6ae |
| C23 | Nâng zod 3 → 4: văn bản mặc định trong `errors[].message` đổi (vd. "Required" → "Invalid input: expected string, received undefined"); status, `error`, `field` giữ nguyên; FE không đọc trường này | e296c97 |
| C24 | Gợi ý đọc `summary` thay `description` khi chấm semantic (điểm mẫu 0.4167 → 0.7997); làm mốc so sánh cho AI gợi ý (`docs/plans/aiRecommend.md` mục 1) | 91fefb1 |
| C25 | Route mới `GET /api/notifications/channel` (realtime): cần đăng nhập, trả `{ topic }`; không đăng nhập 401 | 8f63b6d |

C01–C17 được nhóm xác nhận trong đợt kiểm định sau refactor; C18–C25 xác nhận ngày 2026-11-30.
```

- [ ] **Bước 2: Thêm C26–C28 của Phần 2** — lấy hash: `git log --oneline upstream/dev..HEAD` (commit Task 2 "refactor: một nơi quy đổi điểm…", Task 5 "feat: GET /scholarships/:id/eligibility…", Task 6 "feat: admin nhập quốc tịch…", Task 7 "feat: PUT /profile nhận null…"), rồi chèn 3 dòng sau vào cuối bảng (trước câu "C01–C17 được nhóm xác nhận…"), thay `<hash Task N>` bằng hash thật:

```markdown
| C26 | TOEFL iBT → IELTS theo bảng ETS (94–101 → 7.0, 79–93 → 6.5, 46–59 → 5.5…) thay bảng cũ trong `extractIeltsScore` (94 → 7.5, 79 → 7…): điểm gợi ý theo luật của người khai "TOEFL iBT …" ở `english_level` đổi theo. Thêm bảng TOEIC → IELTS (cận dưới). Một nơi quy đổi: `constants/eligibility.js`. Nhóm duyệt 2026-12-01 | <hash Task 2> |
| C27 | Route mới `GET /api/scholarships/:id/eligibility`: cần đăng nhập; 400 khi id không phải UUID; 404 khi học bổng không có / đã tắt / hết hạn | <hash Task 5> |
| C28 | Admin tạo / sửa học bổng nhận `eligible_nationalities` (mã ISO 2 chữ, chữ hoa, bỏ trùng; mảng rỗng lưu NULL = chưa rõ) và `max_age` (10–100, `null` để xóa); `PUT /api/profile` nhận `nationality: null`, `birth_year: null` để xóa giá trị | <hash Task 6>, <hash Task 7> |
```

Phần 3 thêm dòng của mình từ **C29** trở đi.

- [ ] **Bước 3: `docs/database.md`** — bảng `### 2. profiles`, thêm trước dòng `| created_at | …`:

```markdown
| current_degree | varchar(20) | NULLABLE | Bậc đang học (Bachelor, Master, PhD), migration 008 |
| major | varchar(100) | NULLABLE | Ngành đang học, migration 008 |
| nationality | char(2) | NULLABLE | Mã ISO quốc tịch (VN…), migration 008. NULL = chưa khai → xét điều kiện "Chưa rõ" |
| birth_year | smallint | NULLABLE, CHECK 1940–2100 | Năm sinh, migration 008. NULL = chưa khai |
| experience | text | NULLABLE | Kinh nghiệm, migration 008 |
| certificates | jsonb | NOT NULL, DEFAULT '[]', CHECK là mảng | `[{ "type": "ielts", "score": 7.0 }]`, migration 008 |
```

Bảng `### 4. scholarships`, thêm sau dòng `| min_ielts | …`:

```markdown
| degree_source | varchar(10) | NULLABLE | Nguồn của bậc học: `category`, `title`, `admin` (tin cậy), `body`, `ai`; migration 016 |
| eligible_nationalities | text[] | NULLABLE | Mã ISO quốc tịch được nhận, migration 008. **NULL = học bổng không ghi → "Chưa rõ"**, không phải "nhận mọi quốc tịch". Chỉ admin nhập; bộ kéo học bổng không điền |
| max_age | smallint | NULLABLE, CHECK 10–100 | Tuổi tối đa, migration 008. NULL = không ghi → "Chưa rõ". Chỉ admin nhập |
```

Và thêm ngay dưới bảng `scholarships` (trước `**Indexes:**`):

```markdown
> Ghi chú trong `backend/scripts/migrations/008_profileEligibility.sql` ("NULL = nhận mọi quốc tịch") đã cũ: từ AI gợi ý Phần 2, NULL nghĩa là chưa rõ (`eligibility.service`). Không sửa migration đã chạy; mô tả đúng là bảng trên.
```

- [ ] **Bước 4: Commit**

```bash
git add docs/intentionalChanges.md docs/database.md
git commit -m "docs: danh sách thay đổi có chủ ý trên dev (C01–C28) và cột xét điều kiện trong database.md"
```

---

### Task 17: Tài liệu: Nhật ký quy tắc, CHANGELOG, việc tồn đọng

**Files:**
- Modify: `docs/frontendRules/frontendRules.md` (đầu bảng "Nhật ký quy tắc")
- Modify: `CHANGELOG.md` (mục mới trên cùng)
- Modify: `docs/pendingWork.md` (mục 6)

- [ ] **Bước 1: Nhật ký quy tắc** — thêm 2 dòng lên **đầu** bảng (ngày đổi thành ngày làm thật nếu khác):

```markdown
| 2026-12-02 | Nhãn trạng thái ghép `cn('… text-label …', 'bg-open-bg text-open-fg')` mất cỡ chữ: tailwind-merge coi `text-label` (cỡ chữ tự đặt trong `tailwind.config.js`) và `text-open-fg` (màu) là cùng nhóm `text-*` nên giữ class sau | Không gộp bằng `cn()` một class cỡ chữ tự đặt (`text-label`, `text-ui`, `text-stat`…) với class màu `text-*` của token; ghép bằng template string hoặc đặt cỡ chữ ở thẻ cha. Kiểm bằng `twMerge(...)` khi nghi ngờ | `pages/scholarshipDetail/components/eligibilityList` |
| 2026-12-02 | Bản demo GitHub Pages tự đăng xuất ngay sau khi tải (`useSessionBootstrap` gọi `/auth/me`, `demoAdapter` không có route này); link đăng nhập kèm `?redirect=` ghép tay ở `ProtectedRoute`; ô hồ sơ xóa giá trị gửi chuỗi rỗng nên server trả 400 | Route nào hook chạy lúc khởi động gọi thì `demoAdapter` phải có; đường dẫn đăng nhập quay lại trang hiện tại dựng bằng `buildLoginPath()` (`utils/session.js`); ô có thể xóa của form gửi `null` (không gửi `''`) qua hàm dựng payload ở `helpers/` của trang | `utils/demo/demoAdapter.js`, `utils/session.js`, `components/common/ProtectedRoute.jsx`, `pages/profile/helpers/toProfilePayload.js`, `pages/admin/scholarships/helpers/toScholarshipPayload.js` |
```

- [ ] **Bước 2: CHANGELOG** — thêm ngay dưới đoạn mở đầu (trên mục `## 11/2026 — Lịch deadline mới…`):

```markdown
## 12/2026 — Xét điều kiện học bổng (AI gợi ý, Phần 2)

- API mới `GET /api/scholarships/:id/eligibility` (cần đăng nhập): xét bậc học, GPA, IELTS, quốc tịch, tuổi tối đa; mỗi tiêu chí `pass` / `fail` / `unknown`, kèm `overall`.
- Trang chi tiết học bổng có khối "Bạn có đủ điều kiện?" (Đạt / Thiếu / Chưa rõ); khách thấy nút "Đăng nhập để kiểm tra". Bản demo có dữ liệu minh họa.
- Admin nhập "Quốc tịch được nhận" và "Tuổi tối đa" của học bổng (bộ kéo học bổng không điền, để trống = chưa rõ). Hồ sơ có ô "Quốc tịch", "Năm sinh" thật (trước là "Sắp ra mắt"), xóa được giá trị.
- Một nơi quy đổi điểm: `backend/src/constants/eligibility.js` + `utils/eligibility.js` (`toGpa4`, `toIelts`); bỏ `utils/gpa.js`.
- **Thay đổi hành vi có chủ ý** (C26–C28 trong `docs/intentionalChanges.md`, file mới đưa danh sách C01–C25 vào `dev`): TOEFL iBT → IELTS theo bảng ETS (94–101 → 7.0, 79–93 → 6.5…) thay bảng cũ (94 → 7.5…), điểm gợi ý theo luật đổi theo; route mới `/eligibility`; admin / hồ sơ nhận các trường mới.
- Bản demo không còn tự đăng xuất sau khi tải.
```

- [ ] **Bước 3: Việc tồn đọng** — thêm vào cuối mục `## 6. Việc nhỏ ghi lại để khỏi quên` của `docs/pendingWork.md`:

```markdown
- Xét điều kiện (AI gợi ý Phần 2): `scholarships.eligible_nationalities`, `max_age` chỉ admin nhập tay; bộ kéo học bổng không điền nên học bổng kéo về luôn "Chưa rõ" ở hai tiêu chí này (`overall` hiếm khi là `eligible`). Muốn tự điền thì thêm bước trích xuất ở ingestion (chưa làm).
- Form admin học bổng chưa có ô `min_gpa` / `min_ielts` dù `admin.validation` đã nhận hai trường này.
- Danh sách quốc tịch trong hồ sơ (`pages/profile/constants/nationalityOptions.js`) có 27 nước; người dùng nước khác chưa chọn được.
- `extractIeltsScore` chỉ nhận "TOEFL iBT 100" / "TOEFL IBT 100": regex bắt buộc chữ `B` nên "TOEFL 100" trả `null`.
```

- [ ] **Bước 4: Commit**

```bash
git add docs/frontendRules/frontendRules.md CHANGELOG.md docs/pendingWork.md
git commit -m "docs: nhật ký quy tắc, CHANGELOG và việc tồn đọng của xét điều kiện"
```

---

### Task 18: Kiểm tra cuối và bàn giao

- [ ] **Bước 1: Cổng kiểm tra toàn bộ**

```bash
cd /Users/hosynguyen/sgEligibility/backend && npm run lint 2>&1 | grep problems && npm run test:contract 2>&1 | grep -E "^ℹ (tests|fail)" && npm run test:ingestion 2>&1 | grep -E "^ℹ (tests|fail)"
cd /Users/hosynguyen/sgEligibility/frontend && npm run lint && npm test 2>&1 | grep -E "^ℹ (tests|fail)" && npm run build 2>&1 | tail -1 && npm run build:pages 2>&1 | tail -1
cd /Users/hosynguyen/sgEligibility && node .claude/hooks/ciConventions.mjs upstream/dev
```

Kỳ vọng: BE lint `0 errors, 42 warnings` (không tăng), contract `tests 186`, `fail 0`, ingestion `fail 0`; FE lint không lỗi, `tests 154`, `fail 0`, hai bản build `✓ built`; `ciConventions` không báo vi phạm mới (`select('*')` ở `findByIdOrSlug` là dòng cũ, không tính). Sau đó chạy `/verify` và `/review-diff upstream/dev` (be-reviewer, fe-reviewer, security-reviewer) theo `docs/harness.md`, sửa phát hiện thật rồi commit.

- [ ] **Bước 2: Checklist CLAUDE.md 1.3**

```
□ Số dòng: eligibility.service 163/200, scholarship.model 143/250, scholarship.controller 30/100,
  eligibilityPanel 49 và eligibilityList 38/200, profileForm 180/200, scholarshipFormFields 70/200, useEligibility 31/150
□ FE: R1–R11 (không ternary lồng mới, TONE_CLASS là bản đồ màu duy nhất, nhãn trong constants/, không [Npx], ROUTES, helper có test, hook ở lại trang)
□ FE màn hình: khối điều kiện đủ skeleton / rỗng (hồ sơ chưa điền) / lỗi có "Thử lại" / có dữ liệu; 360/768/1024/1280px không cuộn ngang (trang chi tiết, tab Hồ sơ)
□ BE route mới: auth; dữ liệu theo req.user.id (không nhận user_id từ client); validate params; admin route có requireRole('admin') sẵn
□ BE query: chọn cột cụ thể, đọc song song Promise.all, không N+1; service mới có test
□ Không console.log, import thừa, code bị comment
```

- [ ] **Bước 3: Dừng và báo người dùng**

Báo: số commit, kết quả Bước 1, Task 9 đã chạy trên Supabase local hay chưa, các câu hỏi còn mở. **Chưa push, chưa mở PR.** Khi được yêu cầu: `git push -u origin feat/aiEligibility`, mở PR vào `dev` của upstream (`HoangAnh-ToiChoi/SchoolarsGo`), mô tả gồm "Lệch so với spec", "Thay đổi có chủ ý C26–C28 (`docs/intentionalChanges.md`)", ảnh chụp 3 trạng thái của khối, ô mới ở form admin và hồ sơ; chỉ merge khi CI xanh đủ các check bắt buộc.

---

## Câu hỏi còn mở

Các câu Q1–Q5 của bản trước đã chốt (mục "Quyết định đã chốt" ở đầu). Còn lại:

| # | Câu hỏi | Mặc định trong kế hoạch |
|---|---|---|
| M1 | Danh sách quốc tịch của form hồ sơ có 27 nước (Đông Nam Á, Đông Á, Nam Á, vài nước du học phổ biến). Có cần danh sách ISO đầy đủ (~250) không? | 27 nước, ghi vào `pendingWork.md` |
| M2 | Admin nhập quốc tịch bằng ô chữ "VN, LA" (mã ISO) thay vì chọn nhiều từ danh sách. Có cần ô chọn nhiều không? | Ô chữ + `pattern` |

---

## Tự rà kế hoạch so với thiết kế

| Yêu cầu (`aiRecommend.md` + giao việc + quyết định 2026-12-01 / 02) | Task |
|---|---|
| Bảng quy đổi `constants/eligibility.js`: GPA 10 / 5 → 4, TOEFL / TOEIC → IELTS, nơi quy đổi duy nhất (TOEFL theo ETS, TOEIC cận dưới, đã duyệt) | 1, 2 |
| `utils/eligibility.js` `toGpa4`, `toIelts` (giao diện cố định 2) | 1 |
| `eligibility.service` hàm thuần, 5 tiêu chí, pass / fail / unknown theo bảng 4.1, `RECOMMEND_TRUSTED_DEGREE_SOURCES`; NULL = `unknown` | 4 |
| `evaluate(profile, scholarship, today)` đồng bộ, `overall` theo luật cố định, `ELIGIBILITY_*_COLUMNS` | 1, 4 |
| `GET /scholarships/:id/eligibility`: auth, zod UUID, 404 | 3, 5 |
| Doc swagger cho route + cột mới | 8 |
| Test contract: mỗi tiêu chí đủ 3 trạng thái, đầu vào sai, không tìm thấy | 1–2 (quy đổi), 4 (trạng thái, hồ sơ rỗng, 404), 5 (401, 400, 404, 200), 6, 7 (giá trị sai, xóa) |
| Test trên DB thật (cột, mảng `TEXT[]`, xóa giá trị) | 9 |
| Form admin nhập `eligible_nationalities`, `max_age`: zod, ghi qua model sẵn có, swagger, FE (nhiều quốc gia, trống = chưa rõ), hiện lại khi sửa, test | 6, 8, 9, 13 |
| Form hồ sơ: ô quốc tịch (chọn từ danh sách) + năm sinh, validate, cho phép xóa, độ hoàn thiện kiểm thật (không đổi) | 7, 14 |
| Ingestion không tự điền hai cột (ghi rõ, không thêm trích xuất) | 6 (ghi chú), 17 (`pendingWork.md`) |
| Ghi chú migration 008 lệch: không sửa migration đã chạy, ghi đúng nghĩa vào `docs/database.md` | 16 |
| FE khối "Bạn có đủ điều kiện?": Đạt / Thiếu / Chưa rõ bằng `open` / `urgent` / `fg-muted`; khách "Đăng nhập để kiểm tra" | 11, 12 |
| FE service + hook TanStack Query, helpers có test, 4 trạng thái | 10, 11, 12 |
| `demoData` cho GitHub Pages | 15 |
| Đối chiếu frontendRules R1–R11, ghi Nhật ký quy tắc | 12 (Bước 6), 17, 18 |
| `docs/intentionalChanges.md` trên `dev`: C01–C25 chép có lọc + C26–C28 | 16 |
| C26–C28 cũng ghi ở CHANGELOG, `docs/api.md`, mô tả PR | 8, 17, 18 |

**Thứ tự phụ thuộc:** 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 (BE xong trước FE). FE: 10 → 11 → 12 (khối điều kiện); 13 cần 6; 14 cần 7 và 12 (làm mới `['eligibility']`); 15 cần 12 và 14 (xem demo). 16 cần hash của 2, 5, 6, 7. 17, 18 cuối cùng.

Toàn bộ code BE, FE và test trong kế hoạch được lấy nguyên từ bản đã chạy thử trên ảnh chụp `upstream/dev` (`6cae1fc`, đã chứa `cedc045`) trong thư mục nháp ngoài repo. **Chạy thử lần 1 (2026-12-01)** phần xét điều kiện; **lần 2 (2026-12-02)** thêm phần admin / hồ sơ:
- BE: `npm run test:contract` **186 test qua** (160 cũ + 26 mới: 5 quy đổi, 12 service, 4 route, 3 validation admin, 1 service admin, 1 hồ sơ), `npm run test:ingestion` 80 qua, `npm run lint` 0 lỗi / 42 cảnh báo (bằng mốc), đặc tả swagger dựng được, quét quy ước (`.claude/hooks/lib/conventions.mjs`) không có vi phạm mới. Test mới của Task 6, 7 đã kiểm hỏng trước khi sửa (3 / 1 test hỏng) và qua sau khi sửa.
- FE: `npm test` **154 test qua** (136 cũ + 18 mới), `npm run lint` 0 lỗi, `npm run build` và `npm run build:pages` qua; xem bản demo ở 360 / 768 / 1024 / 1280px không cuộn ngang (trang chi tiết: khách / đang tải / có kết quả; tab Hồ sơ: ô Quốc tịch 27 nước + Năm sinh mở được, % hoàn thiện vẫn 63%).
- Chưa chạy: `tests/integration/eligibility.test.js` trên Supabase local (máy nháp không bật Docker); khi thiếu môi trường file tự bỏ qua đúng như các test integration khác.
