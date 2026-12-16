import tempfile
import unittest
from pathlib import Path
from src.main import ConfigError, load_csv_config


class TestConfigStageOne(unittest.TestCase):
    def test_valid_config(self) -> None:
        cfg = load_csv_config("configs/valid_config.csv")
        self.assertEqual(cfg.package_name, "requests")
        self.assertEqual(cfg.package_version, "2.31.0")
        self.assertFalse(cfg.test_repo_mode)
        self.assertTrue(cfg.ascii_tree_mode)

    def test_missing_file_raises_error(self) -> None:
        with self.assertRaises(ConfigError):
            load_csv_config("configs/does_not_exist.csv")

    def test_invalid_bool_raises_error(self) -> None:
        csv_text = (
            "key,value\n"
            "package_name,demo\n"
            "repo_url,https://example.com"
            "test_repo_mode,invalid_bool\n"
            "package_version,1.0\n"
            "output_image,out.png\n"
            "ascii_tree_mode,true\n"
        )
        with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as tmp:
            tmp.write(csv_text)
            tmp_path = tmp.name
        try:
            with self.assertRaises(ConfigError):
                load_csv_config(tmp_path)
        finally:
            Path(tmp_path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
