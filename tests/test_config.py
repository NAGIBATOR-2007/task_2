import tempfile
import unittest
from pathlib import Path
from src.cargo_fetcher import (
    FetchError,
    build_sparse_index_url,
    parse_sparse_index_lines,
)
from src.main import ConfigError, load_csv_config

class TestCargoStageTwo(unittest.TestCase):
    def test_valid_config(self) -> None:
        cfg = load_csv_config("configs/valid_config.csv")
        self.assertEqual(cfg.package_name, "serde")
        self.assertEqual(cfg.package_version, "1.0.210")

    def test_sparse_index_urls(self) -> None:
        base = "https://index.crates.io"
        self.assertEqual(build_sparse_index_url(base, "a"), f"{base}/1/a")
        self.assertEqual(build_sparse_index_url(base, "ab"), f"{base}/2/ab")
        self.assertEqual(build_sparse_index_url(base, "foo"), f"{base}/3/f/foo")
        self.assertEqual(
            build_sparse_index_url(base, "serde"), f"{base}/se/rd/serde"
        )

    def test_parse_sparse_index_lines(self) -> None:
        sample = (
            '{"name":"serde","vers":"1.0.209","deps":[]}\n'
            '{"name":"serde","vers":"1.0.210","deps":['
            '{"name":"serde_derive","req":"=1.0.210","kind":"normal"},'
            '{"name":"trybuild","req":"^1.0","kind":"dev"}'
            ']}\n'
        )
        deps = parse_sparse_index_lines(sample, "serde", "1.0.210")
        self.assertEqual(len(deps), 1)
        self.assertEqual(deps[0].name, "serde_derive")
        self.assertEqual(deps[0].req, "=1.0.210")

    def test_missing_version_raises_error(self) -> None:
        sample = '{"name":"serde","vers":"1.0.210","deps":[]}\n'
        with self.assertRaises(FetchError):
            parse_sparse_index_lines(sample, "serde", "9.9.9")

    def test_missing_config_raises_error(self) -> None:
        with self.assertRaises(ConfigError):
            load_csv_config("configs/does_not_exist.csv")

if __name__ == "__main__":
    unittest.main()
