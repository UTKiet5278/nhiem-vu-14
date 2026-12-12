"""Tạo cấu hình launchd để chạy kiểm kê lúc 17:00 thứ Sáu hằng tuần."""

import argparse
import plistlib
import sys
from pathlib import Path

from kiem_ke import is_within

LABEL = "vn.hkdn.nhiem-vu-14"


def create_plist(source, output, plist):
    source, output, plist = (path.expanduser().resolve() for path in (source, output, plist))
    if not source.is_dir():
        raise ValueError("Không tìm thấy thư mục nguồn.")
    if is_within(output, source) or is_within(plist, source):
        raise ValueError("Lưu kết quả và cấu hình bên ngoài thư mục nguồn.")
    output.mkdir(parents=True, exist_ok=True)
    plist.parent.mkdir(parents=True, exist_ok=True)
    config = {
        "Label": LABEL,
        "ProgramArguments": [
            sys.executable, str(Path(__file__).with_name("kiem_ke.py").resolve()),
            "--source", str(source), "--out", str(output),
        ],
        "StartCalendarInterval": {"Weekday": 5, "Hour": 17, "Minute": 0},
        "StandardOutPath": str(output / "launchd.log"),
        "StandardErrorPath": str(output / "launchd-loi.log"),
    }
    with plist.open("xb") as file:
        plistlib.dump(config, file)
    return plist


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--plist", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(f"Đã tạo cấu hình: {create_plist(args.source, args.out, args.plist)}")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Lỗi lập lịch: {error}\n")


if __name__ == "__main__":
    main()
