from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from sema.export_pairs_file import export_pairs_file


class ExportPairsFileTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "pairs.txt"

    def test_writes_utf8_lines_in_order_with_duplicates_from_one_pass_iterable(self):
        pairs = iter([("ByType", "Café"), ("Café", "茶"), ("ByType", "Café")])

        export_pairs_file(pairs, self.path)

        self.assertEqual(
            self.path.read_bytes(),
            "ByType : Café\nCafé : 茶\nByType : Café\n".encode("utf-8"),
        )

    def test_overwrites_existing_file_and_accepts_string_path(self):
        self.path.write_text("stale data", encoding="utf-8")

        export_pairs_file([("Parent", "Child")], str(self.path))

        self.assertEqual(self.path.read_text(encoding="utf-8"), "Parent : Child\n")

    def test_empty_input_replaces_existing_file_with_empty_file(self):
        self.path.write_text("stale data", encoding="utf-8")

        export_pairs_file([], self.path)

        self.assertEqual(self.path.read_bytes(), b"")


if __name__ == "__main__":
    unittest.main()
