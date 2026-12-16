import html
import math
from pathlib import Path
from src.graph_builder import DependencyGraph

def generate_mermaid_text(graph: DependencyGraph) -> str:
    lines: list[str] = ["graph TD"]
    if not graph.adjacency:
        lines.append(f"    {graph.root}")
        return "\n".join(lines)
    has_edges = False
    for node, deps in graph.adjacency.items():
        if not deps and node == graph.root:
            lines.append(f"    {node}")
        for dep in deps:
            has_edges = True
            lines.append(f"    {node} --> {dep}")
    if not has_edges and len(graph.adjacency) == 1:
        lines.append(f"    {graph.root}")
    return "\n".join(lines)

def generate_ascii_tree(graph: DependencyGraph) -> str:
    lines: list[str] = [graph.root]

    def walk(node: str, prefix: str, path_stack: set[str]) -> None:
        deps = graph.adjacency.get(node, [])
        for idx, dep in enumerate(deps):
            is_last = idx == len(deps) - 1
            connector = "└── " if is_last else "├── "
            if dep in path_stack:
                lines.append(f"{prefix}{connector}{dep} (*)")
                continue
            lines.append(f"{prefix}{connector}{dep}")
            next_prefix = prefix + ("    " if is_last else "│   ")
            walk(dep, next_prefix, path_stack | {dep})

    walk(graph.root, "", {graph.root})
    return "\n".join(lines)

def render_graph_svg(graph: DependencyGraph, output_path: str) -> None:
    nodes = list(graph.adjacency.keys())
    if not nodes:
        nodes = [graph.root]
    count = len(nodes)
    radius = max(140, count * 38)
    center_x = radius + 140
    center_y = radius + 100
    width = center_x * 2
    height = center_y * 2

    coords: dict[str, tuple[float, float]] = {}
    if count == 1:
        coords[nodes[0]] = (float(center_x), float(center_y))
    else:
        for idx, name in enumerate(nodes):
            angle = (2 * math.pi * idx / count) - (math.pi / 2)
            x_pos = center_x + radius * math.cos(angle)
            y_pos = center_y + radius * math.sin(angle)
            coords[name] = (x_pos, y_pos)

    svg_parts: list[str] = [
        f'<svg xmlns="http://w3.org" width="{width}" height="{height}">',
        "<defs>",
        '<marker id="arrow" markerWidth="10" markerHeight="7" '
        'refX="28" refY="3.5" orient="auto">',
        '<polygon points="0 0, 10 3.5, 0 7" fill="#4a5568" />',
        "</marker>",
        "</defs>",
        '<rect width="100%" height="100%" fill="#ffffff" />',
    ]

    for src, deps in graph.adjacency.items():
        if src not in coords:
            continue
        x1, y1 = coords[src]
        for dst in deps:
            if dst not in coords:
                continue
            x2, y2 = coords[dst]
            if src == dst:
                svg_parts.append(
                    f'<circle cx="{x1 + 25:.1f}" cy="{y1 - 25:.1f}" r="22" '
                    'fill="none" stroke="#e53e3e" stroke-width="1.8" />'
                )
            else:
                svg_parts.append(
                    f'<line x1="{x1:.1f}" y1="{y1:.1f}" '
                    f'x2="{x2:.1f}" y2="{y2:.1f}" '
                    'stroke="#4a5568" stroke-width="1.8" marker-end="url(#arrow)" />'
                )

    for name, (x_pos, y_pos) in coords.items():
        fill = "#bee3f8" if name == graph.root else "#edf2f7"
        stroke = "#2b6cb0" if name == graph.root else "#4a5568"
        safe_name = html.escape(name)
        box_w = max(76, len(name) * 9 + 24)
        box_h = 34
        svg_parts.append(
            f'<rect x="{x_pos - box_w / 2:.1f}" y="{y_pos - box_h / 2:.1f}" '
            f'width="{box_w}" height="{box_h}" rx="8" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="2" />'
        )
        svg_parts.append(
            f'<text x="{x_pos:.1f}" y="{y_pos + 5:.1f}" '
            'font-family="monospace" font-size="13" '
            f'text-anchor="middle" fill="#1a202c">{safe_name}</text>'
        )

    svg_parts.append("</svg>")
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text("\n".join(svg_parts), encoding="utf-8")
