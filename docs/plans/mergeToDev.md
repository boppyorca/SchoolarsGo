# Đưa các nhánh sửa lỗi vào `dev` và lên production — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mọi nhánh sửa lỗi vào `upstream/dev` đúng thứ tự, `dev` qua toàn bộ test, rồi đưa lên production an toàn.

**Architecture:** Merge qua PR trên `HoangAnh-ToiChoi/SchoolarsGo`, theo thứ tự nhánh nền trước. Production làm sau, trong một cửa sổ riêng: sao lưu → env → migration → deploy → kiểm.

**Tech Stack:** git, GitHub CLI (`gh`), Node 20, Supabase (Postgres + Storage), Railway, Vercel.

**Đã kiểm ngày 28/11/2026** (gộp thử cả 19 nhánh lên `upstream/dev` = `22aff5c`): chỉ **một** xung đột (`CLAUDE.md`, Task 6). Bản gộp: BE contract 158/158, ingestion 80/80, integration 78/78 (0 todo), `npm audit` 0, FE 136/136, lint 0 lỗi, hai bản build qua, hook test 17/17, kiểm quy ước 0 vi phạm. Integration chạy trên DB local đã có migration, chưa dựng từ trống (CI sẽ làm việc đó).

## Global Constraints

- Merge bằng **merge commit** (`--merge`). **Không squash, không rebase**: các nhánh xếp chồng lên nhau, squash sẽ làm nhánh phía trên xung đột hàng loạt.
- Mọi PR nhắm vào **`dev`**. Không merge thẳng vào `main`, không force-push `dev`.
- Người merge là người có quyền trên repo. AI chỉ chạy `gh pr merge` / `gh pr edit` khi được yêu cầu rõ.
- Không commit `.env*`, khóa API, `docs/plans/input.md`. Luôn `git add` đúng đường dẫn.
- Trong tài liệu này `R=HoangAnh-ToiChoi/SchoolarsGo`. Chạy `export R=HoangAnh-ToiChoi/SchoolarsGo` trước.

---

### Task 1: Đổi base của PR #66–#69 từ `main` sang `dev` (làm ngay)

Bốn PR này đang nhắm `main` và đều báo merge được. Merge nhầm là đưa cả chuỗi commit vào `main`.

- [ ] **Step 1: Đổi base**

```bash
export R=HoangAnh-ToiChoi/SchoolarsGo
gh pr edit 66 -R $R --base dev
gh pr edit 67 -R $R --base dev
gh pr edit 68 -R $R --base dev
gh pr edit 69 -R $R --base dev
```

- [ ] **Step 2: Kiểm không còn PR mở nào nhắm `main`**

Run: `gh pr list -R $R --base main --state open`
Expected: không có dòng nào.

### Task 2: Nền CI và tài liệu (#59, #57, #54)

- [ ] **Step 1: Merge CI**

```bash
gh pr checks 59 -R $R      # Expected: Backend, Frontend, Harness đều pass
gh pr merge 59 -R $R --merge
```

- [ ] **Step 2: Cho #57 chạy CI rồi merge** (nhánh này tạo trước khi có CI nên chưa có check)

```bash
gh pr update-branch 57 -R $R
gh pr checks 57 -R $R --watch
gh pr merge 57 -R $R --merge
```

#57 chặn production khởi động nếu secret JWT là chuỗi mẫu: env ở Task 9 phải xong trước khi code này lên `main`.

- [ ] **Step 3: Merge danh sách việc tồn đọng**

```bash
gh pr merge 54 -R $R --merge
```

### Task 3: Chuỗi nền (#60, #61, #62) và migration tự chạy

- [ ] **Step 1: Merge lần lượt, mỗi PR chờ CI xanh**

```bash
gh pr checks 60 -R $R && gh pr merge 60 -R $R --merge
gh pr checks 61 -R $R && gh pr merge 61 -R $R --merge
gh pr checks 62 -R $R && gh pr merge 62 -R $R --merge
```

- [ ] **Step 2: Mở PR cho `chore/autoMigrate` và merge**

```bash
gh pr create -R $R --base dev --head boppyorca:chore/autoMigrate \
  --title "chore: Railway chạy migration trước khi deploy khi bật AUTO_MIGRATE" \
  --body "preDeployCommand chạy migrate.js --if-auto, mặc định tắt. Bật AUTO_MIGRATE=true sau khi đã chạy tay lần đầu.

🤖 Generated with [Claude Code](https://claude.com/claude-code)"
gh pr checks boppyorca:chore/autoMigrate -R $R --watch
gh pr merge boppyorca:chore/autoMigrate -R $R --merge
```

### Task 4: Ba nhánh Đợt 2 (#63, #64, #65)

- [ ] **Step 1: Merge**

```bash
gh pr checks 63 -R $R && gh pr merge 63 -R $R --merge
gh pr checks 64 -R $R && gh pr merge 64 -R $R --merge
gh pr checks 65 -R $R && gh pr merge 65 -R $R --merge
```

