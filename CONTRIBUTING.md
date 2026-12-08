# Quy ước làm việc nhóm

## Nhánh
- `main` luôn chạy được. Không commit trực tiếp vào `main`.
- Mỗi việc một nhánh: `feature/ten-tinh-nang`, `fix/ten-loi`, `docs/ten-tai-lieu`.

## Commit
- Một commit là một thay đổi có ý nghĩa.
- Viết ở dạng mệnh lệnh, ngắn gọn: `Add warehouse filter`, `Fix MAE rounding`.

## Quy trình
1. `git switch main` rồi `git pull --ff-only`
2. `git switch -c feature/...`
3. Sửa code, chạy `python -m unittest -v`
4. `git add <file>`, `git commit -m "..."`
5. `git push -u origin feature/...`
6. Mở Pull Request, chờ ít nhất 1 bạn review và CI xanh, rồi merge.
7. Xoá nhánh đã merge.

## Không được làm
- Không `git push --force` lên `main`.
- Không commit `.env`, token ngrok, `ngrok-policy.yml`, thư mục `.venv/`.
- Lỡ commit thông tin nhạy cảm: **thu hồi và tạo token/mật khẩu mới ngay**. Xoá file ở commit sau không xoá nó khỏi lịch sử.
