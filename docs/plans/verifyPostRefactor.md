# Kiểm định sau refactor ScholarsGo — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kiểm lại bằng chứng cứ trên code thật xem đợt refactor đã sửa đúng các phát hiện audit và không đổi hành vi ngoài ý muốn, rồi quyết định GO / GO CÓ ĐIỀU KIỆN / NO-GO cho việc thêm feature.

**Architecture:** Hai git worktree (`BASE` và `HEAD`) chạy cùng lệnh trên một Supabase local dùng riêng cho kiểm định. Script kiểm đặt ở `tests/verify/`, báo cáo ở `docs/verify/`, đều trên nhánh `verify/post-refactor` không bao giờ merge.

**Tech Stack:** Node 24 (`node:test`), Supabase CLI + Docker, psql, `npx` (jscpd, madge, knip, depcheck, autocannon, lighthouse), Docker (gitleaks, semgrep), Playwright.

## Global Constraints

1. **Chỉ đọc, chạy kiểm tra, viết báo cáo.** Không sửa code sản phẩm, không refactor, không đổi dependency sản phẩm, không commit vào `dev`/`main`/nhánh sửa lỗi.
2. Test mới **chỉ** ở `tests/verify/`, không merge.
3. Mỗi kết luận phải có bằng chứng (`file:dòng`, diff, output, kết quả test). Không có thì ghi **"Chưa xác minh"**.
4. Không tin mô tả commit, DEVLOG, PR, `docs/pendingWork.md` hay báo cáo cũ: kiểm lại trên code.
5. Không in giá trị secret. Gặp secret chỉ ghi vị trí + loại. gitleaks luôn chạy với `--redact`. Không chạy `git show c96b7bc:ISSUES.md`.
6. Khác biệt hành vi không nằm trong danh sách "thay đổi có chủ ý" (Task 1 Step 5) là **hồi quy** cho tới khi chứng minh ngược lại.
7. Không gọi LLM, scraper, email thật: để trống mọi khóa AI và SMTP; không chạy `src/server.js` (bật cron) trong các phép so sánh.
8. Không đọc `.env*` thật. Không đụng DB cloud.
9. Mỗi trục kết luận **Đạt / Đạt có điều kiện / Không đạt** kèm lý do.
10. Không push nhánh `verify/post-refactor` khi chưa được duyệt: repo public, báo cáo bảo mật nêu lỗ hổng chưa vá.
11. Ưu tiên khi thiếu thời gian: bảo mật và mất dữ liệu → hồi quy hành vi → cấu trúc → hiệu năng. Phần chưa phủ ghi rõ.
12. Cuối mỗi task: viết 3–5 dòng "đã xác minh / chưa xác minh" vào `docs/verify/nhatKy.md`.

## Tham số cố định

| Tên | Giá trị |
|---|---|
| `BASE_REF` | `39be71e` — commit mà audit đã review (`docs/review/01-phat-hien.md`) |
| `HEAD_REF` | Commit do Task 1 tạo: `upstream/dev` (`22aff5c`) gộp mọi nhánh sửa lỗi theo `docs/plans/mergeToDev.md`. Nếu lúc chạy các nhánh đã vào `dev` thì `HEAD_REF = upstream/dev` |
| Báo cáo audit | nhánh local `review/fullAudit` (`5f4f2cb`): `docs/review/00..04`, test `backend/tests/review/` |
| `V` | `$HOME/sgVerify` (ngoài repo) |
| `REPO` | `/Users/hosynguyen/SchoolarsGo` |

Mọi block lệnh bắt đầu bằng `export REPO=/Users/hosynguyen/SchoolarsGo V=$HOME/sgVerify`.

## File Structure

```
tests/verify/                     (nhánh verify/post-refactor, thư mục gốc repo)
  serve.mjs                       mở app không bật cron
  env.example                     tên biến cho env LAB (không có giá trị bí mật)
  seed.sql                        dữ liệu chung cho BASE và HEAD
  routes.mjs                      dựng danh sách endpoint từ code
  corpus.mjs  record.mjs  compare.mjs      kiểm thử vi sai
  golden.mjs                      đặc tả hàm thuần + gợi ý
  authz.mjs                       ma trận phân quyền
  rls.mjs                         thử khóa anon trên mọi bảng
  p0p1.test.mjs                   tái hiện lỗi P0/P1 chưa có test
  importGraph.mjs                 vòng phụ thuộc, vi phạm lớp, fan-in
  mutate.mjs                      đảo ngược thử trên module trọng yếu
  e2e/                            Playwright (package.json riêng)
docs/verify/00..07-*.md, nhatKy.md, evidence/
```

Script trong `tests/verify/` được **chép** vào `backend/tests/verify/` của từng worktree khi chạy (để `~/` và `node_modules` giải được); bản trong worktree không commit.

---

### Task 1: Dựng BASE, HEAD, DB kiểm định và chạy baseline (Phase 0)

**Files:** Create `tests/verify/serve.mjs`, `tests/verify/env.example`, `docs/verify/evidence/intentionalChanges.md`

**Interfaces:** Produces: `$V/base`, `$V/head` (worktree đã cài), `$V/base.env`, `$V/head.env`, hàm shell `resetDb base|head`.

- [ ] **Step 1: Tạo hai worktree**

```bash
export REPO=/Users/hosynguyen/SchoolarsGo V=$HOME/sgVerify; mkdir -p $V; cd $REPO
git fetch upstream && git fetch origin
git worktree add --detach $V/base 39be71e
git worktree add -b verify/post-refactor $V/head upstream/dev
cd $V/head
for b in fix/ciPipeline fix/jwtSecretGuard docs/pendingWork fix/schemaBaseline fix/feHelperTests fix/dependencies chore/autoMigrate fix/uploadSafety fix/ingestionGuard fix/backendHardening fix/recommendRules refactor/backendConventions fix/aiSafety fix/frontendResilience refactor/frontendPages refactor/backendModules fix/degreeSource fix/adminScholarshipFormUi fix/adminScholarshipForm; do git merge --no-ff --no-edit origin/$b || break; done
```

Expected: dừng một lần ở `refactor/frontendPages` với xung đột `CLAUDE.md`. Giải bằng cách xóa cả khối xung đột (đã chốt), `git commit --no-edit`, rồi chạy lại vòng lặp (nhánh đã gộp báo "Already up to date"). Ghi `git rev-parse HEAD` vào `docs/verify/nhatKy.md` làm `HEAD_REF`.

- [ ] **Step 2: Dựng project Supabase riêng cho kiểm định**

Stack local đang chạy của dự án giữ nguyên dữ liệu (chỉ dừng, không xóa volume):

```bash
cd $REPO && npx supabase stop
mkdir -p $V/db && cd $V/db && npx supabase init --force && npx supabase start -x studio,imgproxy,realtime,edge-runtime,logflare,vector,supavisor,mailpit,postgres-meta
npx supabase status -o env
```

Tạo `$V/base.env` (và bản sao `$V/head.env`) theo `tests/verify/env.example`:

```bash
NODE_ENV=test
PG_HOST=127.0.0.1
PG_PORT=54322
PG_USER=postgres
PG_PASSWORD=postgres
PG_DATABASE=postgres
PG_SSL=false
SUPABASE_URL=http://127.0.0.1:54321
SUPABASE_ANON_KEY=<ANON_KEY của supabase status, khóa mẫu local>
SUPABASE_SERVICE_ROLE_KEY=<SERVICE_ROLE_KEY của supabase status>
JWT_ACCESS_SECRET=verify-access-secret-0123456789abcdef
JWT_REFRESH_SECRET=verify-refresh-secret-0123456789abcdef
CORS_ORIGINS=http://localhost:5173
FRONTEND_URL=http://localhost:5173
```

- [ ] **Step 3: Hàm reset DB theo từng bản**

Lưu vào `$V/db.sh`:

```bash
export PGPASSWORD=postgres
PSQL="psql -h 127.0.0.1 -p 54322 -U postgres -d postgres -v ON_ERROR_STOP=0 -q"
resetDb() {
  (cd $HOME/sgVerify/db && npx supabase db reset >/dev/null)
  if [ "$1" = base ]; then
    # Quy trình đúng như đợt audit (backend/tests/review/README.md): repo BASE không tự dựng được (R03)
    $PSQL -f $HOME/sgVerify/base/database.sql 2> $HOME/sgVerify/base-schema-errors.log
    $PSQL -f $HOME/sgVerify/base/database.sql 2>/dev/null
    for f in $HOME/sgVerify/base/backend/scripts/migrations/*.sql; do $PSQL -f "$f" 2>> $HOME/sgVerify/base-schema-errors.log; done
    $PSQL -f $HOME/sgVerify/base/databaseChatMessages.sql
    git -C $HOME/sgVerify/base show afa4d01:backend/scripts/migrations/002_add_user_columns.sql | $PSQL
  else
    (cd $HOME/sgVerify/head/backend && node --env-file=$HOME/sgVerify/head.env scripts/migrate.js --env=.env.none)
  fi
  $PSQL -c "INSERT INTO storage.buckets (id,name,public) VALUES ('documents','documents',$([ "$1" = base ] && echo true || echo false)) ON CONFLICT (id) DO NOTHING"
}
```

Run: `source $V/db.sh && resetDb base && resetDb head`
Expected: HEAD migrate liệt kê 17 file (000–016) đều ✓. Lỗi của BASE nằm ở `$V/base-schema-errors.log` (bằng chứng R03).

- [ ] **Step 4: `tests/verify/serve.mjs` (không bật cron)**

```js
import 'dotenv/config';

const { default: app } = await import('~/app.js');
const port = Number(process.env.VERIFY_PORT || 4001);
app.listen(port, () => process.stdout.write(`listening ${port}\n`));
```

- [ ] **Step 5: Ghi danh sách thay đổi có chủ ý** vào `docs/verify/evidence/intentionalChanges.md`

```markdown
# Thay đổi hành vi có chủ ý (mọi khác biệt ngoài bảng này là hồi quy cho tới khi chứng minh ngược lại)
| Mã | Thay đổi |
|---|---|
| C01 | Chat và gợi ý không gọi LLM; gợi ý không còn trường ai_reason do LLM viết |
| C02 | Chat giới hạn số và độ dài tin nhắn |
| C03 | Tìm kiếm có dấu phẩy / ngoặc không còn 500 |
| C04 | Lọc min_gpa / min_ielts giữ học bổng không yêu cầu |
| C05 | Upload kiểm byte đầu, lưu MIME theo nội dung; bucket private, file_url là link ký; xóa tài liệu xóa file |
| C06 | Học bổng admin sửa / ẩn không bị bộ kéo ghi đè; khóa chống trùng mới |
| C07 | Email chữ thường; rate limit tách theo route, đăng nhập theo IP+email |
| C08 | checklist ≤50 mục / ≤300 ký tự, documents_used ≤20 và của chính mình, note ≤2000, JSON ≤1MB (413), không tạo đơn cho học bổng tắt |
| C09 | /api/health ping DB (503 khi mất DB), body bọc theo res.success |
| C10 | Hồ sơ nhận GPA thang 4/5/10, lưu quy về 4 |
| C11 | Admin: ?status có tác dụng, thống kê 7 trạng thái, thiếu country/degree → 400, PATCH rỗng → 400 |
| C12 | Admin học bổng nhận amount số, deadline YYYY-MM-DD, language, coverage, summary, requirements |
| C13 | Gợi ý chặn theo bậc học (chỉ khi nguồn tin cậy), quốc tịch, tuổi |
| C14 | Hạn nộp ISO có múi giờ tính theo ngày Asia/Ho_Chi_Minh |
| C15 | id sai dạng UUID trả 400 thay vì 404 (ghi chú Đợt 2 — kiểm xem có chấp nhận được không) |
| C16 | FE: xóa cache khi đổi người dùng; chặn open redirect; ErrorBoundary tự hết lỗi khi đổi trang |
| C17 | R14 giữ nguyên: access token còn tới 15 phút (không đổi so với BASE) |
```

