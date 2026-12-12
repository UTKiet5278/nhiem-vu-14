import io
import json
import plistlib
import subprocess
import sys
import tempfile
import unittest
import unicodedata
from contextlib import redirect_stdout
from pathlib import Path

from kiem_ke import run
from lap_lich import LABEL, create_plist


class KiemKeTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.source = self.root / "bài làm"
        self.task = self.source / "nv14"
        self.task.mkdir(parents=True)
        self.output = self.root / "báo cáo"

    def scan(self):
        with redirect_stdout(io.StringIO()):
            run(self.source, self.output)
        folder = max(folder for folder in self.output.iterdir() if folder.is_dir())
        report = (folder / "bao-cao.md").read_text(encoding="utf-8")
        snapshot = json.loads((folder / "trang-thai.json").read_text(encoding="utf-8"))
        return report, snapshot

    def test_first_run_and_changes(self):
        edit = self.task / "sửa.txt"
        deleted = self.task / "xóa.txt"
        other = self.source / "nv13"
        other.mkdir()
        (other / "giữ.txt").write_text("Giữ nguyên")
        edit.write_text("A")
        deleted.write_text("Xóa")
        first, first_snapshot = self.scan()
        self.assertIn("Lần đầu, dùng làm mốc ban đầu", first)
        self.assertEqual(len(first_snapshot["files"]), 3)

        edit.write_text("B")
        deleted.unlink()
        (self.task / "thêm.txt").write_text("Thêm")
        report, snapshot = self.scan()
        for label, file in (("thêm", "thêm"), ("sửa", "sửa"), ("xóa", "xóa")):
            self.assertIn(f"## Tệp {label} (1)\n\n- `nv14/{file}.txt`", report)
        self.assertNotEqual(snapshot["files"]["nv14/sửa.txt"], first_snapshot["files"]["nv14/sửa.txt"])

        stable, _ = self.scan()
        for label in ("thêm", "sửa", "xóa"):
            self.assertIn(f"## Tệp {label} (0)", stable)

    def test_ignores_hidden_entries_and_symlinks(self):
        real = self.task / "tệp.txt"
        real.touch()
        (self.task / ".ẩn").touch()
        (self.task / ".thư-mục").mkdir()
        (self.task / ".thư-mục" / "tệp.txt").touch()
        (self.task / "tệp-liên-kết").symlink_to(real)
        (self.task / "thư-mục-liên-kết").symlink_to(self.task, target_is_directory=True)
        _, snapshot = self.scan()
        self.assertEqual(list(snapshot["files"]), ["nv14/tệp.txt"])

    def test_keeps_history_when_latest_snapshot_is_invalid(self):
        _, _ = self.scan()
        previous = next(folder for folder in self.output.iterdir() if folder.is_dir())
        (previous / "trang-thai.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "mốc kiểm kê"):
            self.scan()
        self.assertEqual([folder for folder in self.output.iterdir() if folder.is_dir()], [previous])

    def test_rejects_output_inside_source_or_from_another_source(self):
        for output in (self.source, self.task / "bao-cao"):
            with self.assertRaisesRegex(ValueError, "bên ngoài"):
                run(self.source, output)
        self.scan()
        new_source = self.root / "nguồn khác"
        new_source.mkdir()
        with self.assertRaisesRegex(ValueError, "nguồn khác"):
            run(new_source, self.output)

    def test_reuses_macos_baseline_after_unicode_path_spelling_changes(self):
        original = self.source
        alternative = original.with_name(unicodedata.normalize("NFD", original.name))
        if alternative == original or not alternative.exists():
            self.skipTest("Hệ thống tệp phân biệt hai cách biểu diễn Unicode.")
        self.scan()
        self.source = alternative
        self.scan()
        with self.assertRaisesRegex(ValueError, "bên ngoài"):
            run(original, alternative / "bao-cao")

    def test_launchd_config_runs_inventory_and_refuses_overwrite(self):
        plist = self.root / "lịch" / f"{LABEL}.plist"
        create_plist(self.source, self.output, plist)
        config = plistlib.loads(plist.read_bytes())
        self.assertEqual(config["Label"], LABEL)
        self.assertEqual(config["StartCalendarInterval"], {"Weekday": 5, "Hour": 17, "Minute": 0})
        self.assertEqual(config["ProgramArguments"][0], sys.executable)
        result = subprocess.run(config["ProgramArguments"], capture_output=True, check=True, text=True)
        self.assertIn("0 tệp | thêm 0, sửa 0, xóa 0", result.stdout)
        self.assertEqual(len(list(self.output.glob("*/bao-cao.md"))), 1)
        with self.assertRaises(FileExistsError):
            create_plist(self.source, self.output, plist)


if __name__ == "__main__":
    unittest.main()
