# NV14 – Tự động kiểm kê bài làm HKDN

Script lập danh sách tệp trong các thư mục `nv9`, `nv13`, `nv14` và những thư mục tên `nv` kèm số khác. Mỗi lần chạy lưu báo cáo Markdown và mốc đối chiếu JSON. Lần đầu tạo mốc. Lần sau so sánh nội dung bằng SHA-256 để phân loại tệp thêm, sửa, xóa. Tệp ẩn và liên kết tượng trưng được bỏ qua.

## Chạy thử trên macOS

Cần Python 3.10 trở lên. Mở Terminal trong thư mục repo, đặt đường dẫn theo máy rồi chạy:

```zsh
SOURCE="$HOME/UTH/HKDN/nhiệm vụ"
OUT="$HOME/HKDN-kiem-ke"
python3 kiem_ke.py --source "$SOURCE" --out "$OUT"
```

Mở `bao-cao.md` trong thư mục theo dấu thời gian mới nhất của `$OUT`. Giữ nguyên `$OUT` qua các lần chạy để chương trình tìm lại `trang-thai.json`. Mỗi thư mục kết quả chỉ theo dõi một thư mục nguồn. Thư mục kết quả phải nằm ngoài cây thư mục nguồn.

## Đặt lịch mỗi thứ Sáu lúc 17:00

Nếu dùng Codex, thiết lập hoặc cập nhật một lịch chạy lệnh kiểm kê ở trên. Dùng đường dẫn tuyệt đối đến `kiem_ke.py`, thư mục nguồn và thư mục kết quả trong yêu cầu của lịch.

Có thể dùng `launchd` để chạy bằng macOS. Chọn một trong hai cách lập lịch cho mỗi bộ thư mục nguồn và kết quả. Chạy các lệnh sau trong Terminal đã đặt `SOURCE` và `OUT`:

```zsh
PLIST="$HOME/Library/LaunchAgents/vn.hkdn.nhiem-vu-14.plist"
python3 lap_lich.py --source "$SOURCE" --out "$OUT" --plist "$PLIST"
plutil -lint "$PLIST"
launchctl bootstrap "gui/$(id -u)" "$PLIST"
launchctl kickstart "gui/$(id -u)/vn.hkdn.nhiem-vu-14"
```

Lệnh `kickstart` chạy thử ngay. Xem `launchd.log`, `launchd-loi.log` và báo cáo mới trong `$OUT`. Dùng `launchctl print "gui/$(id -u)/vn.hkdn.nhiem-vu-14"` để kiểm tra trạng thái. Dùng `launchctl bootout "gui/$(id -u)/vn.hkdn.nhiem-vu-14"` để dừng lịch. Lịch dùng múi giờ hệ thống. Cấu hình được lưu bằng đường dẫn tuyệt đối, nên thiết lập lại nếu dời repo, thư mục nguồn hoặc thư mục kết quả.

## Kiểm thử

```zsh
python3 -m unittest -v
```

Các bài kiểm thử tạo dữ liệu giả trong thư mục tạm và kiểm tra mốc đầu tiên, thêm/sửa/xóa, tệp ẩn, liên kết tượng trưng, mốc hỏng và cấu hình lịch.