- [ ] **Step 6: Cài, lint, build, test cả hai bản bằng cùng lệnh**

Lưu `$V/baseline.sh` rồi chạy `bash $V/baseline.sh base` và `bash $V/baseline.sh head`:

```bash
set -u
cd $HOME/sgVerify/$1
run() { local name=$1; shift; local start=$(date +%s); "$@" > $HOME/sgVerify/$name.log 2>&1; echo "$name exit=$? ${SECONDS}s dur=$(( $(date +%s)-start ))s"; }
cd backend
run $1-be-install npm ci
run $1-be-lint npm run lint
run $1-be-contract npm run test:contract
run $1-be-ingestion npm run test:ingestion
run $1-be-audit npm audit --omit=dev
cd ../frontend
run $1-fe-install npm ci
run $1-fe-lint npm run lint
run $1-fe-test node --test 'src/**/*.test.js'
run $1-fe-build npm run build
run $1-fe-pages npm run build:pages
```

Với HEAD, thêm: `source $V/db.sh && resetDb head && cd $V/head/backend && set -a && . $V/head.env && set +a && DOTENV_CONFIG_PATH=$V/head.env npm run test:integration` (HEAD dùng `npm test` ở FE nếu `node --test` báo lỗi alias).

Expected (tham chiếu, phải tự chạy lại): BASE contract 63, ingestion 57; HEAD contract 158, ingestion 80, integration 78, FE 136.

- [ ] **Step 7: Bảng đối chiếu** pass / fail / skip / thời gian / số cảnh báo vào `docs/verify/05-test-ci.md` mục "Baseline". Chép các file log vào `docs/verify/evidence/`. Commit:

```bash
cd $V/head && git add tests/verify docs/verify && git commit -m "docs(verify): baseline BASE và HEAD"
```

### Task 2: Thống kê diff và danh sách endpoint (Phase 0)

**Files:** Create `tests/verify/routes.mjs`

**Interfaces:** Produces: `node tests/verify/routes.mjs <backendDir>` in JSON `[{method,path,middlewares[]}]` → `evidence/routes-base.json`, `routes-head.json`.

- [ ] **Step 1: Thống kê diff**

```bash
export REPO=/Users/hosynguyen/SchoolarsGo V=$HOME/sgVerify; cd $V/head; E=docs/verify/evidence
git diff --stat 39be71e HEAD | tail -1
git diff --name-status -M 39be71e HEAD > $E/diffNameStatus.txt
cut -c1 $E/diffNameStatus.txt | sort | uniq -c
git diff --numstat 39be71e HEAD | awk '{a+=$1; d+=$2} END {print "added="a, "deleted="d}'
awk '$1=="A"{print $2}' $E/diffNameStatus.txt | xargs -n1 dirname | sort | uniq -c | sort -rn | head -30
awk '$1=="D"{print $2}' $E/diffNameStatus.txt
git log --no-merges --format='%h %s' 39be71e..HEAD > $E/commits.txt
```

- [ ] **Step 2: Gắn nhóm thay đổi với phát hiện.** Với mỗi commit trong `commits.txt`: đọc diff (`git show --stat <h>`), ghi bảng `commit | nhóm file | mã R/M | ngoài audit?`. Commit không có mã R/M (và file đổi không phục vụ mã nào) vào mục **"Ngoài phạm vi audit"** của `04-cau-truc.md`. Không suy từ message: mở diff.

- [ ] **Step 3: `tests/verify/routes.mjs`**

```js
import { readdirSync, readFileSync } from 'node:fs';
import path from 'node:path';

const backendDir = path.resolve(process.argv[2]);
const routesDir = path.join(backendDir, 'src/routes');
const CALL = /\b(?:router|app)\.(get|post|put|patch|delete|use)\(([\s\S]*?)\);/g;

function splitArgs(text) {
  const parts = [];
  let depth = 0;
  let current = '';
  for (const char of text) {
    if ('([{'.includes(char)) depth += 1;
    if (')]}'.includes(char)) depth -= 1;
    if (char === ',' && depth === 0) { parts.push(current.trim()); current = ''; } else current += char;
  }
  if (current.trim()) parts.push(current.trim());
  return parts;
}

const routes = [];
for (const file of readdirSync(routesDir).filter((name) => name.endsWith('.routes.js'))) {
  const prefix = `/api/${file.replace('.routes.js', '')}`;
  const source = readFileSync(path.join(routesDir, file), 'utf8').replace(/\/\/.*$/gm, '');
  let shared = [];
  for (const [, method, argText] of source.matchAll(CALL)) {
    const args = splitArgs(argText);
    if (method === 'use') { shared = [...shared, ...args]; continue; }
    const route = args[0].replace(/['"`]/g, '');
    const middlewares = [...shared, ...args.slice(1, -1)];
    routes.push({ method: method.toUpperCase(), path: `${prefix}${route === '/' ? '' : route}`, middlewares, handler: args.at(-1), file });
  }
}
routes.sort((a, b) => `${a.path} ${a.method}`.localeCompare(`${b.path} ${b.method}`));
process.stdout.write(`${JSON.stringify(routes, null, 2)}\n`);
```

- [ ] **Step 4: Chạy cho cả hai và so**

```bash
node tests/verify/routes.mjs $V/base/backend > docs/verify/evidence/routes-base.json
node tests/verify/routes.mjs $V/head/backend > docs/verify/evidence/routes-head.json
for f in base head; do node -e "const r=require('./docs/verify/evidence/routes-$f.json'); console.log(r.map(x=>x.method+' '+x.path+' ['+x.middlewares.join(' | ')+']').join('\n'))" > docs/verify/evidence/routes-$f.txt; done
diff docs/verify/evidence/routes-base.txt docs/verify/evidence/routes-head.txt
```

Đối chiếu số route với `grep -rhoE "router\.(get|post|put|patch|delete)\(" src/routes | wc -l` ở mỗi bản: phải bằng nhau. Ghi thêm route khai ngoài `routes/` (health, api-docs trong `app.js`). Commit.

### Task 3: Đối chiếu từng phát hiện (Phase 1)

**Files:** Create `tests/verify/p0p1.test.mjs`, `docs/verify/01-doi-chieu-phat-hien.md`

- [ ] **Step 1: Lấy tài liệu và test của audit**

```bash
export V=$HOME/sgVerify; mkdir -p $V/audit
for f in 00-tong-quan 01-phat-hien 02-no-ky-thuat 03-kiem-thu 04-de-xuat-refactor; do git -C $V/head show review/fullAudit:docs/review/$f.md > $V/audit/$f.md; done
for d in base head; do mkdir -p $V/$d/backend/tests/review; for f in helpers.js auth.review.test.js authz.review.test.js input.review.test.js logic.review.test.js rateLimit.review.test.js upload.review.test.js; do git -C $V/head show review/fullAudit:backend/tests/review/$f > $V/$d/backend/tests/review/$f; done; done
```

`$V/audit` giữ ngoài repo vì chứa phần đầu của một secret đã che; không chép nguyên văn vào báo cáo.

- [ ] **Step 2: Chạy lại đúng kịch bản audit trên cả hai bản** (mỗi file test một lần reset DB)

```bash
source $V/db.sh
for d in base head; do for t in auth authz input logic upload rateLimit; do resetDb $d; (cd $V/$d/backend && set -a && . $V/$d.env && set +a && DOTENV_CONFIG_PATH=$V/$d.env node --import ./register.js --test --test-force-exit tests/review/$t.review.test.js > $V/review-$d-$t.log 2>&1); echo "$d $t: $(grep -E '^ℹ (pass|fail)' $V/review-$d-$t.log | tr '\n' ' ')"; done; done
```

Expected ở BASE: 22 test fail đúng danh sách `03-kiem-thu.md`. Mỗi test fail ở HEAD: mở test và code, phân loại là **chưa sửa** hay **hành vi đổi có chủ ý khiến test cũ không còn đúng** (vd. C08, C09, C17) — ghi bằng chứng.

- [ ] **Step 3: `tests/verify/p0p1.test.mjs`** cho các P0/P1 mà test audit không phủ

```js
// Chạy từ thư mục backend của từng bản: fail = lỗi còn, pass = đã sửa.
import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(process.cwd(), '..');
const read = (file) => (existsSync(path.join(ROOT, file)) ? readFileSync(path.join(ROOT, file), 'utf8') : '');

function walk(dir) {
  const full = path.join(ROOT, dir);
  return readdirSync(full).flatMap((name) => {
    const rel = path.join(dir, name);
    return statSync(path.join(ROOT, rel)).isDirectory() ? walk(rel) : [rel];
  });
}

const matches = (dir, pattern) => walk(dir).filter((file) => pattern.test(read(file)));

