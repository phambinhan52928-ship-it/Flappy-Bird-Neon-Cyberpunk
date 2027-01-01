# Flappy Bird V2 – Neon Cyberpunk

Flappy Bird V2 là game Python/Pygame CE với giao diện Neon Cyberpunk, coin,
skin, shop, power-up, world, achievement, statistics và save system.

## Chạy trên máy tính

Yêu cầu:

- Python 3.14 hiện tại hoặc Python 3.12/3.13 tương thích với Pygame CE.
- Pygame CE 2.5 hoặc mới hơn.

Cài dependency:

```powershell
py -3.14 -m pip install -r requirements.txt
```

Chạy:

```powershell
py -3.14 main.py
```

## Chạy Web trên localhost

Pygbag 0.9.3 được dùng để build Web. Runtime Web của template hiện dùng
CPython 3.12. Trên Windows, Python host 3.14 cần bật UTF-8 mode để
Pygbag 0.9.3 đọc source UTF-8 đúng; Python 3.12 host cũng có thể dùng.

Cài Pygbag host:

```powershell
py -3 -m pip install pygbag==0.9.3
```

Build:

```powershell
$env:PYTHONUTF8='1'
py -3 -m pygbag --build --template C:\Flappy_Bird\build\web-cache\27613e24ba16d44f2a5c88150c6d64e5.tmpl C:\Flappy_Bird
```

Chạy server thử:

```powershell
$env:PYTHONUTF8='1'
py -3 -m pygbag --template C:\Flappy_Bird\build\web-cache\27613e24ba16d44f2a5c88150c6d64e5.tmpl C:\Flappy_Bird
```

Mở:

```text
http://localhost:8000/
```

Pygbag 0.9.3 server có thể có lỗi BrowserFS CDN trên một số máy. Template
cache hiện dùng `./browserfs.min.js` để BrowserFS tải từ build hiện tại.

## Build Web cho GitHub Pages

GitHub Actions workflow tại:

```text
.github/workflows/deploy-pages.yml
```

Workflow:

1. Checkout source.
2. Cài Python 3.12 host.
3. Cài Pygbag 0.9.3.
4. Chạy Pygbag với template custom relative BrowserFS.
5. Upload `build/web` thành Pages artifact.
6. Deploy lên GitHub Pages.

Workflow tự chạy khi push lên `main` hoặc `master`, hoặc khi bấm
`Run workflow`.

## Các bước bạn cần tự làm trên GitHub

1. Tạo repository GitHub nếu chưa có.
2. Commit và push toàn bộ source cần thiết, không push `build/web`,
   `build/web`, `.venv`, `data/save.json`, `high_score.json`,
   hoặc file backup.
3. Mở repository trên GitHub → **Settings → Pages**.
4. Tại **Build and deployment**, chọn **Source: GitHub Actions**.
5. Mở **Actions**, chạy workflow `Build and deploy Flappy Bird to GitHub Pages`
   lần đầu nếu workflow chưa tự chạy.
6. Chờ job build/deploy hoàn tất.
7. Mở link Pages được workflow trả về.

Nếu repository nằm trong thư mục con, GitHub Pages URL thường là:

```text
https://<username>.github.io/<repository>/
```

Nếu repository tên `<username>.github.io`, URL thường là:

```text
https://<username>.github.io/
```

## Thư mục/file cần đưa lên GitHub

Nên đưa lên:

- `main.py`
- `settings.py`
- `requirements.txt`
- `README.md`
- `.gitignore`
- `.github/workflows/deploy-pages.yml`
- `core/`
- `objects/`
- `systems/`
- `ui/`
- `assets/` nếu sau này có tài nguyên external
- `build/web-cache/27613e24ba16d44f2a5c88150c6d64e5.tmpl` nếu muốn giữ
  template cache custom

Không nên đưa lên:

- `build/web/` vì workflow build lại.
- `build/web-cache/` trừ template custom
  `27613e24ba16d44f2a5c88150c6d64e5.tmpl` vì workflow cần file này.
- `.venv/`, `venv/`, `__pycache__/`.
- `data/save.json`.
- `high_score.json`.
- `*.bak`, `*.tmp`, save corrupt/reset.
- File môi trường hoặc secret.

Lưu ý: nếu `data/save.json` hoặc `high_score.json` đã từng được commit,
GitHub Pages workflow không thể chỉ dựa vào `.gitignore` để xóa file khỏi
Git history. Cần chạy `git rm --cached` trước khi commit mới.

## Save trên GitHub Pages

Web save dùng browser `localStorage` với key:

```text
flappy_bird_v2_save_v2
```

Dữ liệu gắn với origin cụ thể:

```text
https://<username>.github.io/<repository>/
```

Đổi repository, username hoặc URL origin có thể làm save hiện tại không còn
được nhận diện. `localStorage` không đồng bộ giữa browser/device. Clearing
site data hoặc private mode có thể xóa save.

## Giới hạn

- GitHub Pages là static hosting; không có server backend.
- Pygbag Web runtime hiện dùng CPython 3.12.
- Pygbag 0.9.3 server localhost từng có lỗi BrowserFS CDN trên máy kiểm tra.
- Build GitHub Actions cần internet để tải Pygbag CDN/runtime.
- Browser có thể chặn autoplay audio; audio chỉ khởi động sau tương tác đầu
  tiên.
- Browser private mode hoặc storage policy có thể không lưu lâu dài.
- Mobile UI chưa được xác nhận trên thiết bị thật trong Giai đoạn 4.
- GitHub Pages phải được bật Source: GitHub Actions trước khi deploy.
