# Chạy tiếp kiểm định sau refactor — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hoàn tất kiểm định sau refactor trên `HEAD_REF = 341f6ae` (`fix/preProd`, đã chứa `dev` `c6c42bc`) và ra quyết định GO / GO CÓ ĐIỀU KIỆN / NO-GO cho việc thêm feature.

**Architecture:** Dùng lại hạ tầng của lần chạy trước (`$HOME/sgVerify`: worktree `base` ở `39be71e`, worktree `head` trên nhánh `verify/post-refactor`, Supabase local `db`, `db.sh`, `baseline.sh`). Merge `341f6ae` vào `verify/post-refactor` để code sản phẩm trong `head` bằng đúng `341f6ae`, chạy lại phần bị ảnh hưởng, rồi làm các task còn lại của `docs/plans/verifyPostRefactor.md` (gọi tắt **KH gốc**) với các điểm đè ghi trong từng task dưới đây.

**Tech Stack:** Node 24 (`node:test`), Supabase CLI 3.4 + Docker, psql 16, `npx` (jscpd, knip…), Docker (gitleaks, semgrep), Playwright 1.x cài trong `tests/verify/e2e`.

Thiết kế: `docs/plans/verifyPostRefactorResume.md`.

---

## Quy ước chung cho mọi task

**Ràng buộc:** toàn bộ "Global Constraints" 1–12 của KH gốc (dòng 11–24). Nhắc lại các điều hay vi phạm:

- Không sửa file nào ngoài `tests/verify/` và `docs/verify/` trong `$V/head`. File copy vào `$V/<d>/backend/tests/verify/` để chạy không được commit.
- Không push. Không đọc `.env*` thật. Không đụng DB cloud. Khóa AI và SMTP để trống.
- `git add` chỉ đường dẫn cụ thể (`tests/verify`, `docs/verify`), không `git add -A`.
- Không có bằng chứng → ghi "Chưa xác minh".

**Tham số:**

| Tên | Giá trị |
|---|---|
| `REPO` | `/Users/hosynguyen/SchoolarsGo` |
| `V` | `$HOME/sgVerify` |
| `BASE_REF` | `39be71e` (worktree `$V/base`, không đổi) |
| `HEAD_REF` | `341f6ae` (`fix/preProd` = `dev` `c6c42bc` + 1 commit). HEAD cũ `4b29a83` có cây trùng `f1a5b8d` |
| Báo cáo audit | `$V/audit/00..04-*.md` (đã chép từ `review/fullAudit`), test audit ở `$V/<d>/backend/tests/review/` |

**Lệnh đã sửa so với KH gốc** (đọc `docs/verify/nhatKy.md` mục "Lệnh đã sửa", bắt buộc áp dụng): dùng `source $V/db.sh` rồi `vpsql` (không dùng `$PSQL`); `resetDb` cần `npm ci` ở `head/backend` trước; log bằng chứng lưu `*.log.txt` và thay đường dẫn home bằng `$HOME`; FE HEAD test bằng `npm test`.

**Mẫu brief cho agent con** (người điều phối điền `<…>`):

```
Bạn là người kiểm định, KHÔNG sửa code sản phẩm. Làm Task <n> trong
/Users/hosynguyen/SchoolarsGo/docs/plans/verifyPostRefactorResumePlan.md.
Đọc trước: mục "Quy ước chung" của file đó; KH gốc docs/plans/verifyPostRefactor.md dòng <a>–<b>;
$HOME/sgVerify/head/docs/verify/nhatKy.md. Điểm đè trong plan resume thắng KH gốc.
Làm trong $HOME/sgVerify/head (nhánh verify/post-refactor). Không push.
Cuối task: thêm 3–5 dòng "Đã xác minh / Chưa xác minh" vào nhatKy.md, commit đúng
đường dẫn tests/verify và docs/verify. Báo lại: kết luận trục, file đã viết, lệnh để
người điều phối chạy lại 2 bằng chứng chính, mọi chỗ lệch KH.
```

**preProd đổi giữa chừng:** đầu mỗi task chạy `git -C /Users/hosynguyen/SchoolarsGo fetch origin fix/preProd -q && git -C /Users/hosynguyen/SchoolarsGo rev-parse origin/fix/preProd`. Khác `341f6ae` → dừng, báo người dùng; được đồng ý thì làm lại Task 1' với SHA mới rồi chạy lại các task đã xong có đụng file đổi.

