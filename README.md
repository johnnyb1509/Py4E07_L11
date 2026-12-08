# Bài 11 · Dashboard bán hàng và chuỗi cung ứng

Dùng dashboard để trả lời hai câu hỏi: nhu cầu vài tuần tới là bao nhiêu và cần đặt thêm bao nhiêu hàng ở từng kho? Bộ dữ liệu mô phỏng gồm 104 tuần, 4 sản phẩm và 3 kho (1.248 dòng bán hàng), với một ảnh chụp tồn kho cuối kỳ. Mỗi lần khởi động tạo lại cùng một bộ dữ liệu trong SQLite, không cần tài khoản cơ sở dữ liệu.

Thứ tự học: **chạy trên máy → Git/GitHub → ngrok**.

> **Trước khi bắt đầu:** sao chép thư mục `supply-chain-dashboard` ra một chỗ **không nằm trong repository Git nào khác** (ví dụ `C:\demo\supply-chain-dashboard`). Chạy `git init` bên trong một repo khác sẽ tạo repo lồng nhau.

## 1. Chạy trên máy

Cài Python 3.10 trở lên. Mở PowerShell **bên trong thư mục `supply-chain-dashboard`**, nơi có `requirements.txt`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
python -m unittest -v
python run.py
```

macOS/Linux: dùng `source .venv/bin/activate` và `cp .env.example .env`. Trên macOS, cổng 5000 thường bị AirPlay chiếm, hãy đặt `PORT=5050` trong `.env`.

Nếu PowerShell chặn `Activate.ps1`, chạy `Set-ExecutionPolicy -Scope Process RemoteSigned` trong cửa sổ đó rồi thử lại.

- Mở [dashboard](http://127.0.0.1:5000/) và thử chọn **Cà phê → Hà Nội → 4 tuần**. So sánh kịch bản 0% và +20%. Nhu cầu dự báo tăng. Doanh thu lịch sử và MAE giữ nguyên.
- Mở [health check](http://127.0.0.1:5000/health) để kiểm tra Flask trả về `{"status":"ok"}`.
- Mở [config](http://127.0.0.1:5000/config): server cho biết tên nhóm và `SECRET_KEY` đã được đặt hay chưa, không trả về giá trị.
- Mở [API đã lọc](http://127.0.0.1:5000/api/dashboard?sku=COFFEE&warehouse=N&horizon=4&uplift=20) để đối chiếu `kpis.forecast_units` và `inventory[0].reorder` với giao diện.

## 2. Cấu trúc dự án

```text
supply-chain-dashboard/
├── .github/
│   ├── workflows/ci.yml          GitHub tự chạy test cho mỗi Pull Request
│   └── pull_request_template.md  Mẫu mô tả Pull Request
├── backend/
│   ├── app.py                    Trang HTML, /health, /config và /api/dashboard
│   ├── config.py                 Đọc biến môi trường và .env
│   ├── data.py                   Sinh dữ liệu có seed và JOIN bằng SQL
│   ├── analytics.py              KPI, tổng hợp và đề xuất đặt hàng
│   └── forecast.py               Hồi quy OLS, mô hình chuẩn và MAE
├── frontend/
│   ├── templates/                HTML do Flask kết xuất
│   └── static/                   CSS, JS và biểu đồ canvas
├── data/schema.sql               Bảng, khóa và ràng buộc
├── tests/test_app.py             Kiểm tra nhanh các endpoint
├── .env.example                  Danh sách biến cần có (commit)
├── .gitattributes                Thống nhất xuống dòng giữa các hệ điều hành
├── .gitignore                    Những thứ không đưa lên Git
├── CONTRIBUTING.md               Quy ước nhánh, commit, review
├── ngrok-policy.example.yml      Mẫu đặt mật khẩu cho link ngrok
├── requirements.txt              Thư viện cần cài
├── run.py                        Điểm khởi động: python run.py
└── README.md
```

### Dữ liệu và mô hình

- `weekly_sales` có một dòng cho mỗi **tuần × SKU × kho**. `products` cung cấp tên và giá bán cố định (VND), `warehouses` cung cấp thời gian chờ theo tuần. `inventory_snapshot` cung cấp tồn kho tại cuối tuần lịch sử cuối cùng.
- **Đã đặt** đo nhu cầu. **Đã giao** dùng để tính doanh thu và tỷ lệ đáp ứng. Doanh thu = tổng đã giao × đơn giá theo từng dòng. Tỷ lệ đáp ứng = tổng đã giao / tổng đã đặt của 12 tuần hiển thị.
- Với mỗi cặp SKU × kho, hồi quy OLS dự báo **đơn vị đặt mỗi tuần** theo xu hướng thời gian và hai thành phần sin/cos chu kỳ 52 tuần. Huấn luyện bằng 92 tuần đầu, dự báo 12 tuần cuối từ cùng một mốc và so MAE với trung bình 4 tuần ngay trước mốc. Với nhiều cặp, cộng dự báo và số thực tế theo tuần trước khi tính MAE. Sau kiểm định, huấn luyện lại trên 104 tuần để dự báo tiếp 4, 8 hoặc 12 tuần.
- Kịch bản nhân nhu cầu tương lai từng cặp với `1 + phần trăm thay đổi / 100` và làm tròn. Lượng đặt = max(0, tồn mục tiêu − tồn cuối kỳ), với tồn mục tiêu = làm tròn lên của tổng dự báo trong thời gian chờ × 1,15. Bảng giả định không có hàng đang về. Đổi kỳ hiển thị không đổi thời gian chờ từng kho.

## 3. Lưu dự án vào Git và GitHub

Dùng Git 2.28 trở lên cho hướng dẫn này. Git lưu ảnh chụp mã nguồn trong commit. Nhánh là con trỏ tới commit gần nhất trên nhánh. HEAD thường trỏ tới nhánh đang mở. GitHub lưu bản remote và hỗ trợ review qua pull request.

```powershell
git init -b main
git config user.name "Tên của bạn"
git config user.email "EMAIL_DUNG_CHO_GIT"
git status --short
git add .
git diff --cached --stat
git commit -m "Add supply-chain dashboard"
```

Trong GitHub, tạo repository trống và sao chép URL HTTPS. Đăng nhập bằng trình quản lý thông tin xác thực khi được hỏi, hoặc dùng `gh auth login` nếu đã cài GitHub CLI. Thay URL ví dụ bên dưới bằng URL thật.

```powershell
git remote add origin https://github.com/OWNER/REPO.git
git remote -v
git push -u origin main
```

`-u` đặt nhánh theo dõi cho lần push/pull tiếp theo. Khi lấy dự án đã có trên GitHub về máy mới, dùng `git clone URL_REPO` và mở thư mục vừa clone.

### Thực hành hai nhánh

1. Chạy `git switch -c feature/dashboard-title`. Đổi tiêu đề `<h1>` trong `frontend/templates/index.html`. Khởi động lại `python run.py` rồi tải lại trang để xem thay đổi.

```powershell
git diff
git add frontend/templates/index.html
git commit -m "Update dashboard title"
git switch main
git switch -c feature/docs-check
```

2. Trong nhánh thứ hai, thêm một dòng kiểm tra bộ lọc vào README. Commit thay đổi rồi quan sát hai nhánh đi từ cùng một commit.

```powershell
git add README.md
git commit -m "Add dashboard check to README"
git log --oneline --graph --decorate --all
git push -u origin feature/docs-check
git switch feature/dashboard-title
git push -u origin feature/dashboard-title
```

3. Trên GitHub, mở pull request với base `main` và compare `feature/dashboard-title`. Kiểm tra **Files changed**, chọn **Merge pull request** nếu được cấp quyền, rồi đồng bộ:

```powershell
git switch main
git pull --ff-only
git log --oneline --graph --decorate --all
```

4. Mở và merge PR cho `feature/docs-check`, rồi chạy lại `git pull --ff-only`. Ở bài tập offline, có thể dùng `git switch main` rồi `git merge feature/dashboard-title` để quan sát merge trong Git. Nếu có xung đột thực sự, xem `git status`, chọn nội dung cần giữ, kiểm tra lại ứng dụng, rồi stage và commit.

5. Sau khi push lần đầu, mở tab **Actions** trên GitHub và kiểm tra workflow `CI` chạy xanh.

### Làm việc theo nhóm

- Chủ repo vào **Settings → Collaborators** để mời thành viên. Mỗi thành viên `git clone`, tạo `.venv` và `.env` riêng.
- Vào **Settings → Rules → Rulesets**, bảo vệ `main`: bắt buộc Pull Request và CI xanh. Repo private trên gói miễn phí có thể không bật được luật này.
- Đọc [CONTRIBUTING.md](CONTRIBUTING.md).

### Tập giải quyết xung đột

Hai bạn cùng sửa dòng `<h1>` trên hai nhánh khác nhau. Merge PR thứ nhất. Ở nhánh thứ hai:

```powershell
git fetch origin
git merge origin/main
# Mở file, giữ nội dung đúng, xoá các dòng <<<<<<<  =======  >>>>>>>
git add frontend/templates/index.html
git commit
git push
```

`.gitignore` chỉ có tác dụng với file **chưa** được Git theo dõi. Tránh đưa token vào commit, API hay ảnh chụp minh chứng.


## 4. Chia sẻ qua ngrok

1. Cài [ngrok](https://ngrok.com/download), đăng ký và lấy authtoken. Chạy `ngrok version`; nếu bản cũ, chạy `ngrok update` (tài khoản miễn phí bị từ chối với lỗi `ERR_NGROK_121` khi agent quá cũ).
2. Giữ `python run.py` chạy ở cửa sổ thứ nhất. Ở cửa sổ thứ hai:

```powershell
ngrok config add-authtoken YOUR_TOKEN_HERE   # chỉ cần một lần
ngrok http 5000
```

- Dùng URL HTTPS ở dòng **Forwarding**. Mở trên điện thoại bằng dữ liệu di động. Nếu hiện trang cảnh báo và đó đúng là link của bạn, chọn **Visit Site**.
- Mở [Traffic Inspector](http://127.0.0.1:4040) để xem từng request, mã trạng thái, và **Replay** một request.
- Đặt mật khẩu cho link:

```powershell
copy ngrok-policy.example.yml ngrok-policy.yml   # rồi đổi mật khẩu
ngrok http 5000 --traffic-policy-file ngrok-policy.yml
```

- Dừng chia sẻ bằng **Ctrl+C** ở cửa sổ ngrok.

Trình duyệt gửi yêu cầu HTTPS đến ngrok. Dịch vụ ngrok chuyển tiếp qua kết nối mà agent trên máy bạn đã mở ra, rồi agent gọi `localhost:5000`. Vì vậy máy tính, `run.py` và agent phải chạy suốt buổi demo.

**An toàn:** không chạy Flask với `debug=True` khi chia sẻ; chỉ chia sẻ dữ liệu mô phỏng; không gửi authtoken cho ai.

**Gói miễn phí** (xem [bảng giới hạn](https://ngrok.com/docs/pricing-limits/free-plan-limits), con số có thể đổi): 1 GB dữ liệu ra và 20.000 request HTTP mỗi tháng, tối đa 3 endpoint, 1 tên miền dev cố định, có trang cảnh báo khi mở bằng trình duyệt.

| Lỗi | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `ERR_NGROK_8012` | App chưa chạy hoặc sai cổng | Kiểm tra `/health` trên máy trước |
| `ERR_NGROK_4018` | Chưa cài authtoken | `ngrok config add-authtoken ...` |
| `ERR_NGROK_121` | Agent quá cũ | `ngrok update` |
| `ERR_NGROK_334` | Tên miền đang được agent khác dùng | Dừng agent cũ |

### Tài liệu chính thức

- [CLI quickstart của ngrok](https://ngrok.com/docs/gateway/endpoints/agent-cli-quickstart)
- [Flask và Waitress](https://flask.palletsprojects.com/en/stable/tutorial/deploy/)
- [Nhánh trong Git](https://git-scm.com/book/en/v2/Git-Branching-Branches-in-a-Nutshell)
- [GitHub: đưa mã nguồn cục bộ lên GitHub](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
- [GitHub: tạo pull request](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request)
- [ngrok: giới hạn gói miễn phí](https://ngrok.com/docs/pricing-limits/free-plan-limits)