describe('P0/P1', () => {
  it('R01: mật khẩu DB không còn trong cây file hiện tại (lịch sử kiểm bằng gitleaks ở Task 8)', () => {
    const tracked = execFileSync('git', ['-C', ROOT, 'ls-files'], { encoding: 'utf8' }).split('\n').filter(Boolean);
    const leaks = tracked.filter((file) => /PG_PASSWORD\s*[:=]\s*(?!\$|<|postgres\b|\s*$|your|change)[^\s'"]{8,}/i.test(read(file)));
    assert.deepEqual(leaks, []);
  });

  it('R02: không còn model đã bị tắt', () => {
    assert.deepEqual(matches('backend/src', /gemini-(1\.|2\.0)|llama-3\.3/), []);
  });

  it('R04: khóa anon không ghi được vào scholarships', async () => {
    const response = await fetch(`${process.env.SUPABASE_URL}/rest/v1/scholarships`, {
      method: 'POST',
      headers: { apikey: process.env.SUPABASE_ANON_KEY, authorization: `Bearer ${process.env.SUPABASE_ANON_KEY}`, 'content-type': 'application/json' },
      body: JSON.stringify({ title: `anon ${Date.now()}`, provider: 'x', country: 'x', degree: 'Any', deadline: '2099-01-01' }),
    });
    assert.ok(response.status >= 400, `anon ghi được: ${response.status}`);
  });

  it('R05: đăng nhập và đăng xuất đều xóa cache truy vấn', () => {
    const source = read('frontend/src/hooks/useAuth.js');
    const calls = source.match(/queryClient\.(clear|removeQueries|resetQueries)\(/g) || [];
    assert.ok(calls.length >= 3, `chỉ thấy ${calls.length} chỗ xóa cache (login, register, logout)`);
  });

  it('R08: lượt kéo không bật lại học bổng admin đã xóa', async () => {
    const database = await import('~/configs/database.config.js');
    const save = await import('~/ingestion/save.js');
    const createStore = save.createStore ?? (await import('~/ingestion/store.js')).createStore;
    const url = `https://verify.test/r08-${Date.now()}`;
    const { rows } = await database.query(
      `INSERT INTO scholarships (title, provider, country, degree, deadline, source_url, is_active)
       VALUES ($1, 'p', 'Japan', 'Master', now() + interval '90 days', $2, true) RETURNING id`,
      [`R08 ${Date.now()}`, url]
    );
    const hasLock = await database.query(`SELECT 1 FROM information_schema.columns WHERE table_name='scholarships' AND column_name='admin_locked_at'`);
    const lock = hasLock.rows.length ? ', admin_locked_at = now()' : '';
    await database.query(`UPDATE scholarships SET is_active = false${lock} WHERE id = $1`, [rows[0].id]);
    const row = { title: `R08 pulled ${Date.now()}`, provider: 'p', country: 'Japan', degree: 'Master', deadline: new Date(Date.now() + 90 * 864e5), source: 's', source_url: url, source_priority: 1, published_at: new Date(), relevance_score: 50, is_active: true, is_featured: false };
    await save.saveRows(createStore(database), [row]);
    const after = await database.query('SELECT is_active FROM scholarships WHERE id = $1', [rows[0].id]);
    assert.equal(after.rows[0].is_active, false);
  });

  it('R09: khóa chống trùng không rỗng và không gộp hai chương trình khác nhau', async () => {
    const { dedupKey } = await import('~/ingestion/toRow.js');
    assert.notEqual(dedupKey('Fully Funded Scholarships 2026'), '');
    assert.notEqual(dedupKey('MEXT 2027 - University Recommendation'), dedupKey('MEXT 2027 - Embassy Recommendation'));
  });

  it('R10: tìm kiếm có dấu phẩy và ngoặc không 500', async () => {
    const { default: app } = await import('~/app.js');
    const server = app.listen(0);
    const url = `http://127.0.0.1:${server.address().port}/api/scholarships?search=${encodeURIComponent('Harvard,MIT (US)')}`;
    const response = await fetch(url);
    server.close();
    assert.equal(response.status, 200);
  });

  it('R11: CI chạy cho dev và chạy test thật', () => {
    const ci = read('.github/workflows/ci.yml');
    assert.match(ci, /\bdev\b/);
    assert.match(ci, /test:contract/);
    assert.match(ci, /test:ingestion/);
  });

  it('R12: chat có trần số tin và độ dài', async () => {
    const { chatSchema } = await import('~/validations/chat.validation.js').catch(() => ({}));
    assert.ok(chatSchema, 'không có schema chat');
    const huge = { messages: Array.from({ length: 19 }, () => ({ role: 'user', content: 'x'.repeat(200000) })) };
    assert.equal(chatSchema.safeParse(huge).success, false);
  });

  it('R13: Sentry backend không gửi PII mặc định', () => {
    assert.deepEqual(matches('backend/src', /sendDefaultPii\s*:\s*true/), []);
  });
});
```

Trước khi chạy: mở `src/validations/chat.validation.js` ở HEAD; nếu tên schema khác `chatSchema`, sửa import trong test cho đúng tên và ghi lại.

- [ ] **Step 4: Chạy trên cả hai bản**

```bash
for d in base head; do resetDb $d; mkdir -p $V/$d/backend/tests/verify; cp $V/head/tests/verify/p0p1.test.mjs $V/$d/backend/tests/verify/; (cd $V/$d/backend && set -a && . $V/$d.env && set +a && DOTENV_CONFIG_PATH=$V/$d.env node --import ./register.js --test --test-force-exit tests/verify/p0p1.test.mjs > $V/p0p1-$d.log 2>&1); echo "== $d"; grep -E '✔|✖' $V/p0p1-$d.log; done
```

Expected: BASE fail R02, R04, R05, R08, R09, R10, R11, R12, R13; HEAD pass hết. Test pass ở BASE là test không tái hiện được lỗi: sửa test (không sửa code sản phẩm) cho tới khi nó phân biệt được, hoặc ghi "Chưa tái hiện".

- [ ] **Step 5: Bảng đối chiếu** trong `01-doi-chieu-phat-hien.md`: **mỗi** R01–R35 (R35 tách từng dòng của bảng cuối file), M1–M10 và từng dòng SHOULD trong `00-tong-quan.md`. Cột: `ID | mức | kết luận (Đã sửa đúng / Sửa chưa đủ / Chưa sửa / Hồi quy / Không còn áp dụng) | bằng chứng BASE | bằng chứng HEAD (file:dòng hoặc test) | việc còn lại`. Với phát hiện không có test: mở code ở dòng audit nêu và dòng tương ứng ở HEAD. Mục chỉ kiểm được trên production (rotate khóa, env, RLS cloud) ghi **Chưa xác minh**. Commit.

### Task 4: Kiểm thử vi sai (Phase 2.1)

**Files:** Create `tests/verify/seed.sql`, `corpus.mjs`, `record.mjs`, `compare.mjs`

**Interfaces:** `record.mjs <baseUrl> <out.json>` ghi `[{name,status,headers,body}]`; `compare.mjs a.json b.json` in khác biệt.

- [ ] **Step 1: `seed.sql`** (chỉ cột có ở cả hai bản)

```sql
INSERT INTO scholarships (id, title, provider, country, degree, deadline, min_gpa, min_ielts, slug, is_active, is_featured, relevance_score) VALUES
 ('00000000-0000-4000-8000-000000000001','Verify Alpha Computer Science','Org A','Japan','Master','2027-06-30',3.00,6.5,'verify-alpha',true,true,90),
 ('00000000-0000-4000-8000-000000000002','Verify Beta (Harvard, MIT)','Org B','United States','PhD','2027-03-15',NULL,NULL,'verify-beta',true,false,80),
 ('00000000-0000-4000-8000-000000000003','Verify Gamma Disabled','Org C','Germany','Bachelor','2027-01-01',2.50,6.0,'verify-gamma',false,false,10),
 ('00000000-0000-4000-8000-000000000004','Verify Delta Expired','Org D','France','Any','2020-01-01',NULL,NULL,'verify-delta',true,false,5)
ON CONFLICT DO NOTHING;
```

- [ ] **Step 2: `corpus.mjs`**

```js
const A = '00000000-0000-4000-8000-000000000001';
const GONE = '00000000-0000-4000-8000-00000000dead';
const LONG = 'x'.repeat(6000);

// as: anon | userA | userB | admin. save: lưu body.data.id vào biến để dùng ở request sau (':name').
export const CORPUS = [
  { name: 'health', method: 'GET', path: '/api/health' },
  { name: 'list', method: 'GET', path: '/api/scholarships' },
  { name: 'listComma', method: 'GET', path: '/api/scholarships?search=Harvard%2C%20MIT%20(US)' },
  { name: 'listGpa', method: 'GET', path: '/api/scholarships?min_gpa=3&min_ielts=6.5' },
  { name: 'listBadLimit', method: 'GET', path: '/api/scholarships?limit=1000&page=-1' },
  { name: 'listLongSearch', method: 'GET', path: `/api/scholarships?search=${LONG}` },
  { name: 'featured', method: 'GET', path: '/api/scholarships/featured' },
  { name: 'countries', method: 'GET', path: '/api/scholarships/countries' },
  { name: 'detailSlug', method: 'GET', path: '/api/scholarships/verify-alpha' },
  { name: 'detailMissing', method: 'GET', path: `/api/scholarships/${GONE}` },
  { name: 'detailDisabled', method: 'GET', path: '/api/scholarships/verify-gamma' },
  { name: 'registerBad', method: 'POST', path: '/api/auth/register', body: { email: 'khong-phai-email', password: '1' } },
  { name: 'loginWrong', method: 'POST', path: '/api/auth/login', body: { email: 'khongco@verify.test', password: 'Sai#123456' } },
  { name: 'loginEmpty', method: 'POST', path: '/api/auth/login', body: {} },
  { name: 'loginUpper', method: 'POST', path: '/api/auth/login', body: { email: 'USERA@VERIFY.TEST', password: 'Verify#12345' } },
  { name: 'meAnon', method: 'GET', path: '/api/auth/me' },
  { name: 'me', as: 'userA', method: 'GET', path: '/api/auth/me' },
  { name: 'sessions', as: 'userA', method: 'GET', path: '/api/auth/sessions' },
  { name: 'forgotKnown', method: 'POST', path: '/api/auth/forgotPassword', body: { email: 'usera@verify.test' } },
  { name: 'forgotUnknown', method: 'POST', path: '/api/auth/forgotPassword', body: { email: 'ai@verify.test' } },
  { name: 'resetBad', method: 'POST', path: '/api/auth/resetPassword', body: { token: 'sai', password: 'Verify#12345' } },
  { name: 'badJson', method: 'POST', path: '/api/auth/login', raw: '{', headers: { 'content-type': 'application/json' } },
  { name: 'badOrigin', method: 'POST', path: '/api/auth/login', headers: { origin: 'https://evil.test' }, body: {} },
  { name: 'preflight', method: 'OPTIONS', path: '/api/auth/login', headers: { origin: 'http://localhost:5173', 'access-control-request-method': 'POST' } },
  { name: 'profileEmpty', as: 'userA', method: 'GET', path: '/api/profile' },
  { name: 'profileSave', as: 'userA', method: 'PUT', path: '/api/profile', body: { gpa: 3.5, english_level: 'IELTS 7.0', target_country: 'Japan', target_major: 'Computer Science', target_degree: 'Master' } },
  { name: 'profileGpa10', as: 'userB', method: 'PUT', path: '/api/profile', body: { gpa: 8.5, gpa_scale: 10 } },
  { name: 'profileLong', as: 'userA', method: 'PUT', path: '/api/profile', body: { bio: LONG } },
  { name: 'recommend', as: 'userA', method: 'POST', path: '/api/recommend', body: {} },
  { name: 'recommendNoProfile', as: 'userB', method: 'POST', path: '/api/recommend', body: {} },
  { name: 'savedAdd', as: 'userA', method: 'POST', path: '/api/saved', body: { scholarship_id: A } },
  { name: 'savedDup', as: 'userA', method: 'POST', path: '/api/saved', body: { scholarship_id: A } },
  { name: 'savedList', as: 'userA', method: 'GET', path: '/api/saved' },
  { name: 'savedAnon', method: 'GET', path: '/api/saved' },
  { name: 'appCreate', as: 'userA', method: 'POST', path: '/api/applications', body: { scholarship_id: A }, save: 'app' },
  { name: 'appList', as: 'userA', method: 'GET', path: '/api/applications' },
  { name: 'appGet', as: 'userA', method: 'GET', path: '/api/applications/:app' },
  { name: 'appGetIdor', as: 'userB', method: 'GET', path: '/api/applications/:app' },
  { name: 'appBadId', as: 'userA', method: 'GET', path: '/api/applications/abc' },
  { name: 'appChecklist', as: 'userA', method: 'PATCH', path: '/api/applications/:app', body: { checklist: [{ title: 'SOP', done: true }] } },
  { name: 'appBadStatus', as: 'userA', method: 'PATCH', path: '/api/applications/:app', body: { status: 'accepted' } },
  { name: 'appHugeNotes', as: 'userA', method: 'PATCH', path: '/api/applications/:app', body: { notes: 'x'.repeat(20000) } },
  { name: 'appDeleteIdor', as: 'userB', method: 'DELETE', path: '/api/applications/:app' },
  { name: 'docsList', as: 'userA', method: 'GET', path: '/api/documents' },
  { name: 'docsAnon', method: 'GET', path: '/api/documents' },
  { name: 'notifications', as: 'userA', method: 'GET', path: '/api/notifications' },
  { name: 'notificationsReadAll', as: 'userA', method: 'PATCH', path: '/api/notifications/readAll' },
  { name: 'chatEmpty', as: 'userA', method: 'POST', path: '/api/chat', body: { messages: [] } },
  { name: 'chat', as: 'userA', method: 'POST', path: '/api/chat', body: { messages: [{ role: 'user', content: 'học bổng Nhật' }] } },
  { name: 'chatHistory', as: 'userA', method: 'GET', path: '/api/chat/history' },
  { name: 'news', method: 'GET', path: '/api/news', shapeOnly: true },
  { name: 'adminStatsUser', as: 'userA', method: 'GET', path: '/api/admin/stats' },
  { name: 'adminStats', as: 'admin', method: 'GET', path: '/api/admin/stats' },
  { name: 'adminUsers', as: 'admin', method: 'GET', path: '/api/admin/users?status=active&limit=50' },
  { name: 'adminCreateBad', as: 'admin', method: 'POST', path: '/api/admin/scholarships', body: { title: 'thiếu trường' } },
  { name: 'adminCreate', as: 'admin', method: 'POST', path: '/api/admin/scholarships', body: { title: 'Verify Created', provider: 'p', country: 'UK', degree: 'Master', deadline: '2027-03-01T17:00:00.000Z' }, save: 'created' },
  { name: 'adminPatchEmpty', as: 'admin', method: 'PATCH', path: '/api/admin/scholarships/:created', body: {} },
  { name: 'adminDelete', as: 'admin', method: 'DELETE', path: '/api/admin/scholarships/:created' },
  { name: 'notFound', method: 'GET', path: '/api/khongco' },
  { name: 'apiDocs', method: 'GET', path: '/api-docs/', shapeOnly: true },
  { name: 'logout', as: 'userA', method: 'POST', path: '/api/auth/logout' },
  { name: 'meAfterLogout', as: 'userA', method: 'GET', path: '/api/auth/me' },
];
```

- [ ] **Step 3: Phủ endpoint.** So `corpus.mjs` với `routes-head.txt`; route chưa có ca nào (upload, endSession, markRead một thông báo, admin users/:id, role, status, featured, stats/chart, saved delete, application delete của chủ…) thì **thêm ca hợp lệ + ca sai quyền** vào `CORPUS` theo đúng mẫu trên. Ghi bảng phủ `route → tên ca` vào `02-hoi-quy.md`.

- [ ] **Step 4: `record.mjs`**

```js
import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { CORPUS } from './corpus.mjs';

const [baseUrl, outFile] = process.argv.slice(2);
const PASSWORD = 'Verify#12345';
const HEADERS = ['content-type', 'access-control-allow-origin', 'access-control-allow-credentials', 'cache-control', 'x-content-type-options', 'strict-transport-security', 'content-security-policy', 'x-frame-options'];

function client() {
  const jar = new Map();
  return async function request({ method, path, body, raw, headers = {} }) {
    const init = { method, headers: { ...headers } };
    if (jar.size) init.headers.cookie = [...jar].map(([k, v]) => `${k}=${v}`).join('; ');
    if (body !== undefined) { init.headers['content-type'] = 'application/json'; init.body = JSON.stringify(body); }
    if (raw !== undefined) init.body = raw;
    const response = await fetch(`${baseUrl}${path}`, init);
    const cookies = response.headers.getSetCookie();
    for (const line of cookies) { const [pair] = line.split(';'); const i = pair.indexOf('='); jar.set(pair.slice(0, i), pair.slice(i + 1)); }
    const text = await response.text();
    let parsed;
    try { parsed = JSON.parse(text); } catch { parsed = { text: text.slice(0, 200) }; }
    const kept = Object.fromEntries(HEADERS.filter((h) => response.headers.has(h)).map((h) => [h, response.headers.get(h)]));
    const cookieFlags = cookies.map((line) => line.replace(/=[^;]*/, '=<v>').replace(/Expires=[^;]+/i, 'Expires=<d>')).sort();
    return { status: response.status, headers: kept, cookieFlags, body: parsed };
  };
}

const clients = { anon: client(), userA: client(), userB: client(), admin: client() };
const sql = (text) => execFileSync('psql', ['-h', '127.0.0.1', '-p', '54322', '-U', 'postgres', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1', '-qc', text], { env: { ...process.env, PGPASSWORD: 'postgres' } });

for (const name of ['userA', 'userB', 'admin']) {
  const body = { email: `${name.toLowerCase()}@verify.test`, password: PASSWORD, full_name: name };
  await clients[name]({ method: 'POST', path: '/api/auth/register', body });
}
sql("UPDATE users SET role='admin' WHERE email='admin@verify.test'");
await clients.admin({ method: 'POST', path: '/api/auth/login', body: { email: 'admin@verify.test', password: PASSWORD } });

const saved = {};
const results = [];
for (const spec of CORPUS) {
  const path = spec.path.replace(/:(\w+)/g, (_, key) => saved[key] ?? '00000000-0000-4000-8000-00000000dead');
  const result = await clients[spec.as ?? 'anon']({ ...spec, path });
  if (spec.save) saved[spec.save] = result.body?.data?.id;
  results.push({ name: spec.name, shapeOnly: Boolean(spec.shapeOnly), ...result });
}
writeFileSync(outFile, JSON.stringify(results, null, 2));
process.stdout.write(`ghi ${results.length} ca vào ${outFile}\n`);
```

- [ ] **Step 5: `compare.mjs`**

```js
import { readFileSync } from 'node:fs';

const [fileA, fileB] = process.argv.slice(2);
const NOISE = [
  [/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/gi, '<uuid>'],
  [/\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:?\d{2})?/g, '<time>'],
  [/eyJ[\w-]+\.[\w-]+\.[\w-]+/g, '<jwt>'],
  [/token=[^&"]+/g, 'token=<t>'],
];

const clean = (value) => (typeof value === 'string' ? NOISE.reduce((text, [pattern, mark]) => text.replace(pattern, mark), value) : value);
const shape = (value) => {
  if (Array.isArray(value)) return value.length ? [shape(value[0])] : [];
  if (value && typeof value === 'object') return Object.fromEntries(Object.keys(value).sort().map((k) => [k, shape(value[k])]));
  return typeof value;
};

function diff(a, b, at, out) {
  const objects = a && b && typeof a === 'object' && typeof b === 'object';
  if (!objects) { if (clean(a) !== clean(b)) out.push(`${at}: ${JSON.stringify(clean(a))} → ${JSON.stringify(clean(b))}`.slice(0, 240)); return; }
  for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) diff(a[key], b[key], `${at}.${key}`, out);
}

const left = JSON.parse(readFileSync(fileA, 'utf8'));
const right = new Map(JSON.parse(readFileSync(fileB, 'utf8')).map((r) => [r.name, r]));
let changed = 0;
for (const a of left) {
  const b = right.get(a.name);
  const out = [];
  diff(a.status, b?.status, 'status', out);
  diff(a.headers, b?.headers, 'headers', out);
  diff(a.cookieFlags, b?.cookieFlags, 'cookies', out);
  diff(a.shapeOnly ? shape(a.body) : a.body, b?.shapeOnly ? shape(b.body) : b?.body, 'body', out);
  if (out.length) { changed += 1; process.stdout.write(`\n## ${a.name}\n${out.slice(0, 25).join('\n')}\n`); }
}
process.stdout.write(`\n${changed}/${left.length} ca có khác biệt\n`);
```

- [ ] **Step 6: Chạy** (cùng seed, mỗi bản trên DB đúng schema của nó; chạy BASE hai lần để đo nhiễu)

```bash
source $V/db.sh
record() { d=$1; resetDb $d; $PSQL -f $V/head/tests/verify/seed.sql; mkdir -p $V/$d/backend/tests/verify; cp $V/head/tests/verify/serve.mjs $V/$d/backend/tests/verify/
  (cd $V/$d/backend && set -a && . $V/$d.env && set +a && DOTENV_CONFIG_PATH=$V/$d.env VERIFY_PORT=4001 node --import ./register.js tests/verify/serve.mjs > $V/serve-$d.log 2>&1 &)
  until nc -z localhost 4001; do :; done
  node $V/head/tests/verify/record.mjs http://localhost:4001 $2; pkill -f 'tests/verify/serve.mjs'; }
record base $V/diff-base.json; record base $V/diff-base2.json; record head $V/diff-head.json
node $V/head/tests/verify/compare.mjs $V/diff-base.json $V/diff-base2.json
node $V/head/tests/verify/compare.mjs $V/diff-base.json $V/diff-head.json | tee $V/head/docs/verify/evidence/differential.txt
```

Expected: BASE so BASE: 0 khác biệt (nếu khác, bổ sung `NOISE` cho tới khi hết nhiễu rồi chạy lại cả ba).

- [ ] **Step 7: Phân loại từng khác biệt** trong `02-hoi-quy.md`: `ca | khác biệt | phân loại (có chủ ý C## / hồi quy / cải thiện ngoài kế hoạch / không xác định) | cách tái hiện (curl) | P0–P3 | S/M/L`. "Có chủ ý" phải trỏ đúng mã C## và diff code gây ra nó. Chạy thêm một lần với `NODE_ENV=production` trong cả hai file env để so cờ cookie (`Secure`, `SameSite`) và thông báo lỗi. Commit.

### Task 5: Đặc tả hàm thuần (Phase 2.2)

**Files:** Create `tests/verify/golden.mjs`

- [ ] **Step 1: `golden.mjs`**

```js
// Chạy từ backend/ của từng bản: node --import ./register.js --experimental-test-module-mocks tests/verify/golden.mjs > out.json
import { mock } from 'node:test';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const src = (file) => pathToFileURL(path.resolve('src', file)).href;
const NOW = new Date('2026-11-08T00:00:00Z');
const state = { profile: null, scholarships: [] };
const model = {
  findProfileByUserId: async () => state.profile,
  findActiveScholarships: async () => state.scholarships,
  findCandidates: async () => state.scholarships,
  findByIds: async (ids) => state.scholarships.filter((s) => ids.includes(s.id)),
};
mock.module(src('models/recommend.model.js'), { defaultExport: model });
if (readFileSync('src/services/recommend.service.js', 'utf8').includes('gemini')) {
  const passthrough = async (_profile, top) => top;
  mock.module(src('services/gemini.service.js'), { defaultExport: { enrichRecommendations: passthrough }, namedExports: { enrichRecommendations: passthrough } });
}

const { dedupKey, cleanTitle } = await import(src('ingestion/toRow.js'));
const { extractInfo, parseDeadline } = await import(src('ingestion/extract.js'));
const { findCountry, countryFromSlug } = await import(src('ingestion/countries.js'));
const { scorePost } = await import(src('ingestion/score.js'));
const { daysBetween, milestoneFor } = await import(src('utils/deadline.js'));
const { extractIeltsScore } = await import(src('utils/helpers.js'));
const { profileUpdateSchema } = await import(src('validations/profile.validation.js'));
const { default: recommendService } = await import(src('services/recommend.service.js'));

const attempt = async (fn) => { try { return await fn(); } catch (error) { return { threw: error.code ?? error.message }; } };
const post = (title, contentText, signals = []) => ({ sourceName: 's', priority: 1, externalId: '1', title, link: 'https://x.test/a', publishedAt: new Date('2026-10-20T00:00:00Z'), excerpt: 'e', contentText, categories: [], signals });

const TITLES = ['Swedish Institute Scholarship 2027 | Fully Funded', 'Swedish Institute Scholarships 2026/2027', 'MEXT 2027 - University Recommendation', 'MEXT 2027 - Embassy Recommendation', 'Học bổng Chính phủ Đức 2027', 'Fully Funded Scholarships 2026', "Master's Scholarship - Apply by December 1, 2026"];
const POSTS = [
  post("Master's Scholarship in Japan", 'Deadline: 15 January 2027\nStudy in: Japan\nIELTS 6.5, GPA 3.2'),
  post('Global Scholarship', 'Open to Master and PhD students. Study in: Germany'),
  post('PhD Fellowship 2027', 'Applications close March 3, 2027. Host country: United Kingdom'),
  post('Scholarship', 'No deadline mentioned.'),
];
const DEADLINES = ['2026-11-15', '2026-11-15T00:00:00', '2026-11-14T17:00:00Z', '2026-11-08', '2026-11-01', null];
const ENGLISH = ['IELTS 7.0', 'ielts 6', 'TOEFL iBT 100', 'B2', '', null, 'IELTS 11'];
const GPAS = [{ gpa: 3.5 }, { gpa: 4.5 }, { gpa: 8.5, gpa_scale: 10 }, { gpa: 4.2, gpa_scale: 5 }, { gpa: null }, { gpa: -1 }];

const scholarship = (id, extra) => ({ id, title: `S${id}`, provider: 'P', country: 'Japan', degree: 'Master', field_of_study: 'Computer Science', min_gpa: 3, min_ielts: 6.5, deadline: '2027-06-30', intake: 'Fall 2027', summary: 'computer science research', benefits: null, requirements: null, eligibility: null, eligible_nationalities: null, max_age: null, ...extra });
state.scholarships = [scholarship('1', {}), scholarship('2', { min_gpa: null, min_ielts: null, deadline: null }), scholarship('3', { degree: 'PhD' }), scholarship('4', { eligible_nationalities: ['JP'] }), scholarship('5', { max_age: 25 }), scholarship('6', { country: 'Germany', field_of_study: 'Law' })];
const BASE_PROFILE = { gpa: 3.4, english_level: 'IELTS 7.0', target_country: 'Japan', target_major: 'Computer Science', target_degree: 'Master', bio: 'AI research', target_intake: 'Fall 2027', document_count: 1, document_types: ['cv'], nationality: 'VN', birth_year: 1995 };
const PROFILES = { full: BASE_PROFILE, gpaNull: { ...BASE_PROFILE, gpa: null }, noIelts: { ...BASE_PROFILE, english_level: null }, bachelor: { ...BASE_PROFILE, target_degree: 'Bachelor' }, sparse: { gpa: null, english_level: null }, none: null };

const out = {
  dedupKey: TITLES.map((t) => [t, dedupKey(t)]),
  cleanTitle: TITLES.map((t) => [t, cleanTitle(t)]),
  extract: await Promise.all(POSTS.map((p) => attempt(() => { const info = extractInfo(p, { now: NOW }); return { info, score: scorePost(p, info, { now: NOW }) }; }))),
  parseDeadline: POSTS.map((p) => parseDeadline(`${p.title}\n${p.contentText}`, { now: NOW })),
  country: ['Study in Japan', 'Anh', 'Mỹ', 'USA', 'United Kingdom', 'Korea', ''].map((t) => [t, findCountry(t), countryFromSlug(t.toLowerCase().replace(/\s+/g, '-'))]),
  deadline: DEADLINES.map((d) => [d, d === null ? 'null' : daysBetween('2026-11-08', d), d === null ? 'null' : milestoneFor(daysBetween('2026-11-08', d))]),
  ielts: ENGLISH.map((e) => [e, extractIeltsScore(e)]),
  profileSchema: GPAS.map((g) => { const r = profileUpdateSchema.safeParse(g); return [g, r.success, r.success ? r.data : r.error.issues.map((i) => i.path.join('.'))]; }),
  recommend: {},
};
for (const [name, profile] of Object.entries(PROFILES)) {
  state.profile = profile;
  const result = await attempt(() => recommendService.recommend('u1', 10));
  out.recommend[name] = Array.isArray(result) ? result.map((r) => ({ id: r.scholarship.id, match: r.match_score, rule: r.rule_score, semantic: r.semantic_score, blockers: r.eligibility_blockers, reasons: r.reasons })) : result;
}
process.stdout.write(`${JSON.stringify(out, null, 2)}\n`);
```

- [ ] **Step 2: Chạy và so**

```bash
for d in base head; do mkdir -p $V/$d/backend/tests/verify; cp $V/head/tests/verify/golden.mjs $V/$d/backend/tests/verify/; (cd $V/$d/backend && TZ=Asia/Ho_Chi_Minh node --env-file=$V/$d.env --import ./register.js --experimental-test-module-mocks tests/verify/golden.mjs > $V/golden-$d.json); done
diff $V/golden-base.json $V/golden-head.json | tee $V/head/docs/verify/evidence/golden.diff
for tz in UTC America/Los_Angeles; do (cd $V/head/backend && TZ=$tz node --env-file=$V/head.env --import ./register.js --experimental-test-module-mocks tests/verify/golden.mjs | diff $V/golden-head.json - && echo "$tz giống"); done
```

- [ ] **Step 3: Phân loại** mỗi đoạn diff vào `02-hoi-quy.md` (như Task 4). Khác biệt điểm gợi ý (`match`, `rule`, `semantic`) không do C13 gây ra là **hồi quy P1**. `trust score` và chuẩn hóa quốc gia theo mã: ghi "Không tồn tại ở cả hai bản" kèm `git grep -i trust` rỗng. Commit.

### Task 6: Hợp đồng dữ liệu và API (Phase 2.3)

- [ ] **Step 1: So schema**

```bash
source $V/db.sh
dump() { pg_dump -h 127.0.0.1 -p 54322 -U postgres --schema=public --schema-only --no-owner --no-privileges postgres | grep -vE '^--|^SET |^SELECT pg_catalog' > $1; }
resetDb base; dump $V/schema-base.sql; resetDb head; dump $V/schema-head.sql
diff $V/schema-base.sql $V/schema-head.sql > $V/head/docs/verify/evidence/schema.diff
```

Rà từng thay đổi: cột bị xóa / đổi kiểu / thêm NOT NULL / mất index / mất ràng buộc / kiểu thời gian.

- [ ] **Step 2: Nâng cấp từ dữ liệu BASE**

```bash
resetDb base; $PSQL -f $V/head/tests/verify/seed.sql
$PSQL <<'EOF'
INSERT INTO users (email,password_hash,full_name,role) VALUES ('Upper@Verify.test','x','u1','user'),('dup@verify.test','x','u2','user'),('DUP@verify.test','x','u3','user');
INSERT INTO profiles (user_id,gpa) SELECT id,3.5 FROM users WHERE email='Upper@Verify.test';
INSERT INTO documents (user_id,type,file_name,file_url,file_size,mime_type) SELECT id,'cv','a.pdf','http://127.0.0.1:54321/storage/v1/object/public/documents/u/a.pdf',10,'application/pdf' FROM users WHERE email='dup@verify.test';
INSERT INTO documents (user_id,type,file_name,file_url,file_size,mime_type) SELECT id,'cv','b.pdf','https://khac.test/b.pdf',10,'application/pdf' FROM users WHERE email='dup@verify.test';
UPDATE scholarships SET is_active=false, source_url='http://x/old' WHERE slug='verify-gamma';
EOF
count() { $PSQL -At -c "select 'users', count(*) from users union all select 'profiles', count(*) from profiles union all select 'documents', count(*) from documents union all select 'scholarships', count(*) from scholarships"; }
count > $V/count-before.txt
(cd $V/head/backend && node --env-file=$V/head.env scripts/migrate.js --env=.env.none && node --env-file=$V/head.env scripts/migrate.js --env=.env.none)
count > $V/count-after.txt; diff $V/count-before.txt $V/count-after.txt && echo "không mất dòng"
$PSQL -c "select email from users order by 1" -c "select file_url, storage_path from documents order by 1" -c "select slug,is_active,admin_locked_at is not null locked,degree_source from scholarships order by 1" -c "select indexname from pg_indexes where indexname ilike '%email%'"
```

Expected: lần migrate thứ hai "0 migration chưa áp"; số dòng không đổi; email không trùng đổi sang chữ thường; cặp trùng `dup` giữ nguyên và **không** có index unique `lower(email)` (ghi là rủi ro); document URL lạ có `storage_path` NULL.

- [ ] **Step 3: Rollback.** Tìm script down (`ls backend/scripts/migrations | grep -i down`). Không có thì ghi "Không có rollback schema" và thử: chạy code BASE (`serve.mjs`) trên schema HEAD với corpus, ghi ca nào hỏng (đó là chi phí quay lui).

- [ ] **Step 4: Hợp đồng FE ↔ BE**

```bash
for d in base head; do grep -rhoE "api\.(get|post|put|patch|delete)\(\s*[\`'\"][^\`'\"]+" $V/$d/frontend/src/services | sed -E "s/api\.([a-z]+)\(\s*[\`'\"]/\U\1 /; s/\\\$\{[^}]+\}/:id/g" | sort -u > $V/fe-$d.txt; done
```

Mỗi lời gọi FE phải khớp một dòng `routes-<d>.txt` (method + path). Liệt kê lời gọi mồ côi và route không ai gọi. So thêm tên trường body FE gửi với zod schema của route (đọc `services/` + `helpers/to*Payload*`). Spec OpenAPI: kiểm `$ref` trong `/api-docs` trỏ tới schema tồn tại (`curl -s localhost:4001/api-docs/swagger-ui-init.js`). Ghi vào `02-hoi-quy.md`. Commit.

### Task 7: E2E (Phase 2.4)

**Files:** Create `tests/verify/e2e/package.json`, `playwright.config.js`, `flows.spec.js`

- [ ] **Step 1:** Ghi nhận: không có bộ Playwright trong repo ở cả hai bản (`git ls-files | grep -i playwright` rỗng) → phần "chạy bộ hiện có" là **Chưa có**.

- [ ] **Step 2: Cài riêng trong thư mục verify**

```bash
cd $V/head/tests/verify/e2e && npm init -y && npm i -D @playwright/test@1 && npx playwright install chromium
```

`playwright.config.js`:

```js
const { defineConfig } = require('@playwright/test');
module.exports = defineConfig({ testDir: '.', workers: 1, retries: 0, repeatEach: 3, reporter: [['list']], use: { baseURL: 'http://localhost:5173', trace: 'retain-on-failure' } });
```

- [ ] **Step 3: `flows.spec.js`** (các luồng có phần tử ổn định)

```js
const { test, expect } = require('@playwright/test');

const unique = () => `e2e${Date.now()}${Math.floor(Math.random() * 1e4)}@verify.test`;
const PASSWORD = 'Verify#12345';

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

test('đăng nhập rồi đăng xuất: không còn gọi được trang riêng tư', async ({ page }) => {
  const email = unique();
  await register(page, email);
  await page.context().clearCookies();
  await login(page, email);
  await page.goto('/applications');
  await expect(page).toHaveURL(/\/applications/);
  await page.request.post('/api/auth/logout');
  expect((await page.request.get('/api/auth/me')).status()).toBe(401);
});

test('đổi người dùng không thấy dữ liệu người trước', async ({ page }) => {
  const first = unique();
  const second = unique();
  await register(page, first);
  await page.request.post('/api/applications', { data: { scholarship_id: '00000000-0000-4000-8000-000000000001' } });
  await page.context().clearCookies();
  await register(page, second);
  await page.context().clearCookies();
  await login(page, second);
  await page.goto('/applications');
  await expect(page.getByText('Verify Alpha')).toHaveCount(0);
});

test('tìm kiếm có dấu phẩy hiện kết quả', async ({ page }) => {
  await page.goto(`/?search=${encodeURIComponent('Harvard, MIT')}`);
  await expect(page.getByText('Verify Beta')).toBeVisible();
});

test('trang gợi ý, hồ sơ, đơn, tài liệu mở được và không lỗi console', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  const email = unique();
  await register(page, email);
  for (const path of ['/recommend', '/profile', '/applications', '/saved', '/deadlines', '/compare', '/chat', '/dashboard']) {
    await page.goto(path);
    await page.waitForLoadState('networkidle');
  }
  expect(errors).toEqual([]);
});
```

- [ ] **Step 4: Chạy trên mỗi bản** (backend `serve.mjs` cổng 3001 đúng proxy vite; frontend `VITE_API_BASE_URL=/api npx vite --port 5173 --strictPort`; DB reset + seed trước mỗi bản): `npx playwright test`. Lặp 3 lần đã cấu hình (`repeatEach: 3`). Test lúc qua lúc trượt = **flaky**, ghi tỉ lệ.

- [ ] **Step 5: Luồng kiểm bằng tay với Playwright MCP** (mỗi luồng chạy 3 lần, ghi snapshot), trên cả hai bản:

| Luồng | Bước | Kết quả đúng |
|---|---|---|
| Reset password | gọi forgot → lấy link trong log server (non-production) → mở link → đặt mật khẩu mới → đăng nhập | đăng nhập được bằng mật khẩu mới; link dùng lần hai bị từ chối; phiên cũ bị thu hồi |
| Upload | ở hồ sơ, tải PDF thật; tải HTML đổi đuôi .pdf; tải file 20MB; tải rồi xóa | PDF hiện và mở được; hai ca sau bị từ chối kèm thông báo; xóa xong link không mở được |
| Application + checklist | tạo đơn → tick checklist → đổi trạng thái → tải lại trang | trạng thái và tick giữ nguyên |
| Hồ sơ + gợi ý | điền GPA, IELTS, mục tiêu → mở gợi ý | danh sách khớp điều kiện |
| Admin sửa học bổng | tạo, sửa tiêu đề, xóa số tiền | giá trị trong DB đúng |

Ghi kết quả vào `02-hoi-quy.md`. Commit.

### Task 8: Bảo mật (Phase 3)

**Files:** Create `tests/verify/authz.mjs`, `tests/verify/rls.mjs`, `docs/verify/03-bao-mat.md`

- [ ] **Step 1: Bảng quyền.** Từ `routes-head.json` và `routes-base.json`, mỗi route một dòng: `method path | auth | role | validate | limiter | thứ tự` (kèm limiter toàn cục trong `app.js`). Đánh dấu route **mất** hoặc **đổi thứ tự** middleware so với BASE (thứ tự đúng: limiter → auth → role → upload → validate → handler). Route POST/PATCH nhận body mà không có `validate` → liệt kê.

- [ ] **Step 2: `authz.mjs`**

```js
// node tests/verify/authz.mjs <baseUrl> <routes.json> — mọi route có auth phải chặn anon (401) và user thường ở route admin (403)
import { readFileSync } from 'node:fs';

const [baseUrl, routesFile] = process.argv.slice(2);
const routes = JSON.parse(readFileSync(routesFile, 'utf8'));
const FAKE = '00000000-0000-4000-8000-00000000dead';

async function call(route, cookie) {
  const url = `${baseUrl}${route.path.replace(/:\w+/g, FAKE)}`;
  const init = { method: route.method, headers: cookie ? { cookie } : {} };
  if (!['GET', 'DELETE'].includes(route.method)) { init.headers['content-type'] = 'application/json'; init.body = '{}'; }
  return (await fetch(url, init)).status;
}

const email = `authz${Date.now()}@verify.test`;
const registered = await fetch(`${baseUrl}/api/auth/register`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email, password: 'Verify#12345', full_name: 'a' }) });
const userCookie = registered.headers.getSetCookie().map((line) => line.split(';')[0]).join('; ');

let failures = 0;
for (const route of routes) {
  const guards = route.middlewares.join(' ');
  const needsAuth = /(^|\s)auth(\s|$)/.test(guards);
  const needsAdmin = guards.includes("requireRole('admin')");
  if (!needsAuth) continue;
  const anon = await call(route);
  const user = needsAdmin ? await call(route, userCookie) : null;
  const ok = anon === 401 && (!needsAdmin || user === 403);
  if (!ok) failures += 1;
  process.stdout.write(`${ok ? 'ok ' : 'SAI'} ${route.method} ${route.path} anon=${anon}${needsAdmin ? ` user=${user}` : ''}\n`);
}
process.stdout.write(`${failures} route không chặn đúng\n`);
```

Chạy với `serve.mjs` của HEAD và BASE. Route **không** có `auth` trong bảng: đọc controller, xác nhận cố ý công khai. IDOR giữa user A và B: chạy `tests/review/authz.review.test.js` (Task 3) và thêm ca corpus cho document, saved, notification, session của người khác.

- [ ] **Step 3: Cookie, CORS, helmet, CSRF, fail-fast, rate limit**

```bash
curl -si -X POST localhost:4001/api/auth/register -H 'content-type: application/json' -d '{"email":"h@verify.test","password":"Verify#12345","full_name":"h"}' | grep -iE 'set-cookie|strict-transport|content-security|x-content|x-frame' | sed -E 's/=([^;]{10,});/=<v>;/'
curl -si -X OPTIONS localhost:4001/api/auth/login -H 'origin: https://evil.test' -H 'access-control-request-method: POST' | grep -i access-control
(cd $V/head/backend && for missing in JWT_ACCESS_SECRET JWT_REFRESH_SECRET; do grep -v "^$missing=" $V/head.env > /tmp/verify-missing.env; NODE_ENV=production DOTENV_CONFIG_PATH=/tmp/verify-missing.env timeout 10 node --env-file=/tmp/verify-missing.env --import ./register.js src/server.js; echo "$missing → exit=$?"; done)
```

Lặp lệnh đầu với `NODE_ENV=production`. Kiểm `COOKIE_SAME_SITE=none` thì `checkOrigin` còn chặn Origin lạ. Rate limit (`NODE_ENV=production`): sai mật khẩu 6 lần cho email A → 429; email B cùng IP vẫn đăng nhập và đăng ký được.

- [ ] **Step 4: Upload.** Chạy `upload.review.test.js` (Task 3) và thêm bằng `curl -F`: tên `../../x.pdf`, `%2e%2e%2f.pdf`, file rỗng, PNG đổi đuôi `.pdf`, 11MB. Kiểm `SELECT public FROM storage.buckets WHERE id='documents'` = false và `curl` URL công khai của object trả 4xx; link ký hết hạn đúng thời gian.

- [ ] **Step 5: `rls.mjs`** (kiểm chính sách thật, không đọc file SQL)

```js
import { execFileSync } from 'node:child_process';

const { SUPABASE_URL: url, SUPABASE_ANON_KEY: key } = process.env;
const psql = (text) => execFileSync('psql', ['-h', '127.0.0.1', '-p', '54322', '-U', 'postgres', '-d', 'postgres', '-Atc', text], { env: { ...process.env, PGPASSWORD: 'postgres' }, encoding: 'utf8' }).trim().split('\n').filter(Boolean);
const headers = { apikey: key, authorization: `Bearer ${key}`, 'content-type': 'application/json', prefer: 'return=representation' };

const tables = psql("select tablename || ' rls=' || rowsecurity from pg_tables where schemaname='public' order by 1");
process.stdout.write(`${tables.join('\n')}\npolicies:\n${psql("select tablename||' '||policyname||' '||cmd||' '||array_to_string(roles,',') from pg_policies where schemaname='public'").join('\n') || '(không có)'}\n`);
for (const line of tables) {
  const table = line.split(' ')[0];
  const read = await fetch(`${url}/rest/v1/${table}?limit=1`, { headers });
  const rows = read.ok ? (await read.json()).length : 0;
  const write = await fetch(`${url}/rest/v1/${table}`, { method: 'POST', headers, body: '{}' });
  const remove = await fetch(`${url}/rest/v1/${table}?id=not.is.null`, { method: 'DELETE', headers });
  const removed = remove.ok ? (await remove.json().catch(() => [])).length : 0;
  process.stdout.write(`${table}: đọc=${read.status}/${rows} ghi=${write.status} xóa=${remove.status}/${removed}\n`);
}
```

Chạy trên DB đã seed của mỗi bản. Đạt khi: mọi bảng `rls=true`, anon đọc 0 dòng, ghi 4xx, xóa 0 dòng.

- [ ] **Step 6: Quét**

```bash
(cd $V/head/backend && npm audit --json > $V/audit-be.json; cd ../frontend && npm audit --json > $V/audit-fe.json)
docker run --rm -v $REPO:/repo:ro -v $V:/out zricethezav/gitleaks:latest git /repo --redact --log-opts="$(git -C $V/head rev-parse HEAD)" --report-format json --report-path /out/gitleaks.json; echo exit=$?
jq -r '.[] | "\(.RuleID) \(.File):\(.StartLine) commit=\(.Commit[0:7])"' $V/gitleaks.json | sort -u
docker run --rm -v $V/head:/src:ro semgrep/semgrep semgrep scan --metrics=off --config p/javascript --config p/nodejs --config p/security-audit --exclude node_modules --exclude tests /src > $V/semgrep.txt 2>&1
cd $V/head/tests/verify && npm init -y >/dev/null && npm i -D eslint@8 eslint-plugin-security@1 && npx eslint --no-eslintrc --env node,es2022 --parser-options=sourceType:module,ecmaVersion:2023 --plugin security --rule 'security/detect-unsafe-regex: warn' --rule 'security/detect-non-literal-fs-filename: warn' --rule 'security/detect-object-injection: warn' --rule 'security/detect-non-literal-regexp: warn' --rule 'security/detect-child-process: warn' --resolve-plugins-relative-to . "$V/head/backend/src/**/*.js"
```

(gitleaks có thể cần mount cả repo chính vì worktree trỏ `.git` ra ngoài — lệnh trên mount `$REPO`.) Mỗi phát hiện: xác minh thật hay giả, ghi **vị trí + loại**, không ghi giá trị. Việc rotate: không kiểm được từ đây → "Chưa xác minh (cần người giữ Supabase)". Tool nào lỗi (không tải được image, không có mạng) ghi "chưa chạy" kèm lý do.

- [ ] **Step 7: Logging và lỗi.** `grep -rnE "console\.|logger\." backend/src | grep -iE "email|password|token|secret|cookie|body|req\."`; xem `utils/sentry`/`scrubSentryEvent` hai phía. Ở `NODE_ENV=production`, gọi các ca gây lỗi (JSON hỏng, UUID sai, DB tắt bằng `docker pause` container DB rồi `unpause`) và kiểm body không có stack, SQL, tên bảng, đường dẫn file. Viết `03-bao-mat.md` kèm kết luận. Commit.

### Task 9: Chất lượng cấu trúc (Phase 4)

**Files:** Create `tests/verify/importGraph.mjs`, `docs/verify/04-cau-truc.md`

- [ ] **Step 1: Trùng lặp, mã chết** (chạy cho `base` và `head`)

```bash
for d in base head; do cd $V/$d; for part in backend frontend; do npx -y jscpd@4 $part/src --min-tokens 50 --reporters console --silent --ignore "**/*.test.js" > $V/jscpd-$d-$part.txt; tail -8 $V/jscpd-$d-$part.txt; (cd $part && npx -y knip@5 --no-progress --reporter compact > $V/knip-$d-$part.txt 2>&1; npx -y depcheck@1 > $V/depcheck-$d-$part.txt 2>&1); done; done
```

Mỗi mục "không dùng" của knip: kiểm tay bằng grep (route tự nạp, job tự nạp, import động là dương tính giả).

- [ ] **Step 2: `importGraph.mjs`**

```js
// node tests/verify/importGraph.mjs <thưMụcSrc> <be|fe>
import { readdirSync, readFileSync, statSync, existsSync } from 'node:fs';
import path from 'node:path';

const root = path.resolve(process.argv[2]);
const kind = process.argv[3];
const walk = (dir) => readdirSync(dir).flatMap((n) => { const f = path.join(dir, n); return statSync(f).isDirectory() ? walk(f) : /\.(js|jsx)$/.test(n) && !/\.test\./.test(n) ? [f] : []; });
const isFile = (f) => existsSync(f) && statSync(f).isFile();
const resolve = (from, spec) => {
  if (!spec.startsWith('~/') && !spec.startsWith('.')) return null;
  const base = spec.startsWith('~/') ? path.join(root, spec.slice(2)) : path.resolve(path.dirname(from), spec);
  return [base, `${base}.js`, `${base}.jsx`, path.join(base, 'index.js'), path.join(base, 'index.jsx')].find(isFile) ?? null;
};
const files = walk(root);
const graph = new Map(files.map((f) => [f, [...readFileSync(f, 'utf8').matchAll(/(?:from\s+|import\(\s*|import\s+)['"]([^'"]+)['"]/g)].map((m) => resolve(f, m[1])).filter(Boolean)]));
const rel = (f) => path.relative(root, f);

const cycles = new Set();
const visit = (node, stack, seen) => {
  if (stack.includes(node)) { cycles.add(stack.slice(stack.indexOf(node)).map(rel).sort().join(' <-> ')); return; }
  if (seen.has(node)) return;
  seen.add(node);
  for (const next of graph.get(node) ?? []) visit(next, [...stack, node], seen);
};
const seen = new Set();
for (const f of files) visit(f, [], seen);

const RULES = kind === 'be'
  ? { routes: ['services', 'models'], controllers: ['models', 'routes'], services: ['controllers', 'routes'], models: ['services', 'controllers', 'routes'], utils: ['services', 'controllers', 'models', 'routes'] }
  : { components: ['pages'], hooks: ['pages', 'components'], services: ['pages', 'components', 'hooks'], utils: ['pages', 'components', 'hooks'] };
const violations = [];
for (const [from, targets] of graph) {
  const layer = rel(from).split(path.sep)[0];
  for (const to of targets) {
    const target = rel(to).split(path.sep)[0];
    if (RULES[layer]?.includes(target)) violations.push(`${rel(from)} → ${rel(to)}`);
    if (kind === 'be' && rel(from).startsWith('ingestion') && !rel(to).startsWith('ingestion')) violations.push(`ingestion ra ngoài: ${rel(from)} → ${rel(to)}`);
    const page = (f) => rel(f).match(/^pages\/(?:admin\/)?[^/]+/)?.[0];
    if (kind === 'fe' && page(to) && page(from) && page(from) !== page(to) && !to.endsWith('index.jsx')) violations.push(`trang import nội bộ trang khác: ${rel(from)} → ${rel(to)}`);
  }
}
const fanIn = new Map();
for (const targets of graph.values()) for (const t of targets) fanIn.set(t, (fanIn.get(t) ?? 0) + 1);
const top = [...fanIn].sort((a, b) => b[1] - a[1]).slice(0, 10).map(([f, n]) => `${n} ${rel(f)}`);
const deep = files.filter((f) => /from ['"]\.\.\/\.\.\//.test(readFileSync(f, 'utf8'))).map(rel);
process.stdout.write(JSON.stringify({ files: files.length, cycles: [...cycles], violations, fanInTop: top, deepRelative: deep }, null, 2));
```

Chạy: `for d in base head; do node $V/head/tests/verify/importGraph.mjs $V/$d/backend/src be > $V/graph-$d-be.json; node $V/head/tests/verify/importGraph.mjs $V/$d/frontend/src fe > $V/graph-$d-fe.json; done`

- [ ] **Step 3: Kích thước, độ phức tạp, nợ**

```bash
for d in base head; do cd $V/$d; git ls-files 'backend/src/**' 'frontend/src/**' | grep -vE 'test\.' | xargs wc -l | sort -rn | sed -n 2,16p; git grep -nE 'TODO|FIXME|HACK' -- backend/src frontend/src | wc -l; (cd backend && npx eslint --rule 'complexity: [warn, 10]' --rule 'max-lines-per-function: [warn, 50]' --rule 'max-params: [warn, 3]' --rule 'max-depth: [warn, 3]' src/ -f unix | grep -cE 'complexity|max-lines|max-params|max-depth'; npx eslint --rule 'complexity: [warn, 10]' src/ -f unix | grep complexity | head -10); done
```

- [ ] **Step 4: Đánh giá trừu tượng, mỗi mục có ≥1 `file:dòng` hoặc ghi "không thấy":** tham số cờ boolean trong `utils/` (`grep -rnE "\(.*(is|should|with)[A-Z]\w* = (true|false)"`); wrapper chỉ chuyển tiếp (controller/service một dòng gọi xuống); helper dùng đúng một lần (với mỗi export trong `utils/` và `helpers/`, đếm nơi import); `process.env` ngoài `configs/` (`git grep -n "process\.env" -- backend/src ':!backend/src/configs'`); biến toàn cục có trạng thái; xử lý lỗi và log (đếm `try {`, `console.` theo thư mục); module có API công khai (import sâu vào `ingestion/` từ ngoài); FE: query key khai báo rải rác (`grep -rn "queryKey" frontend/src | awk` theo chuỗi đầu), state trùng giữa Redux và Query; nêu 3 ví dụ reuse tốt và mọi ví dụ reuse giả tìm được. EventBus: `git grep -niE "eventbus|EventEmitter"` — không có thì ghi "Không tồn tại, không phải nợ".

- [ ] **Step 5: Chi phí thêm feature.** Với HEAD **và** BASE, liệt kê đúng danh sách file phải sửa (đọc code, không đoán) cho: (a) thêm endpoint `GET /api/saved/count`; (b) thêm một nguồn scraper WordPress; (c) thêm một provider LLM bên cạnh Gemini. Kết luận giảm hay tăng. Viết `04-cau-truc.md` với bảng BASE | HEAD và kết luận. Commit.

### Task 10: Test và CI (Phase 5)

**Files:** Create `tests/verify/mutate.mjs`

- [ ] **Step 1: Độ phủ trước / sau**

```bash
for d in base head; do (cd $V/$d/backend && node --env-file=$V/$d.env --import ./register.js --import ./tests/setupEnv.js --experimental-test-module-mocks --experimental-test-coverage --test tests/contracts/*.test.js tests/ingestion/*.test.js 2>&1 | grep -E 'all files|services|middlewares|ingestion' > $V/cov-$d.txt); done
```

Với HEAD thêm một lần gộp integration. Ghi file nguồn có 0% hoặc không được nạp.

- [ ] **Step 2: Test bị xóa / skip / nới lỏng**

```bash
cd $V/head
git diff --name-status -M 39be71e HEAD -- '*test*' 
git grep -nE "\.skip\(|\btodo:|\{ *skip|\bit\.todo|test\.todo|process\.exit\(0\)" HEAD -- 'backend/tests' 'frontend/src/**/*.test.js'
for f in $(git diff --name-only --diff-filter=M 39be71e HEAD -- '*.test.js' '*.test.mjs'); do echo "$f assert: $(git show 39be71e:$f | grep -c 'assert') → $(grep -c 'assert' $f)"; git diff 39be71e HEAD -- $f | grep -E '^-.*assert'; done
```

Mỗi dòng assert bị xóa: tìm assert thay thế; không có hoặc yếu hơn → ghi "nới lỏng".

- [ ] **Step 3: `mutate.mjs`** (chạy trên bản sao, không đụng worktree HEAD)

```bash
git -C $V/head worktree add --detach $V/mutant HEAD && (cd $V/mutant/backend && npm ci --silent)
```

```js
// Chạy từ $V/mutant/backend: node <đường dẫn>/mutate.mjs — mỗi đột biến phải làm ít nhất một bộ test fail
import { readFileSync, writeFileSync } from 'node:fs';
import { execSync } from 'node:child_process';

const MUTANTS = [
  ['src/middlewares/auth.js', 'if (!token) throw', 'if (false) throw', 'bỏ kiểm thiếu token'],
  ['src/middlewares/requireRole.js', 'req.user.role !== role', 'false', 'bỏ kiểm role admin'],
  ['src/models/application.model.js', ".eq('id', applicationId).eq('user_id', userId).maybeSingle()", ".eq('id', applicationId).maybeSingle()", 'IDOR đọc đơn'],
  ['src/services/recommendMatch.service.js', 'RECOMMEND_TRUSTED_DEGREE_SOURCES.includes(scholarship.degree_source)', 'false', 'không chặn bậc học'],
  ['src/services/recommendMatch.service.js', 'youngestPossibleAge > scholarship.max_age', 'false', 'không chặn tuổi'],
  ['src/services/recommendMatch.service.js', '!allowedCodes.includes(nationality)', 'false', 'không chặn quốc tịch'],
  ['src/utils/gpa.js', '(gpa / scale) * GPA_TARGET_SCALE', 'gpa', 'quên quy đổi GPA'],
  ['src/utils/deadline.js', 'HAS_TIMEZONE.test(text) ? vnToday(new Date(text)) : text.slice(0, 10)', 'text.slice(0, 10)', 'bỏ múi giờ hạn nộp'],
  ['src/ingestion/save.js', 'if (sameKey.admin_locked_at ||', 'if (', 'làm mới cả dòng admin khóa'],
];

const run = () => {
  const env = process.env.VERIFY_INTEGRATION === '1' ? ' && npm run test:integration' : '';
  try { execSync(`npm run test:contract && npm run test:ingestion${env}`, { stdio: 'pipe' }); return false; } catch { return true; }
};

for (const [file, find, replace, label] of MUTANTS) {
  const original = readFileSync(file, 'utf8');
  if (!original.includes(find)) { process.stdout.write(`KHÔNG ÁP ĐƯỢC ${label} (${file})\n`); continue; }
  writeFileSync(file, original.replace(find, replace));
  const caught = run();
  writeFileSync(file, original);
  process.stdout.write(`${caught ? 'bắt được ' : 'LỌT      '} ${label} (${file})\n`);
}
```

Chạy hai lần: không integration, rồi `set -a; . $V/head.env; set +a; DOTENV_CONFIG_PATH=$V/head.env VERIFY_INTEGRATION=1`. Mẫu "KHÔNG ÁP ĐƯỢC": đọc file, cập nhật chuỗi `find` cho đúng dòng hiện tại rồi chạy lại. Xong: `git -C $V/head worktree remove --force $V/mutant`.

- [ ] **Step 4: CI.** Đọc `.github/workflows/*.yml` ở HEAD: bộ test nào chạy, cache, matrix, phiên bản Node (so `engines`), migrate từ DB trống, `on:` phủ nhánh nào. `gh api repos/HoangAnh-ToiChoi/SchoolarsGo/branches/dev --jq .protected` (và `main`) → có chặn merge khi đỏ không. `gh pr checks <n>` cho PR đang mở. Chạy lại các bước CI trong container sạch: `docker run --rm -v $V/head:/w -w /w/backend node:20 bash -lc 'npm ci && npm run lint && npm run test:contract && npm run test:ingestion'` (và frontend).

- [ ] **Step 5:** Viết `05-test-ci.md`: kim tự tháp (số unit / integration / E2E), rủi ro chưa có test (auth, authz, chấm điểm, upload, migration, kiểm định dữ liệu pipeline), kết quả đột biến, danh sách test cần bổ sung xếp theo rủi ro. Commit.

### Task 11: Hiệu năng và vận hành (Phase 6)

- [ ] **Step 1: Bundle và Lighthouse**

```bash
for d in base head; do (cd $V/$d/frontend && npm run build:pages >/dev/null && du -sk dist && find dist/assets -name '*.js' -exec sh -c 'printf "%s %s %s\n" $(gzip -c "$1" | wc -c) $(wc -c < "$1") "$1"' _ {} \; | sort -rn | head -12 > $V/bundle-$d.txt; find dist/assets -name '*.js' | wc -l); done
(cd $V/head/frontend && npx vite preview --mode pages --port 4173 --strictPort &) ; until nc -z localhost 4173; do :; done; npx -y lighthouse@12 http://localhost:4173/SchoolarsGo/ --quiet --chrome-flags=--headless --output=json --output-path=$V/lh-head.json; jq '.categories | map_values(.score)' $V/lh-head.json
```

Lặp cho BASE (đổi worktree), 3 lần mỗi bản, lấy trung vị.

- [ ] **Step 2: Số truy vấn mỗi request và EXPLAIN**

```bash
$PSQL -c "create extension if not exists pg_stat_statements" 
probe() { $PSQL -c "select pg_stat_statements_reset()" >/dev/null; curl -s -o /dev/null -b $V/cookie.txt "localhost:4001$1"; $PSQL -At -c "select coalesce(sum(calls),0) from pg_stat_statements where query !ilike '%pg_stat_statements%' and query !ilike 'set %' and query !ilike 'begin%' and query !ilike 'commit%'"; }
```

Đăng nhập (`curl -c $V/cookie.txt`), seed 500 học bổng và 50 đơn/đã lưu, rồi `probe` cho: `/api/scholarships`, `/api/scholarships/verify-alpha`, `/api/applications`, `/api/saved`, `/api/notifications`, `/api/profile`, `/api/admin/stats`, `/api/admin/users`, và `POST /api/recommend`. Số truy vấn tăng theo số dòng = N+1. `EXPLAIN (ANALYZE, BUFFERS)` cho câu tốn nhất (lấy từ `pg_stat_statements`).

- [ ] **Step 3: Tải nhẹ** (cùng máy, cùng seed, `NODE_ENV=test`): `npx -y autocannon@7 -c 10 -d 20 "http://localhost:4001/api/scholarships"` và `.../verify-alpha`, `POST /api/recommend` (kèm `-H cookie`). Ghi p50 / p97.5 / req/s / lỗi; ghi rõ nếu dính rate limit (429) thì số đo không dùng được.

- [ ] **Step 4: Vận hành.** Health khi DB dừng (`docker pause` / `unpause`) → 503; `node src/server.js` rồi `kill -TERM` khi đang có request → request xong, thoát 0. So biến môi trường code đọc (`git grep -ohE "process\.env\.[A-Z0-9_]+" -- backend/src backend/scripts | sort -u`, `import\.meta\.env\.[A-Z_]+` ở FE) với `.env.example` hai phía: thiếu, thừa, đổi tên so với BASE. Sentry FE/BE: init có điều kiện, che PII. Migration khi deploy (`railway.json`, cờ `AUTO_MIGRATE`), hạn `railway.json` 01/01/2027 (kiểm lại trên docs.railway.com), rollback. README: làm theo từ máy trống trong `docker run -it node:20`, ghi bước hỏng. ADR: `find docs -iname '*adr*'`; cấu trúc thư mục có tài liệu và còn đúng. Ghi vào `05-test-ci.md`. Commit.

### Task 12: Sẵn sàng cho AI service và thông báo thông minh (Phase 7)

**Files:** Create `docs/verify/06-san-sang-feature.md`

- [ ] **Step 1: Bảng đánh giá**, mỗi dòng `Sẵn sàng / Cần sửa trước / Chưa có` + bằng chứng:

| Hạng mục | Kiểm ở đâu |
|---|---|
| Điểm tích hợp LLM duy nhất | `git grep -nE "generateContent|openai|fetch\(['\"]https" -- backend/src` |
| Model qua config | `configs/gemini.config.js`, `.env.example` |
| Timeout / hủy request | `gemini.service.js`, `utils/withTimeout.js`, nơi gọi |
| Retry / fallback | `ingestion/aiExtract.js`, `cvExtract.service.js` |
| Đo token / chi phí | tìm `usageMetadata`, `usage` |
| Rate limit theo user | `middlewares/rateLimiter.js` (khóa theo user hay IP; lưu RAM hay chung) |
| Kiểm schema đầu ra | zod/parse sau khi gọi model |
| Chỗ nối RAG | `docs/rankContract.md` so với `recommend.service.js` |
| Embedding / pgvector / index | `git grep -niE "vector|embedding" -- backend` và `\dx` trên DB |
| Khóa loại trùng, idempotent | `toRow.js` `dedupKey`, unique index, chạy `ingestion` hai lần với store giả |
| Staging / trust score / ghi nguồn | schema `scholarships`, `ingestion_runs` |
| Job định kỳ | `jobs/`, `.github/workflows/ingest.yml` |
| Không gửi trùng khi nhiều instance | unique index trên `notifications`; chạy `refreshUserReminders` song song 2 lần |
| Hàng đợi / retry email | `configs/mail*`, nơi gọi `sendMail` |
| Múi giờ người dùng, tần suất, opt-out | cột ở `users` / `profiles` |

- [ ] **Step 2: Model còn được hỗ trợ không.** Lấy tên model thật trong config và `.env.example`; tra tài liệu chính thức (`ai.google.dev/gemini-api/docs/models` và trang deprecations) bằng web, ghi URL và ngày. Có dùng embedding thì đối chiếu số chiều với cột; không có thì "Chưa có".

- [ ] **Step 3:** Commit.

### Task 13: Báo cáo cuối và dừng (Phase 8)

- [ ] **Step 1: Đầu mỗi file báo cáo**

```markdown
# <tên>
BASE_REF: 39be71e · HEAD_REF: <sha> · Ngày chạy: <yyyy-mm-dd>
Công cụ chưa chạy được: <tên — lý do> (hoặc "không")
Kết luận trục: Đạt | Đạt có điều kiện | Không đạt — <lý do một câu>
```

- [ ] **Step 2: `00-ket-luan.md` (một trang):** GO / GO CÓ ĐIỀU KIỆN / NO-GO kèm điều kiện kiểm được; bảng điểm 1–5 cho: đối chiếu phát hiện, bảo toàn hành vi, bảo mật, cấu trúc, test/CI, hiệu năng/vận hành, sẵn sàng AI (mỗi điểm một dòng lý do); top 10 rủi ro còn lại (P, tác động, bằng chứng). Quy tắc chấm: còn P0 mở hoặc hồi quy P1 chưa giải thích → không được GO.

- [ ] **Step 3: `07-viec-con-lai.md`:** bảng `việc | tác động (1–5) | chi phí (S/M/L) | tiêu chí hoàn thành đo được | test cần có`, xếp theo tác động chia chi phí, chia đợt ≤ 3 ngày.

- [ ] **Step 4: Cuối `00-ket-luan.md`:** (a) 5 quyết định nhóm cần chốt ngay; (b) thông tin còn thiếu (env production, nhánh deploy, số instance, dữ liệu thật, việc rotate khóa); (c) việc cần người thật kiểm tay (email SMTP thật, Storage trên Supabase cloud, RLS cloud, cookie trên domain Vercel + Railway, chất lượng trích CV bằng Gemini thật). Luồng thanh toán: không tồn tại.

- [ ] **Step 5: Tự kiểm báo cáo:** mọi dòng "Đã sửa đúng" có bằng chứng; `grep -rniE "ổn|looks good" docs/verify` không còn kết luận chung chung; `grep -rnE "eyJ[\w-]{20,}|PG_PASSWORD=[^<]" docs/verify tests/verify` rỗng (không dính secret). Commit trên `verify/post-refactor`, **không push**.

- [ ] **Step 6: Dọn và dừng**

```bash
cd $HOME/sgVerify/db && npx supabase stop --no-backup
cd /Users/hosynguyen/SchoolarsGo && git worktree remove --force $HOME/sgVerify/base && npx supabase start
git status --short   # chỉ còn các file docs/plans chưa track
```

Giữ `$V/head` để nhóm đọc báo cáo. Trình bày `00-ket-luan.md`, rồi **DỪNG chờ nhóm duyệt. Không tự sửa.**