**Rà giữa các task (người điều phối):** chạy lại 2 lệnh bằng chứng agent đưa, mở 3 `file:dòng` ngẫu nhiên trong bảng kết quả, chạy `git -C $V/head diff --stat HEAD~1 -- . ':!tests/verify' ':!docs/verify'` (phải rỗng), rồi `grep -rnE "eyJ[\w-]{20,}|PG_PASSWORD=[^<]" $V/head/docs/verify $V/head/tests/verify` (phải rỗng). Lệch → gửi lại agent, chưa sang task sau.

---

### Task 0: Bật Docker và DB kiểm định

- [ ] **Step 1: Bật Docker**

```bash
open -a Docker; until docker info >/dev/null 2>&1; do sleep 2; done; docker info --format '{{.ServerVersion}}'
```

Expected: in số phiên bản. Docker không lên sau 2 phút → dừng, nhờ người dùng mở Docker Desktop.

- [ ] **Step 2: Chỉ một stack Supabase chạy ở cổng 54321/54322**

```bash
cd $HOME/sgVerify/db && npx supabase start -x studio,imgproxy,realtime,edge-runtime,logflare,vector,supavisor,mailpit,postgres-meta
npx supabase status | grep -E 'API URL|DB URL'
```

Expected: `API URL: http://127.0.0.1:54321`, `DB URL: …:54322…`. Báo lỗi trùng cổng → stack `SchoolarsGo` của repo đang chạy: `cd $REPO && npx supabase stop` (giữ volume) rồi chạy lại.

### Task 1': Chuyển `head` sang `341f6ae` và chạy lại phần bị ảnh hưởng

**Files:** Modify `docs/verify/nhatKy.md`, `docs/verify/evidence/intentionalChanges.md`, `docs/verify/05-test-ci.md` (mục Baseline). `tests/verify/p0p1.test.mjs` đang untracked: giữ nguyên, Task 3 xử lý.

- [ ] **Step 1: Merge**

```bash
cd $HOME/sgVerify/head && git status --short
git merge --no-ff -m "verify: chuyển HEAD_REF sang 341f6ae (fix/preProd)" 341f6ae
```

Expected: không xung đột (code sản phẩm hai bên cùng cây `f1a5b8d` trước khi `341f6ae` thêm 2 commit). Xung đột ở file ngoài `tests/verify`, `docs/verify` → `git merge --abort`, dừng, báo người dùng.

- [ ] **Step 2: Chứng minh cây sản phẩm bằng `341f6ae`**

```bash
git diff --stat 341f6ae HEAD -- . ':!tests/verify' ':!docs/verify'; echo "exit=$?"
git diff --name-only 341f6ae HEAD | grep -vE '^(tests|docs)/verify/' | wc -l
```

Expected: không in file nào, dòng cuối `0`. Ghi `git rev-parse HEAD` và kết quả vào `nhatKy.md` mục mới "Task 1' — HEAD_REF = 341f6ae".

- [ ] **Step 3: Cài và chạy baseline HEAD**

```bash
cd $HOME/sgVerify/head/backend && npm ci --silent
source $HOME/sgVerify/db.sh && resetDb head
bash $HOME/sgVerify/baseline.sh head
cd $HOME/sgVerify/head/backend && set -a && . $HOME/sgVerify/head.env && set +a && DOTENV_CONFIG_PATH=$HOME/sgVerify/head.env npm run test:integration > $HOME/sgVerify/head-be-integration.log 2>&1; echo exit=$?; grep -E '^ℹ (tests|pass|fail|skipped|todo)' $HOME/sgVerify/head-be-integration.log
```

Expected: migrate áp 18 file (000–016 + 015 mới — đếm đúng số file trong `backend/scripts/migrations/`); lint 0 lỗi; contract, ingestion, FE test, build đều exit 0; integration `fail 0` (tham chiếu 84 test). Ghi số pass / fail / skip / thời gian thành cột mới "HEAD 341f6ae" trong bảng Baseline của `05-test-ci.md`, giữ cột cũ. Chép log vào `docs/verify/evidence/baseline/` dạng `*.log.txt`.

- [ ] **Step 4: Chạy lại route, golden, aiTimeout**