Nếu một PR báo xung đột: dừng, không bấm nút giải xung đột trên web. Bản gộp thử không có xung đột ở bước này, nên có xung đột nghĩa là `dev` đã đổi so với `22aff5c`.

### Task 5: Chuỗi BE Đợt 3 (#68)

#68 mang theo cả `fix/recommendRules` và `refactor/backendConventions`, không cần mở PR riêng.

- [ ] **Step 1: Merge**

```bash
gh pr checks 68 -R $R && gh pr merge 68 -R $R --merge
```

### Task 6: Giải xung đột `CLAUDE.md` rồi merge #67 (FE)

**Files:**
- Modify: `CLAUDE.md` mục 1.4 (xóa dòng "File cũ đang vượt, tách khi sửa tới: …")

Đã chốt 28/11/2026: **bỏ cả dòng**, vì không còn file nào trong danh sách vượt ngưỡng.

#67 mang theo cả `fix/frontendResilience`.

- [ ] **Step 1: Gộp `dev` vào nhánh FE**

```bash
git fetch upstream origin
git switch refactor/frontendPages
git merge upstream/dev
```

Expected: `CONFLICT (content): Merge conflict in CLAUDE.md`, chỉ file này.

- [ ] **Step 2: Xóa cả khối xung đột**

```bash
python3 - <<'EOF'
import re
s = open('CLAUDE.md').read()
s, n = re.subn(r'<<<<<<< [^\n]*\n.*?>>>>>>> [^\n]*\n', '', s, flags=re.S)
assert n == 1, n
open('CLAUDE.md', 'w').write(re.sub(r'\n{3,}', '\n\n', s))
EOF
```

- [ ] **Step 3: Kiểm**

```bash
grep -c "File cũ đang vượt" CLAUDE.md        # Expected: 0
grep -c "^<<<<<<<\|^>>>>>>>" CLAUDE.md       # Expected: 0
cd frontend && npm ci && npm run lint && npm test && npm run build && cd ..
```

Expected: lint 0 lỗi, test 0 fail, build xong.

- [ ] **Step 4: Commit, push, merge**

```bash
git add CLAUDE.md
git status --short            # docs/plans/input.md vẫn phải ở trạng thái ?? 
git commit --no-edit
git push origin refactor/frontendPages
gh pr checks 67 -R $R --watch
gh pr merge 67 -R $R --merge
```

### Task 7: Module kéo học bổng, nguồn bậc học, form admin (#66, #69, 2 PR mới)

- [ ] **Step 1: Merge #66 rồi #69**

```bash
gh pr checks 66 -R $R && gh pr merge 66 -R $R --merge
gh pr checks 69 -R $R && gh pr merge 69 -R $R --merge
```

- [ ] **Step 2: Mở 2 PR form học bổng admin**

```bash
gh pr create -R $R --base dev --head boppyorca:fix/adminScholarshipFormUi \
  --title "fix: form học bổng admin tải bản đầy đủ, chỉ gửi trường đã đổi" \
  --body "Form sửa tải bản đầy đủ, chỉ gửi trường đã đổi. Deploy cùng fix/adminScholarshipForm.

🤖 Generated with [Claude Code](https://claude.com/claude-code)"

gh pr create -R $R --base dev --head boppyorca:fix/adminScholarshipForm \
  --title "fix: backend nhận đúng dữ liệu form học bổng của admin" \
  --body "amount nhận số, deadline nhận YYYY-MM-DD, nhận language / coverage / summary / requirements. Merge NGAY SAU bản FE.

🤖 Generated with [Claude Code](https://claude.com/claude-code)"
```

- [ ] **Step 3: Merge FE trước, BE ngay sau** (BE mới với form cũ sẽ ghi đè `requirements` bằng chuỗi rỗng)

```bash
gh pr checks boppyorca:fix/adminScholarshipFormUi -R $R --watch
gh pr merge boppyorca:fix/adminScholarshipFormUi -R $R --merge
gh pr checks boppyorca:fix/adminScholarshipForm -R $R --watch
gh pr merge boppyorca:fix/adminScholarshipForm -R $R --merge
```

### Task 8: Kiểm `dev` sau khi merge hết

- [ ] **Step 1: Không còn PR mở và đủ migration**

```bash
gh pr list -R $R --state open
git fetch upstream && git switch --detach upstream/dev
ls backend/scripts/migrations | wc -l          # Expected: 17 (000 → 016)
```

- [ ] **Step 2: Chạy toàn bộ test**

```bash
cd backend && npm ci && npm run lint && npm run test:contract && npm run test:ingestion && npm audit --omit=dev && cd ..
cd frontend && npm ci && npm run lint && npm test && npm run build && npm run build:pages && cd ..
node --test .claude/hooks/tests/*.test.mjs
```

