import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
from src.cargo_fetcher import FetchError
from src.graph_builder import (
    DependencyGraph,
    build_dependency_graph,
    find_reverse_dependencies,
)

REQUIRED_KEYS = {
    "package_name",
    "repo_url",
    "test_repo_mode",
    "package_version",
    "output_image",
    "ascii_tree_mode",
}
VALID_BOOLS = {"true", "false"}
VALID_IMAGE_EXTS = {".png", ".svg", ".jpg", ".jpeg"}

class ConfigError(Exception):
    pass

@dataclass
class AppConfig:
    package_name: str
    repo_url: str
    test_repo_mode: bool
    package_version: str
    output_image: str
    ascii_tree_mode: bool

def parse_cli_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Визуализатор графа зависимостей"
    )
    parser.add_argument(
        "--config",
        type=str,
        required=True,
        help="Путь к CSV-файлу конфигурации",
    )
    parser.add_argument(
        "--reverse",
        action="store_true",
        help="Вывести обратные зависимости для заданного пакета",
    )
    return parser.parse_args()

def parse_bool(raw_value: str, key_name: str) -> bool:
    normalized = raw_value.strip().lower()
    if normalized not in VALID_BOOLS:
        raise ConfigError(
            f"параметр '{key_name}' должен быть true или false, получено: '{raw_value}'"
        )
    return normalized == "true"

def validate_repo(repo_url: str, test_mode: bool) -> str:
    cleaned = repo_url.strip()
    if not cleaned:
        raise ConfigError("параметр 'repo_url' не может быть пустым")
    if test_mode:
        if not Path(cleaned).exists():
            raise ConfigError(
                f"файл тестового репозитория '{cleaned}' не существует"
            )
        return cleaned
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ConfigError(f"некорректный URL репозитория: '{cleaned}'")
    return cleaned

def validate_image_name(image_name: str) -> str:
    cleaned = image_name.strip()
    if not cleaned:
        raise ConfigError("параметр 'output_image' не может быть пустым")
    suffix = Path(cleaned).suffix.lower()
    if suffix not in VALID_IMAGE_EXTS:
        raise ConfigError(
            f"неподдерживаемое расширение изображения '{suffix}' (ожидается .png/.svg)"
        )
    return cleaned

def load_csv_config(csv_path: str) -> AppConfig:
    path = Path(csv_path)
    if not path.is_file():
        raise ConfigError(f"конфигурационный файл '{csv_path}' не найден")
    raw_params: dict[str, str] = {}
    try:
        with path.open("r", encoding="utf-8", newline="") as file_obj:
            reader = csv.DictReader(file_obj)
            if not reader.fieldnames or set(reader.fieldnames) != {"key", "value"}:
                raise ConfigError("CSV должен содержать заголовки 'key,value'")
            for row in reader:
                key = (row.get("key") or "").strip()
                value = (row.get("value") or "").strip()
                if key:
                    raw_params[key] = value
    except csv.Error as error:
        raise ConfigError(f"ошибка чтения CSV: {error}") from error

    missing = REQUIRED_KEYS - set(raw_params.keys())
    if missing:
        raise ConfigError(f"отсутствуют параметры: {', '.join(sorted(missing))}")

    pkg_name = raw_params["package_name"]
    if not pkg_name:
        raise ConfigError("параметр 'package_name' не может быть пустым")

    pkg_version = raw_params["package_version"]
    if not pkg_version:
        raise ConfigError("параметр 'package_version' не может быть пустым")

    test_mode = parse_bool(raw_params["test_repo_mode"], "test_repo_mode")
    ascii_mode = parse_bool(raw_params["ascii_tree_mode"], "ascii_tree_mode")
    repo = validate_repo(raw_params["repo_url"], test_mode)
    image = validate_image_name(raw_params["output_image"])

    return AppConfig(
        package_name=pkg_name,
        repo_url=repo,
        test_repo_mode=test_mode,
        package_version=pkg_version,
        output_image=image,
        ascii_tree_mode=ascii_mode,
    )

def print_graph(graph: DependencyGraph) -> None:
    print(f"Граф зависимостей (корень: {graph.root}):")
    for node, deps in graph.adjacency.items():
        deps_str = ", ".join(deps) if deps else "(нет зависимостей)"
        print(f"  {node} -> {deps_str}")
    if graph.cycles:
        print("Обнаружены циклические / повторные ссылки:")
        for src, dst in graph.cycles:
            print(f"  {src} -> {dst}")

def print_reverse_dependencies(target_pkg: str, dependents: list[str]) -> None:
    print(f"Обратные зависимости для пакета {target_pkg}:")
    if not dependents:
        print("  (нет пакетов, зависящих от данного)")
        return
    for dep in dependents:
        print(f"  <- {dep}")

def main() -> None:
    args = parse_cli_args()
    try:
        config = load_csv_config(args.config)
        if args.reverse:
            dependents = find_reverse_dependencies(
                config.package_name,
                config.package_version,
                config.repo_url,
                config.test_repo_mode,
            )
            print_reverse_dependencies(config.package_name, dependents)
            return
        graph = build_dependency_graph(
            config.package_name,
            config.package_version,
            config.repo_url,
            config.test_repo_mode,
        )
        print_graph(graph)
    except (ConfigError, FetchError) as error:
        print(f"Ошибка: {error}")

if __name__ == "__main__":
    main()