```bash
cd $HOME/sgVerify/head; E=docs/verify/evidence
node tests/verify/routes.mjs $HOME/sgVerify/head/backend > $E/routes-head.json
node -e "const r=require('./$E/routes-head.json'); console.log(r.map(x=>x.method+' '+x.path+' ['+x.middlewares.join(' | ')+']').join('\n'))" > $E/routes-head.txt
git diff --stat -- $E/routes-head.txt; git diff -- $E/routes-head.txt
cp tests/verify/golden.mjs backend/tests/verify/ 2>/dev/null || { mkdir -p backend/tests/verify && cp tests/verify/golden.mjs backend/tests/verify/; }
(cd backend && TZ=Asia/Ho_Chi_Minh node --env-file=$HOME/sgVerify/head.env --import ./register.js --experimental-test-module-mocks tests/verify/golden.mjs > $HOME/sgVerify/golden-head.json)
diff $HOME/sgVerify/golden-base.json $HOME/sgVerify/golden-head.json > $E/golden.diff; git diff --stat -- $E/golden.diff
head -3 tests/verify/aiTimeout.mjs
```

Chạy `aiTimeout.mjs` đúng cách ghi ở dòng đầu file. Expected: `routes-head.txt` chỉ đổi middleware của các route auth liên quan quên mật khẩu (`auth.routes.js`); `golden.diff` ngắn lại ở phần G2 (ngưỡng số) so với bản cũ; `aiTimeout` ra **504** `AI_TIMEOUT`. Khác kỳ vọng → ghi đúng như thấy, không sửa.

- [ ] **Step 5: Đo lại cấu trúc cho file đổi**

```bash
cd $HOME/sgVerify/head
for part in backend frontend; do npx -y jscpd@4 $part/src --min-tokens 50 --reporters console --silent --ignore "**/*.test.js" | tail -4; done
node tests/verify/importGraph.mjs backend/src be > $HOME/sgVerify/graph-head-be.json && node -e "const g=require('$HOME/sgVerify/graph-head-be.json'); console.log(g.cycles.length, g.violations.length)"
git diff --name-only c6c42bc 341f6ae -- backend/src | xargs wc -l
```

Ghi số mới cạnh số cũ trong `04-cau-truc.md` (cột "HEAD 341f6ae"). File nào vượt giới hạn dòng CLAUDE.md 1.4 → ghi.

- [ ] **Step 6: Thay đổi có chủ ý đề xuất.** Đọc `git show 5ec639e 341f6ae --stat` và diff từng file, rồi thêm vào cuối `evidence/intentionalChanges.md`:

```markdown

## Đề xuất có chủ ý từ #73 và fix/preProd — CHỜ NHÓM XÁC NHẬN (chưa xác nhận thì Task 4 phân loại là "không xác định")
| Mã | Thay đổi | Commit |
|---|---|---|
| C18 | Gợi ý đọc ngưỡng min_gpa / min_ielts dạng số; giá trị 0 không còn là yêu cầu | 5ec639e |
| C19 | Đọc CV quá giờ trả 504 AI_TIMEOUT thay vì 500 | 5ec639e |
| C20 | Quên mật khẩu có thêm trần theo IP | 341f6ae |
| C21 | Upload: docType lạ (kể cả tên thuộc tính prototype) trả 400; multipart giới hạn số field / kích thước | 341f6ae |
| C22 | Migration 015 chuẩn hóa email chữ thường; migrate.js có khóa advisory theo transaction | 341f6ae |
```

Sửa nội dung từng dòng cho khớp diff thật (giá trị trần, mã lỗi, status). Thấy hành vi đổi khác trong diff mà bảng chưa có → thêm dòng.

- [ ] **Step 7: Commit**

```bash
cd $HOME/sgVerify/head && git add docs/verify tests/verify/routes.mjs && git status --short && git commit -m "docs(verify): chuyển HEAD_REF sang 341f6ae, chạy lại baseline"
```

(`tests/verify/p0p1.test.mjs` vẫn untracked tới Task 3.)

### Task 3: Đối chiếu từng phát hiện (Phase 1)

**KH gốc:** dòng 274–410. **Điểm đè:**

