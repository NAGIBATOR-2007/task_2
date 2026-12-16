import json
import urllib.error
import urllib.request
from dataclasses import dataclass

USER_AGENT = "dependency-graph-visualizer/0.1"

class FetchError(Exception):
    pass

@dataclass
class Dependency:
    name: str
    req: str
    kind: str = "normal"

def build_sparse_index_url(base_url: str, package_name: str) -> str:
    cleaned_base = base_url.rstrip("/")
    lower_name = package_name.lower()
    length = len(lower_name)
    if length == 1:
        rel_path = f"1/{lower_name}"
    elif length == 2:
        rel_path = f"2/{lower_name}"
    elif length == 3:
        rel_path = f"3/{lower_name[0]}/{lower_name}"
    else:
        rel_path = f"{lower_name[:2]}/{lower_name[2:4]}/{lower_name}"
    return f"{cleaned_base}/{rel_path}"

def fetch_url_text(url: str) -> str:
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT}
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise FetchError(f"пакет не найден по адресу: {url}") from error
        raise FetchError(f"HTTP ошибка {error.code} при запросе {url}") from error
    except urllib.error.URLError as error:
        raise FetchError(f"ошибка сети при обращении к {url}: {error.reason}") from error

def parse_sparse_index_lines(
    raw_text: str, package_name: str, version: str
) -> list[Dependency]:
    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        try:
            entry = json.loads(stripped)
        except json.JSONDecodeError as error:
            raise FetchError("некорректный JSON в индексе репозитория") from error
        if entry.get("vers") == version:
            deps: list[Dependency] = []
            for item in entry.get("deps", []):
                kind = item.get("kind") or "normal"
                if kind == "normal":
                    deps.append(
                        Dependency(
                            name=item.get("name", ""),
                            req=item.get("req", "*"),
                            kind=kind,
                        )
                    )
            return deps
    raise FetchError(
        f"версия '{version}' пакета '{package_name}' не найдена в репозитории"
    )

def parse_crates_api_json(raw_text: str) -> list[Dependency]:
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as error:
        raise FetchError("некорректный ответ JSON от API crates.io") from error
    deps: list[Dependency] = []
    for item in payload.get("dependencies", []):
        kind = item.get("kind") or "normal"
        if kind == "normal":
            deps.append(
                Dependency(
                    name=item.get("crate_id", ""),
                    req=item.get("req", "*"),
                    kind=kind,
                )
            )
    return deps

def fetch_direct_dependencies(
    repo_url: str, package_name: str, version: str
) -> list[Dependency]:
    cleaned_url = repo_url.rstrip("/")
    if "crates.io/api/v1" in cleaned_url or cleaned_url == "https://crates.io":
        api_base = (
            cleaned_url
            if "api/v1" in cleaned_url
            else f"{cleaned_url}/api/v1/crates"
        )
        target_url = f"{api_base}/{package_name}/{version}/dependencies"
        raw_text = fetch_url_text(target_url)
        return parse_crates_api_json(raw_text)
    target_url = build_sparse_index_url(cleaned_url, package_name)
    raw_text = fetch_url_text(target_url)
    return parse_sparse_index_lines(raw_text, package_name, version)
