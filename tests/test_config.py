import tempfile
import unittest
from pathlib import Path
from src.graph_builder import build_dependency_graph
from src.main import ConfigError, load_csv_config
from src.visualizer import (
    generate_ascii_tree,
    generate_mermaid_text,
    render_graph_svg,
)

class TestVisualizerStageFive(unittest.TestCase):
    def test_mermaid_generation(self) -> None:
        graph = build_dependency_graph(
            "A", "1.0.0", "test_repos/simple_dag.json", True
        )
        mermaid = generate_mermaid_text(graph)
        self.assertTrue(mermaid.startswith("graph TD"))
        self.assertIn("A --> B", mermaid)
        self.assertIn("E --> G", mermaid)

    def test_ascii_tree_with_cycle_marker(self) -> None:
        graph = build_dependency_graph(
            "A", "1.0.0", "test_repos/cyclic_graph.json", True
        )
        tree = generate_ascii_tree(graph)
        self.assertIn("A (*)", tree)
        self.assertIn("D (*)", tree)

    def test_render_svg_file(self) -> None:
        graph = build_dependency_graph(
            "APP", "1.0.0", "test_repos/diamond_graph.json", True
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            svg_path = str(Path(tmp_dir) / "test_out.svg")
            render_graph_svg(graph, svg_path)
            content = Path(svg_path).read_text(encoding="utf-8")
            self.assertIn("<svg", content)
            self.assertIn("UTILS", content)

    def test_invalid_image_extension_raises_error(self) -> None:
        csv_text = (
            "key,value\n"
            "package_name,demo\n"
            "repo_url,https://crates.io"
            "test_repo_mode,false\n"
            "package_version,1.0.0\n"
            "output_image,graph.png\n"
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
