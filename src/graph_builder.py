import json
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from src.cargo_fetcher import Dependency, FetchError, fetch_direct_dependencies

@dataclass
class DependencyGraph:
    root: str
    adjacency: dict[str, list[str]] = field(default_factory=dict)
    cycles: list[tuple[str, str]] = field(default_factory=list)

def parse_test_repo_file(file_path: str) -> dict[str, list[str]]:
    path = Path(file_path)
    if not path.is_file():
        raise FetchError(f"файл тестового репозитория '{file_path}' не найден")
    try:
        raw_data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise FetchError("ошибка чтения JSON тестового репозитория") from error
    if not isinstance(raw_data, dict):
        raise FetchError("тестовый репозиторий должен быть JSON-объектом")
    repo_map: dict[str, list[str]] = {}
    for pkg, deps in raw_data.items():
        if not isinstance(pkg, str) or not pkg.isupper() or not pkg.isalpha():
            raise FetchError(
                f"имя пакета '{pkg}' должно состоять из заглавных латинских букв"
            )
        if not isinstance(deps, list):
            raise FetchError(f"зависимости пакета '{pkg}' должны быть списком")
        clean_deps: list[str] = []
        for dep in deps:
            if not isinstance(dep, str) or not dep.isupper() or not dep.isalpha():
                raise FetchError(
                    f"имя зависимости '{dep}' должно быть из заглавных латинских букв"
                )
            clean_deps.append(dep)
        repo_map[pkg] = clean_deps
    return repo_map

def resolve_latest_version(repo_url: str, package_name: str) -> str:
    import urllib.error
    import urllib.request
    from src.cargo_fetcher import USER_AGENT, build_sparse_index_url

    cleaned_url = repo_url.rstrip("/")
    if "crates.io/api/v1" in cleaned_url or cleaned_url == "https://crates.io":
        api_base = (
            cleaned_url
            if "api/v1" in cleaned_url
            else f"{cleaned_url}/api/v1/crates"
        )
        url = f"{api_base}/{package_name}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["crate"]["max_version"]
        except (urllib.error.URLError, KeyError, json.JSONDecodeError) as err:
            raise FetchError(
                f"не удалось определить версию для '{package_name}'"
            ) from err

    url = build_sparse_index_url(cleaned_url, package_name)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            lines = resp.read().decode("utf-8").splitlines()
    except urllib.error.URLError as err:
        raise FetchError(
            f"не удалось получить индекс для '{package_name}'"
        ) from err

    for line in reversed(lines):
        stripped = line.strip()
        if not stripped:
            continue
        entry = json.loads(stripped)
        if entry.get("yanked", False):
            return entry["vers"]
    raise FetchError(f"нет доступных версий для '{package_name}'")

def build_dependency_graph(
    root_pkg: str,
    root_version: str,
    repo_url: str,
    test_mode: bool,
) -> DependencyGraph:
    test_repo = parse_test_repo_file(repo_url) if test_mode else {}
    if test_mode and root_pkg not in test_repo:
        raise FetchError(f"пакет '{root_pkg}' не найден в тестовом репозитории")

    graph = DependencyGraph(root=root_pkg)
    visited: set[str] = {root_pkg}
    queue: deque[tuple[str, str | None]] = deque([(root_pkg, root_version)])

    while queue:
        current_pkg, current_ver = queue.popleft()
        if current_pkg not in graph.adjacency:
            graph.adjacency[current_pkg] = []

        if test_mode:
            dep_names = test_repo.get(current_pkg, [])
        else:
            ver = current_ver or resolve_latest_version(repo_url, current_pkg)
            deps: list[Dependency] = fetch_direct_dependencies(
                repo_url, current_pkg, ver
            )
            dep_names = [dep.name for dep in deps]

        for dep_name in dep_names:
            if dep_name not in graph.adjacency[current_pkg]:
                graph.adjacency[current_pkg].append(dep_name)
            if dep_name in visited:
                graph.cycles.append((current_pkg, dep_name))
            else:
                visited.add(dep_name)
                queue.append((dep_name, None))

    return graph

def build_reverse_adjacency(
    test_repo: dict[str, list[str]],
) -> dict[str, list[str]]:
    reverse_adj: dict[str, list[str]] = {pkg: [] for pkg in test_repo}
    for pkg, deps in test_repo.items():
        for dep in deps:
            if dep not in reverse_adj:
                reverse_adj[dep] = []
            if pkg not in reverse_adj[dep]:
                reverse_adj[dep].append(pkg)
    return reverse_adj

def find_reverse_dependencies(
    target_pkg: str,
    target_version: str,
    repo_url: str,
    test_mode: bool,
) -> list[str]:
    if test_mode:
        test_repo = parse_test_repo_file(repo_url)
        if target_pkg not in test_repo:
            raise FetchError(
                f"пакет '{target_pkg}' не найден в тестовом репозитории"
            )
        reverse_adj = build_reverse_adjacency(test_repo)
    else:
        graph = build_dependency_graph(
            target_pkg, target_version, repo_url, False
        )
        reverse_adj = build_reverse_adjacency(graph.adjacency)

    visited: set[str] = {target_pkg}
    queue: deque[str] = deque([target_pkg])
    dependents: list[str] = []

    while queue:
        current = queue.popleft()
        for parent in reverse_adj.get(current, []):
            if parent not in visited:
                visited.add(parent)
                dependents.append(parent)
                queue.append(parent)

    return dependents
