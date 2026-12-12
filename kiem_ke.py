"""So sánh thư mục bài làm HKDN với lần kiểm kê gần nhất."""

import argparse
import fcntl
import hashlib
import json
import os
import stat
import re
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TASK = re.compile(r"nv[0-9]+", re.IGNORECASE)
RUN = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9]{6}")


def raise_scan_error(error):
    raise error


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def scan(source):
    snapshot = {}
    for task in source.iterdir():
        if not TASK.fullmatch(task.name) or task.is_symlink() or not task.is_dir():
            continue
        for directory, folders, files in os.walk(task, onerror=raise_scan_error):
            folders[:] = [name for name in folders if not name.startswith(".")]
            for name in files:
                if name.startswith("."):
                    continue
                path = Path(directory) / name
                if stat.S_ISREG(path.lstat().st_mode):
                    snapshot[path.relative_to(source).as_posix()] = sha256(path)
    return snapshot


def same_directory(path, source):
    return path == source or (path.exists() and path.samefile(source))


def is_within(path, source):
    return any(same_directory(parent, source) for parent in (path, *path.parents))


def previous_run(output, source):
    latest = max(
        (path for path in output.iterdir()
         if RUN.fullmatch(path.name) and not path.is_symlink() and path.is_dir()),
        default=None,
    )
    if latest is None:
        return None
    snapshot = latest / "trang-thai.json"
    try:
        data = json.loads(snapshot.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("time"), str):
            raise ValueError
        files = data.get("files")
        if not isinstance(files, dict) or any(not isinstance(digest, str) for digest in files.values()):
            raise ValueError
    except (OSError, ValueError) as exc:
        raise ValueError(f"Không đọc được mốc kiểm kê hợp lệ tại {snapshot}.") from exc
    recorded_source = data.get("source")
    if not isinstance(recorded_source, str) or not same_directory(Path(recorded_source), source):
        raise ValueError("Thư mục báo cáo đã được dùng để kiểm kê nguồn khác.")
    return data


def markdown_path(value):
    return "`" + value.replace("`", "ˋ").replace("\n", " ").replace("\r", " ") + "`"


def report(now, source, current, previous):
    old = previous["files"] if previous else {}
    groups = {
        "Tệp thêm": sorted(current.keys() - old.keys()) if previous else [],
        "Tệp sửa": sorted(path for path in current.keys() & old.keys() if current[path] != old[path]),
        "Tệp xóa": sorted(old.keys() - current.keys()),
    }
    counts = Counter(path.split("/", 1)[0] for path in current)
    lines = [
        "# Kiểm kê bài làm HKDN",
        "",
        f"- Thời điểm: {now.strftime('%d/%m/%Y %H:%M:%S')} (giờ Việt Nam)",
        f"- Thư mục nguồn: {markdown_path(str(source))}",
        f"- Tổng số tệp: {len(current)} trong {len(counts)} thư mục nhiệm vụ có tệp",
        f"- Mốc đối chiếu: {previous['time'] if previous else 'Lần đầu, dùng làm mốc ban đầu'}",
        "",
        "## Tổng theo nhiệm vụ",
        "",
    ]
    lines.extend([f"- {markdown_path(task)}: {count} tệp" for task, count in sorted(counts.items())]
                 or ["Chưa có tệp trong các thư mục nhiệm vụ."])
    for heading, paths in groups.items():
        lines.extend(["", f"## {heading} ({len(paths)})", ""])
        if previous is None:
            lines.append("Chưa phân loại vì đây là lần kiểm kê đầu tiên.")
        else:
            lines.extend([f"- {markdown_path(path)}" for path in paths] or ["Không ghi nhận."])
    return "\n".join(lines) + "\n", tuple(len(paths) for paths in groups.values())


def run(source, output):
    if not source.is_dir():
        raise ValueError("Không tìm thấy thư mục nguồn.")
    if is_within(output, source):
        raise ValueError("Chọn thư mục báo cáo bên ngoài cây thư mục nguồn.")

    output.mkdir(parents=True, exist_ok=True)
    with (output / ".kiem-ke.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        previous = previous_run(output, source)
        current = scan(source)
        now = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
        content, changes = report(now, source, current, previous)
        result = output / now.strftime("%Y%m%d-%H%M%S-%f")
        with tempfile.TemporaryDirectory(dir=output) as temp:
            staging = Path(temp) / "run"
            staging.mkdir()
            (staging / "bao-cao.md").write_text(content, encoding="utf-8")
            snapshot = {"time": now.isoformat(timespec="seconds"), "source": str(source), "files": current}
            (staging / "trang-thai.json").write_text(
                json.dumps(snapshot, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            staging.rename(result)
    print(f"{len(current)} tệp | thêm {changes[0]}, sửa {changes[1]}, xóa {changes[2]}")
    print(f"Báo cáo: {result / 'bao-cao.md'}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="Thư mục chứa nv9, nv13, ...")
    parser.add_argument("--out", required=True, type=Path, help="Thư mục lưu lịch sử kiểm kê.")
    args = parser.parse_args()
    try:
        return run(args.source.resolve(), args.out.resolve())
    except (OSError, ValueError) as error:
        print(f"Lỗi kiểm kê: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
