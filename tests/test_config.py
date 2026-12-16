import unittest
from src.cargo_fetcher import FetchError
from src.graph_builder import build_dependency_graph
from src.main import ConfigError, load_csv_config

class TestGraphStageThree(unittest.TestCase):
    def test_bfs_transitive_dag(self) -> None:
        graph = build_dependency_graph(
            "A", "1.0.0", "test_repos/simple_dag.json", True
        )
        self.assertEqual(
            list(graph.adjacency.keys()), ["A", "B", "C", "D", "E", "F", "G"]
        )
        self.assertEqual(graph.cycles, [("C", "E")])

    def test_bfs_handles_cycles_without_infinite_loop(self) -> None:
        graph = build_dependency_graph(
            "A", "1.0.0", "test_repos/cyclic_graph.json", True
        )
        self.assertEqual(list(graph.adjacency.keys()), ["A", "B", "C", "D"])
        self.assertIn(("C", "A"), graph.cycles)
        self.assertIn(("D", "D"), graph.cycles)

    def test_diamond_graph(self) -> None:
        graph = build_dependency_graph(
            "APP", "1.0.0", "test_repos/diamond_graph.json", True
        )
        self.assertIn("UTILS", graph.adjacency)
        self.assertEqual(graph.adjacency["UTILS"], [])

    def test_missing_root_in_test_repo(self) -> None:
        with self.assertRaises(FetchError):
            build_dependency_graph(
                "Z", "1.0.0", "test_repos/simple_dag.json", True
            )

    def test_missing_config_raises_error(self) -> None:
        with self.assertRaises(ConfigError):
            load_csv_config("configs/does_not_exist.csv")

if __name__ == "__main__":
    unittest.main()