1. Step 1 (lấy tài liệu audit): đã làm, bỏ qua. Kiểm `ls $V/audit` có đủ 5 file và `$V/head/backend/tests/review/` có 7 file; thiếu thì chạy lại đúng lệnh KH gốc.
2. Step 2: log BASE ngày 28/11 (`$V/review-base-*.log`) dùng lại được vì BASE không đổi. **Chạy lại toàn bộ cho HEAD** (vòng lặp KH gốc với `for d in head`). Lưu bản cũ HEAD thành `review-head-<t>.4b29a83.log` trước khi chạy để so.
3. Step 3: **không viết lại** `p0p1.test.mjs` theo KH gốc. File untracked hiện có (19 test, viết dở hôm 28/11) là bản nháp. Đọc từng `it(...)`: giữ test nào phân biệt được lỗi, sửa test sai, rồi thêm ba test mới:

```js
  it('P0 upload: docType trùng tên thuộc tính prototype không làm sập tiến trình', async () => {
    const server = app.listen(0);
    const base = `http://127.0.0.1:${server.address().port}`;
    const email = `p0up${Date.now()}@verify.test`;
    const registered = await fetch(`${base}/api/auth/register`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email, password: 'Verify#12345', full_name: 'p0' }) });
    const cookie = registered.headers.getSetCookie().map((line) => line.split(';')[0]).join('; ');
    const statuses = [];
    for (const type of ['constructor', 'toString', '__proto__']) {
      const form = new FormData();
      form.append('type', type);
      form.append('file', new Blob(['%PDF-1.4\n%%EOF\n'], { type: 'application/pdf' }), 'a.pdf');
      const response = await fetch(`${base}/api/documents/upload`, { method: 'POST', headers: { cookie }, body: form });
      statuses.push(response.status);
    }
    const health = await fetch(`${base}/api/health`);
    server.close();
    assert.ok(statuses.every((status) => status >= 400 && status < 500), `status: ${statuses}`);
    assert.ok(health.status < 500, 'server không còn trả lời sau upload');
  });

  it('P2 forgotPassword: cùng IP đổi email liên tục vẫn bị chặn', async () => {
    const server = app.listen(0);
    const base = `http://127.0.0.1:${server.address().port}`;
    const statuses = [];
    for (let i = 0; i < 30; i += 1) {
      const response = await fetch(`${base}/api/auth/forgotPassword`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email: `rot${i}${Date.now()}@verify.test` }) });
      statuses.push(response.status);
    }
    server.close();
    assert.ok(statuses.includes(429), `30 email khác nhau, không lần nào 429: ${[...new Set(statuses)]}`);
  });

  it('P2 multipart: quá nhiều field bị từ chối', async () => {
    const server = app.listen(0);
    const base = `http://127.0.0.1:${server.address().port}`;
    const email = `p2mp${Date.now()}@verify.test`;
    const registered = await fetch(`${base}/api/auth/register`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email, password: 'Verify#12345', full_name: 'mp' }) });
    const cookie = registered.headers.getSetCookie().map((line) => line.split(';')[0]).join('; ');
    const form = new FormData();
    for (let i = 0; i < 500; i += 1) form.append(`f${i}`, 'x');
    form.append('type', 'cv');
    form.append('file', new Blob(['%PDF-1.4\n%%EOF\n'], { type: 'application/pdf' }), 'a.pdf');
    const response = await fetch(`${base}/api/documents/upload`, { method: 'POST', headers: { cookie }, body: form });
    server.close();
    assert.ok(response.status >= 400 && response.status < 500, `status ${response.status}`);
  });