Expected: 0 lỗi, 0 fail (tham chiếu: contract 158, ingestion 80, FE 136, hook 17).

- [ ] **Step 3: Integration trên Supabase local dựng từ trống**

Theo `docs/lab.md`: `npx supabase db reset` (xóa dữ liệu DB **local**), `npm run migrate`, `npm run test:integration`.
Expected: 78 pass, 0 fail, 0 todo.

- [ ] **Step 4: Nhờ chủ repo bật branch protection** cho `dev` và `main`: bắt buộc 4 check (Backend, Frontend, Harness, Integration). Hiện `dev` chưa được bảo vệ.

### Task 9: Chuẩn bị production (người giữ Supabase / Railway / Vercel)

Chưa đưa `dev` sang `main` cho tới khi xong task này.

- [ ] **Step 1:** Xác nhận Railway và Vercel deploy từ nhánh nào (kế hoạch này giả định là `main`). Nếu là `dev` thì phải làm Task 9 và 10 **trước** Task 3.
- [ ] **Step 2:** Railway: `NODE_ENV=production`, `JWT_ACCESS_SECRET` và `JWT_REFRESH_SECRET` là chuỗi ngẫu nhiên. Vercel: `BACKEND_URL`.
- [ ] **Step 3:** Sao lưu database (Supabase Dashboard → Database → Backups, hoặc `pg_dump`).
- [ ] **Step 4:** Kiểm dữ liệu, chỉ đọc:

```sql
SELECT DISTINCT role FROM users;
SELECT gpa_scale, count(*) FROM profiles GROUP BY 1;
SELECT lower(email), count(*) FROM users GROUP BY 1 HAVING count(*) > 1;   -- cặp trùng phải gộp tay
SELECT id FROM users WHERE email = 'admin@scholarsgo.com';                  -- có thì đổi mật khẩu hoặc khóa
```

- [ ] **Step 5:** Xem trước migration, trong `backend/`, trên `dev` mới nhất:

```bash
npm run migrate -- --env=.env.cloud --allow-remote --dry-run
```

Expected: liệt kê tối đa 17 file, không ghi gì.

### Task 10: Lên production

Làm liền một mạch: sau migration 013, code cũ mất link tải tài liệu cho tới khi bản mới chạy.

- [ ] **Step 1:** Tạm tắt lịch kéo học bổng: `gh workflow disable ingest.yml -R $R`
- [ ] **Step 2:** `npm run migrate -- --env=.env.cloud --allow-remote` — Expected: mỗi file một dấu ✓. File nào lỗi thì dừng, khôi phục từ bản sao lưu nếu cần.
- [ ] **Step 3:** Mở PR `dev` → `main`, chờ CI xanh, merge bằng merge commit:

```bash
gh pr create -R $R --base main --head dev --title "release: đưa dev lên main" --body "Migration đã chạy trên production. Xem docs/plans/mergeToDev.md.

🤖 Generated with [Claude Code](https://claude.com/claude-code)"
```

- [ ] **Step 4:** Chờ deploy xong rồi kiểm: `curl https://<backend>/api/health` → `data.db = "ok"`; `https://<domain-vercel>/api/health` cũng vậy.
- [ ] **Step 5:** Tính lại khóa chống trùng, trong `backend/`:

```bash
node --import ./register.js scripts/recomputeDedupKeys.js --env=.env.cloud --allow-remote            # xem trước
node --import ./register.js scripts/recomputeDedupKeys.js --env=.env.cloud --allow-remote --apply
```

- [ ] **Step 6:** `SELECT count(*) FROM documents WHERE storage_path IS NULL;` — khác 0 là tài liệu không có link tải.
- [ ] **Step 7:** Bật lại lịch kéo: `gh workflow enable ingest.yml -R $R`
- [ ] **Step 8:** Thử tay: đăng nhập, mở một tài liệu đã tải lên, trang gợi ý, admin sửa một học bổng.

**Quay lui:** redeploy bản trước trên Railway / Vercel **và** bật lại Public cho bucket `documents` (code cũ dùng link công khai). Các cột mới không ảnh hưởng code cũ; email đã đổi sang chữ thường thì giữ nguyên.

### Task 11: Sau khi production ổn

- [ ] **Step 1:** Railway: đặt `AUTO_MIGRATE=true`.
- [ ] **Step 2:** Trước **01/01/2027**: chuyển cấu hình khỏi `backend/railway.json` (start command, healthcheck, pre-deploy command) sang `.railway/railway.ts` hoặc Dashboard. Việc này cần kế hoạch riêng.
- [ ] **Step 3:** Cập nhật `docs/pendingWork.md`: xóa các dòng "chờ merge".
- [ ] **Step 4:** Thu hồi khóa Supabase và mật khẩu DB (đang hoãn từ 25/11/2026, xem `docs/pendingWork.md` mục 1b).
