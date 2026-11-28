# Chạy tiếp kiểm định sau refactor — thiết kế

Ngày chốt: 2026-11-29. Bổ sung cho `docs/plans/verifyPostRefactor.md` (13 task, Phase 0–8); mọi ràng buộc chung (Global Constraints 1–12) của kế hoạch đó vẫn áp dụng.

## Bối cảnh

- Lần chạy trước dừng giữa chừng trên nhánh `verify/post-refactor` (worktree `$HOME/sgVerify/head`, chưa push), so `BASE_REF = 39be71e` với `HEAD_REF = 4b29a83`.
- Đã xong: Task 1, 2, 5, 9, 12, rà bảo mật tĩnh, kiểm dữ liệu (`docs/verify/00, 02, 03, 04, 05, 06`, `nhatKy.md`).
- Từ đó `dev` lên `c6c42bc` (#73: 7 file, +76/−3) và `fix/preProd` chưa merge (11 file, +170/−14: upload, rate limit, migration 015, khóa migrate).
- Repo chưa có bộ Playwright / E2E.

## Quyết định đã chốt

| Câu hỏi | Chốt |
|---|---|
| Việc cần làm | Chạy tiếp kế hoạch cũ, không viết lại |
| `HEAD_REF` mới | `dev` (`c6c42bc`) + `fix/preProd`. `fix/preProd` (`341f6ae`) đã chứa `c6c42bc` nên không cần gộp: `HEAD_REF = 341f6ae` |
| Phạm vi | Theo rủi ro: làm đủ Task 3, 8, 4, 6, 10, 13; rút gọn Task 7 và 11 |
| Cách chuyển kết quả | Merge vào nhánh `verify/post-refactor` đang có (cách A) |
| Cách chạy | Mỗi task một agent con; người điều phối rà bằng chứng giữa các task |

## Phần 1. Chuyển sang HEAD mới (Task 1')

1. Trong `$HOME/sgVerify/head`, nhánh `verify/post-refactor`: `git merge --no-ff c6c42bc`, rồi `git merge --no-ff fix/preProd`. Xung đột ở file sản phẩm → dừng, hỏi nhóm.
2. Chứng minh cây sản phẩm khớp đúng bản gộp thuần `dev + fix/preProd`: diff hai cây chỉ được khác ở `tests/verify/` và `docs/verify/`. Ghi commit gộp thuần đó là `HEAD_REF` mới; `BASE_REF` giữ `39be71e`.
3. `npm ci` backend + frontend, `resetDb head` (18 migration, có 015), `baseline.sh head`, integration (kỳ vọng 84/84).
4. Chạy lại phần rẻ bị 18 file đổi ảnh hưởng: `routes.mjs` (Task 2, `auth.routes.js` đổi), `golden.mjs` (Task 5, G2 kỳ vọng về như BASE), `aiTimeout.mjs` (Task 12, kỳ vọng 504), số đo Task 9.
5. Thêm vào `evidence/intentionalChanges.md` các thay đổi hành vi mới (504 `AI_TIMEOUT`, trần quên mật khẩu theo IP, giới hạn multipart, email chữ thường) với nhãn **"đề xuất có chủ ý, chờ nhóm xác nhận"**.
6. Ghi vào `nhatKy.md`: `HEAD_REF` đổi lúc nào, vì sao, kết quả chạy lại.

## Phần 2. Thứ tự và phạm vi

| # | Task | Phạm vi |
|---|---|---|
| 1 | 3 Đối chiếu phát hiện | Mọi ID R01–R35, M1–M10: trạng thái + bằng chứng; mở rộng `tests/verify/p0p1.test.mjs`, P0/P1 fail ở BASE, pass ở HEAD |
| 2 | 8 Bảo mật động | Ma trận authz tự động cho mọi route (IDOR A↔B, user → admin, chưa đăng nhập → riêng tư); cookie; khởi động thiếu `JWT_SECRET`; rate limit; upload; RLS thật bằng anon key trên DB local; gitleaks `--redact` cả lịch sử, npm audit, semgrep; grep log |
| 3 | 4 Vi sai | Corpus mọi endpoint, cùng seed, chuẩn hóa body, phân loại từng khác biệt |
| 4 | 6 Hợp đồng dữ liệu | Migrate từ trống và nâng cấp từ dữ liệu BASE có seed; diff schema / ràng buộc / index; FE services ↔ route |
| 5 | 10 Test / CI | Coverage BASE và HEAD; test bị xóa / skip / nới assertion; đảo thử auth và chấm điểm trên bản sao (không sửa file sản phẩm); đọc `ci.yml` |
| 6 | 7 E2E (rút gọn) | Playwright cài trong `$HOME/sgVerify`, không vào `package.json` sản phẩm; smoke 3 luồng (đăng nhập / đăng xuất, tìm kiếm → chi tiết, hồ sơ → đơn), chạy 3 lần mỗi bản |
| 7 | 11 Hiệu năng (rút gọn) | Bundle BASE và HEAD; đếm query mỗi request ở endpoint chính; `.env.example` khớp code; health / shutdown. Lighthouse và tải: "Chưa xác minh" |
| 8 | 13 Báo cáo | Viết 00, 01, 02, 07; cập nhật 03–06; mỗi tệp ghi BASE, HEAD, ngày chạy, công cụ chưa chạy được và lý do |

## Phần 3. Cách chạy và kiểm soát

- Mỗi task một agent con; brief = mục task trong `verifyPostRefactor.md` + Global Constraints + "Lệnh đã sửa so với kế hoạch" trong `nhatKy.md`.
- Agent xong: người điều phối chạy lại 1–2 lệnh và mở vài `file:dòng` để rà bằng chứng, đạt thì commit local trên `verify/post-refactor`. **Không push.**
- Không sửa code sản phẩm, không đọc `.env` thật, không đụng DB cloud, không gọi Gemini / SMTP. Bước cần production → "Chưa xác minh".
- `fix/preProd` đổi giữa chừng → chạy lại Task 1' cho phần đổi.
- Theo dõi tiến độ ở work_state `verifyResume`.
- Kết thúc: liệt kê (a) 5 quyết định nhóm cần chốt, (b) thông tin còn thiếu, (c) việc cần người kiểm tay; rồi dừng, chờ nhóm duyệt.