```

   Trước khi chạy: mở `backend/src/routes/documents.routes.js` (tên file thật có thể khác, dùng `ls backend/src/routes`) ở **cả hai bản** để lấy đúng path upload và tên field (`type` / `file`), mở `rateLimiter.js` HEAD để biết trần quên mật khẩu (tăng số vòng 30 nếu trần cao hơn). Rate limit có thể tắt khi `NODE_ENV=test`: nếu vậy chạy riêng test này với `NODE_ENV=production` và ghi lại. Cờ `--test-force-exit` vẫn giữ.
4. Step 4: chạy đúng lệnh KH gốc. Expected mới: BASE fail các test lỗi còn ở BASE (gồm 3 test mới: P0 upload có thể làm tiến trình test chết — ghi là "tái hiện: sập"); HEAD pass hết. Test pass ở BASE = không tái hiện được → sửa test hoặc ghi "Chưa tái hiện".
5. Step 5: viết `01-doi-chieu-phat-hien.md` đúng cột KH gốc. Thêm ba dòng **ngoài audit** cho phát hiện của rà tĩnh 28/11 (P0 upload prototype, forgotPassword IP, multipart) với trạng thái theo test vừa chạy. Đầu file theo mẫu KH gốc dòng 1131–1136 với `HEAD_REF: 341f6ae`.
6. Commit: `git add tests/verify/p0p1.test.mjs docs/verify && git commit -m "docs(verify): đối chiếu phát hiện audit trên 341f6ae"`.

### Task 8: Bảo mật động (Phase 3)

**KH gốc:** dòng 839–931. **Điểm đè:**

1. `03-bao-mat.md` đã có bảng rà tĩnh (code `f1a5b8d`). **Giữ bảng đó**, thêm cột "Trạng thái trên 341f6ae". Ba dòng P0 upload, P2 forgotPassword, P2 multipart lấy kết quả Task 3. Các dòng khác: mở lại `file:dòng` ghi trong bảng ở HEAD mới, ghi còn / đã đổi.
2. Step 1–2 (bảng quyền, `authz.mjs`): làm đủ cho **cả hai bản**. `authz.mjs` chưa có → tạo đúng code KH gốc dòng 847–879. Bổ sung IDOR A↔B vào chính `authz.mjs`: sau vòng lặp, đăng ký user B, user A tạo đơn (`POST /api/applications` với học bổng seed `00000000-0000-4000-8000-000000000001`, cần `vpsql -f tests/verify/seed.sql` hoặc `tests/verify/data/seed.sql` trước), lưu và tạo một thông báo / tài liệu nếu được; user B gọi GET / PATCH / DELETE lên id đó → kỳ vọng 404. In `SAI` nếu khác 404.
3. Step 3: lệnh `/tmp/verify-missing.env` đổi thành `$V/verify-missing.env` (không dùng `/tmp`). Thêm ca **TRUST_PROXY**: chạy `serve.mjs` với `NODE_ENV=production TRUST_PROXY=1`, gửi 8 lần login sai với `X-Forwarded-For: 1.1.1.<i>, 76.76.21.21` (IP client khác nhau, IP proxy giống nhau) cho 8 email khác nhau; ghi limiter đếm theo IP nào (cùng 429 cho mọi client → đếm theo proxy). Đây là mô phỏng: kết luận trên Vercel + Railway thật vẫn là "Chưa xác minh trên deploy".
4. Step 4 (upload): dùng `curl --form-string` cho trường chữ (`type`), `-F` chỉ cho file (`file=@…`). Bucket kiểm bằng `vpsql -At -c "select public from storage.buckets where id='documents'"`.
5. Step 5 (`rls.mjs`): tạo đúng code KH gốc dòng 897–915, chạy trên DB đã seed của mỗi bản.
6. Step 6 (quét): cần Docker. `--log-opts="341f6ae"` thay cho `$(git … rev-parse HEAD)` (quét lịch sử sản phẩm, không quét commit kiểm định). eslint-plugin-security cài trong `$V/eslintSec/` (thư mục riêng ngoài repo), **không** `npm init` trong `tests/verify` (tránh lẫn với `tests/verify/e2e`). Image Docker tải không được → ghi "chưa chạy — <lỗi>".
7. Step 7: như KH gốc; `docker pause` đúng container DB của project `db` (`docker ps --format '{{.Names}}' | grep supabase_db_db`).
8. Commit: `git add tests/verify/authz.mjs tests/verify/rls.mjs docs/verify && git commit -m "docs(verify): bảo mật động trên 341f6ae"`.

### Task 4: Kiểm thử vi sai (Phase 2.1)

**KH gốc:** dòng 412–613. **Điểm đè:**

1. `tests/verify/data/seed.sql` đã có (từ đợt kiểm dữ liệu). So với `seed.sql` KH gốc dòng 420–427: nếu đã chứa bốn học bổng `verify-alpha…delta` thì dùng lại, không tạo file thứ hai; thiếu thì tạo `tests/verify/seed.sql` đúng KH gốc.
2. `corpus.mjs` thêm các ca cho C18–C22: `forgotRotate` (5 email khác nhau cùng IP, chỉ ghi status cuối), `uploadProtoType` (cần multipart → làm trong `record.mjs` bằng `FormData` khi spec có `form`), `recommendGpaZero` (học bổng seed có `min_gpa 0` — thêm dòng vào seed **chỉ trong** file seed kiểm định).
3. Step 6: `record()` dùng `vpsql -f` thay `$PSQL -f`; chờ cổng bằng `until nc -z localhost 4001; do sleep 0.2; done`. Rate limit sẽ làm lệch ca sau ca 429: chạy với `NODE_ENV=test` như KH gốc, riêng ca production (Step 7) đếm như bằng chứng cookie / lỗi, không so body.
4. Step 7: phân loại theo `intentionalChanges.md`; C18–C22 chưa được nhóm xác nhận → cột phân loại ghi "đề xuất có chủ ý C## (chờ xác nhận)".
5. Commit: `git add tests/verify docs/verify && git commit -m "docs(verify): kiểm thử vi sai BASE và 341f6ae"`.

### Task 6: Hợp đồng dữ liệu và API (Phase 2.3)

**KH gốc:** dòng 700–741. **Điểm đè:**

1. Step 2–3 đã làm hôm 28/11 trên HEAD cũ (`02-du-lieu.md`, script `tests/verify/data/*.sh`). **Chạy lại** `upgrade.sh`, `emailPairs.sh`, `concurrent.sh`, `concurrentPending.sh`, `rollback.sh` (đọc dòng đầu mỗi file để biết cách gọi) trên HEAD mới. Lưu log cũ thành `<tên>.4b29a83.log` trước. Cập nhật bảng kết luận `02-du-lieu.md`: thêm cột "341f6ae". Kỳ vọng cần kiểm: phát hiện #1 (cặp email cùng chữ hoa làm 015 lỗi), #2 (không WARNING / không index), #7 (không khóa migrate) đổi trạng thái; #3, #5, #9 (quay lui) nhiều khả năng còn.
2. Thêm ca khóa migrate qua **transaction pooler**: không có supavisor ở stack kiểm định → ghi "Chưa xác minh (cần pooler 6543)", kèm đoạn code khóa trong `scripts/migrate.js` (`file:dòng`) và lý do khóa theo transaction chạy được / không chạy được qua pooler.
3. Step 1 (diff schema) và Step 4 (FE ↔ BE, OpenAPI `$ref`): làm theo KH gốc; `openapiRefs.mjs`, `contract.mjs` đã có trong `tests/verify/data/` → dùng lại, chỉ chạy lại.
4. Lệnh `sed "s/…/\U\1 /"` của KH gốc dòng 738 không chạy trên `sed` macOS: dùng `gsed` nếu có, không thì thay bằng `node -e` đọc file và in `METHOD path`. Ghi lệnh đã dùng vào nhật ký.
5. Commit: `git add tests/verify docs/verify && git commit -m "docs(verify): hợp đồng dữ liệu và API trên 341f6ae"`.

### Task 10: Test và CI (Phase 5)

**KH gốc:** dòng 1008–1073. **Điểm đè:**

1. Step 2: thay `HEAD` bằng `341f6ae` trong mọi lệnh `git diff` / `git grep` (để không tính file kiểm định).
2. Step 3: worktree đột biến tạo từ `341f6ae` (`git -C $V/head worktree add --detach $V/mutant 341f6ae`). Thêm 2 đột biến vào `MUTANTS` sau khi đọc đúng chuỗi trong file:
   - `src/middlewares/upload.js`: bỏ kiểm docType thuộc danh sách cho phép (đổi điều kiện kiểm `Object.hasOwn` / `includes` thành `true`) — nhãn `bỏ chặn docType lạ`.
   - `src/middlewares/rateLimiter.js`: limiter quên mật khẩu theo IP đổi `max` thành số rất lớn — nhãn `bỏ trần quên mật khẩu theo IP`.
   Chuỗi `find` ghi đúng như dòng hiện tại; không áp được → đọc file, cập nhật, chạy lại.
3. Step 4: repo có hai remote. Bảo vệ nhánh đọc ở `upstream` (`HoangAnh-ToiChoi/SchoolarsGo`): `gh api repos/HoangAnh-ToiChoi/SchoolarsGo/branches/dev --jq .protected` và `main`; ruleset: `gh api repos/HoangAnh-ToiChoi/SchoolarsGo/rulesets`. So tên check bắt buộc với tên job trong `ci.yml` (ghi chú cũ: ruleset `main` đòi "CI / Lint Backen", "CI / Build Frontend"). Không có quyền đọc → "Chưa xác minh (thiếu quyền)". `docker run node:20`: lấy phiên bản Node từ `ci.yml` thay cho 20 nếu khác.
4. Commit: `git add tests/verify/mutate.mjs docs/verify && git commit -m "docs(verify): test và CI trên 341f6ae"`.

### Task 7: E2E rút gọn (Phase 2.4)

**KH gốc:** dòng 743–837. **Điểm đè:** chỉ làm Step 1, 2, 4 với `flows.spec.js` thay bằng bản 3 luồng dưới đây. **Bỏ Step 5** (luồng tay bằng Playwright MCP): reset password và upload đã phủ ở Task 8 bằng curl; phần còn lại ghi "Chưa xác minh — cần người kiểm tay" trong `00-ket-luan.md` mục (c).

- [ ] **Step 1:** Ghi nhận không có Playwright trong repo: `git -C $V/head ls-files 341f6ae | grep -i playwright` → rỗng.

- [ ] **Step 2: Cài** trong `$V/head/tests/verify/e2e` (không đụng `package.json` sản phẩm). Thêm `tests/verify/e2e/node_modules` vào `.git/info/exclude` của repo (không sửa `.gitignore`).

```bash
cd $HOME/sgVerify/head/tests/verify/e2e && npm init -y >/dev/null && npm i -D @playwright/test@1 && npx playwright install chromium
echo 'tests/verify/e2e/node_modules/' >> "$(git rev-parse --git-common-dir)/info/exclude"
```

`playwright.config.js` đúng KH gốc dòng 757–760.

- [ ] **Step 3: `flows.spec.js`** — trước khi chạy, đọc `frontend/src/pages/login`, trang chủ (ô tìm kiếm ở header), `ScholarshipCard`, `pages/applications` của **từng bản** để chỉnh selector cho đúng (khác nhau giữa BASE và HEAD thì tách hằng số selector theo `process.env.VERIFY_SIDE`).

```js
const { test, expect } = require('@playwright/test');

const PASSWORD = 'Verify#12345';
const ALPHA_ID = '00000000-0000-4000-8000-000000000001';
const unique = () => `e2e${Date.now()}${Math.floor(Math.random() * 1e4)}@verify.test`;

async function register(page, email) {
  const response = await page.request.post('/api/auth/register', { data: { email, password: PASSWORD, full_name: 'E2E' } });
  expect(response.status()).toBeLessThan(300);
}

async function login(page, email) {
  await page.goto('/login');
  await page.locator('input[type=email]').fill(email);
  await page.locator('input[type=password]').fill(PASSWORD);
  await page.locator('form button[type=submit]').click();
  await expect(page).not.toHaveURL(/\/login/);
}

test('luồng 1: đăng nhập, đăng xuất, đổi người dùng không thấy dữ liệu người trước', async ({ page }) => {
  const first = unique();
  const second = unique();
  await register(page, first);
  await page.request.post('/api/applications', { data: { scholarship_id: ALPHA_ID } });
  await page.context().clearCookies();
  await login(page, first);
  await page.goto('/applications');
  await expect(page.getByText('Verify Alpha')).toBeVisible();
  await page.request.post('/api/auth/logout');
  expect((await page.request.get('/api/auth/me')).status()).toBe(401);
  await register(page, second);
  await page.context().clearCookies();
  await login(page, second);
  await page.goto('/applications');
  await expect(page.getByText('Verify Alpha')).toHaveCount(0);
});

test('luồng 2: tìm kiếm có dấu phẩy rồi mở chi tiết', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto(`/?search=${encodeURIComponent('Harvard, MIT')}`);
  await page.getByText('Verify Beta').first().click();
  await expect(page).toHaveURL(/\/scholarships\/verify-beta/);
  await expect(page.getByRole('heading', { name: /Verify Beta/ })).toBeVisible();
  expect(errors).toEqual([]);
});

test('luồng 3: hồ sơ mở được, tạo đơn, mở chi tiết đơn', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  const email = unique();
  await register(page, email);
  await page.goto('/profile');
  await page.waitForLoadState('networkidle');
  const created = await page.request.post('/api/applications', { data: { scholarship_id: ALPHA_ID } });
  expect(created.status()).toBeLessThan(300);
  await page.goto('/applications');
  await page.getByText('Verify Alpha').first().click();
  await expect(page).toHaveURL(/\/applications\/[0-9a-f-]{36}/);
  expect(errors).toEqual([]);
});
```

- [ ] **Step 4: Chạy trên mỗi bản** theo KH gốc dòng 825 (backend `serve.mjs` cổng **3001** cho đúng proxy `frontend/vite.config.js:80`, frontend `npx vite --port 5173 --strictPort`, `resetDb <d>` + seed trước mỗi bản). `repeatEach: 3`. Lúc qua lúc trượt = flaky, ghi tỉ lệ. Ghi vào `02-hoi-quy.md` mục "E2E". Tắt cả hai server sau khi xong (`pkill -f tests/verify/serve.mjs; pkill -f 'vite --port 5173'`).

- [ ] **Step 5: Commit**

```bash
cd $HOME/sgVerify/head && git add tests/verify/e2e/package.json tests/verify/e2e/package-lock.json tests/verify/e2e/playwright.config.js tests/verify/e2e/flows.spec.js docs/verify && git commit -m "docs(verify): E2E rút gọn 3 luồng"
```

### Task 11: Hiệu năng và vận hành rút gọn (Phase 6)

**KH gốc:** dòng 1075–1097. **Điểm đè:**

1. Step 1: chỉ phần bundle (dòng 1080). **Bỏ Lighthouse** → "Chưa xác minh — lược theo phạm vi đã chốt".
2. Step 2: làm đủ. `pg_stat_statements` phải có trong `shared_preload_libraries` của Postgres local; `create extension` báo lỗi preload → ghi "chưa chạy", thay bằng đếm qua `log_statement=all` (`vpsql -c "alter system set log_statement='all'" -c "select pg_reload_conf()"`, đếm dòng log container trong khoảng request, rồi đặt lại `'none'`). `probe` dùng `vpsql -At` thay `$PSQL -At`.
3. **Bỏ Step 3** (autocannon) → "Chưa xác minh — lược".
4. Step 4: làm health khi DB dừng, SIGTERM, biến môi trường so `.env.example`, Sentry, migration khi deploy, ADR, cấu trúc thư mục có tài liệu. README: chỉ đọc và đối chiếu lệnh với `package.json`, **bỏ** chạy từ máy trống trong Docker → ghi "Chưa xác minh". Hạn `railway.json`: không tra web, ghi "Chưa xác minh" nếu không có nguồn sẵn trong repo.
5. Commit: `git add docs/verify && git commit -m "docs(verify): hiệu năng và vận hành rút gọn"`.

### Task 13: Báo cáo cuối và dừng (Phase 8)

**KH gốc:** dòng 1127–1154. **Điểm đè:**

1. Viết lại `00-ket-luan.md` (bỏ nhãn "kết luận tạm"). Bảng điểm 1–5 lấy từ 01–06. Quy tắc: còn P0 mở hoặc hồi quy P1 chưa giải thích → không được GO.
2. `06-san-sang-feature.md`: cập nhật các dòng bị #73 / preProd ảnh hưởng (timeout CV → 504). Không chạy lại phần tra web.
3. `07-viec-con-lai.md` đúng mẫu KH gốc dòng 1140.
4. Mục (a)(b)(c) cuối `00-ket-luan.md` theo KH gốc dòng 1142, cộng thêm: xác nhận C18–C22; quyết định cho `summary` thay `description` (G1); TRUST_PROXY trên deploy thật; ruleset `main` sai tên check; các luồng tay bỏ ở Task 7.
5. Step 5 tự kiểm: chạy đủ ba lệnh `grep` của KH gốc dòng 1144.
6. Step 6 dọn: **không** chạy `npx supabase start` ở repo chính (người dùng tự bật khi cần). Chỉ:

```bash
cd $HOME/sgVerify/db && npx supabase stop --no-backup
git -C /Users/hosynguyen/SchoolarsGo worktree list
git -C $HOME/sgVerify/head status --short
```

   Giữ `$V/base` và `$V/head` (nhóm có thể cần chạy lại). Ghi vào `nhatKy.md` cách dọn hẳn: `git worktree remove --force $HOME/sgVerify/base`.
7. Người điều phối trình bày `00-ket-luan.md` cho người dùng, rồi **DỪNG**. Không sửa code, không push, không mở PR.
