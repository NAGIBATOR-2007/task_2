import unittest
from src.cargo_fetcher import FetchError
from src.graph_builder import (
    build_dependency_graph,
    find_reverse_dependencies,
)
from src.main import ConfigError, load_csv_config

class TestGraphStageFour(unittest.TestCase):
    def test_bfs_transitive_dag(self) -> None:
        graph = build_dependency_graph(
            "A", "1.0.0", "test_repos/simple_dag.json", True
        )
        self.assertEqual(
            list(graph.adjacency.keys()), ["A", "B", "C", "D", "E", "F", "G"]
        )

    def test_reverse_dependencies_diamond(self) -> None:
        deps = find_reverse_dependencies(
            "UTILS", "1.0.0", "test_repos/diamond_graph.json", True
        )
        self.assertEqual(
            set(deps), {"CORE", "THEME", "CRYPTO", "UI", "NET", "APP"}
        )

    def test_reverse_dependencies_root_has_none(self) -> None:
        deps = find_reverse_dependencies(
            "APP", "1.0.0", "test_repos/diamond_graph.json", True
        )
        self.assertEqual(deps, [])

    def test_reverse_dependencies_with_cycle(self) -> None:
        deps = find_reverse_dependencies(
            "B", "1.0.0", "test_repos/cyclic_graph.json", True
        )
        self.assertEqual(set(deps), {"A", "C"})

    def test_missing_pkg_in_reverse_raises_error(self) -> None:
        with self.assertRaises(FetchError):
            find_reverse_dependencies(
                "UNKNOWN", "1.0.0", "test_repos/simple_dag.json", True
            )

    def test_missing_config_raises_error(self) -> None:
        with self.assertRaises(ConfigError):
            load_csv_config("configs/does_not_exist.csv")

if __name__ == "__main__":
    unittest.main()
