import pytest

from backend.analyzer import build_dependency_graph, resolve_module, validate_github_url


def test_validate_github_url():
    assert validate_github_url("https://github.com/owner/repo") == (
        "https://github.com/owner/repo",
        "owner",
        "repo",
    )
    assert validate_github_url("https://github.com/owner/repo.git") == (
        "https://github.com/owner/repo",
        "owner",
        "repo",
    )
    with pytest.raises(ValueError):
        validate_github_url("https://gitlab.com/owner/repo")
    with pytest.raises(ValueError):
        validate_github_url("http://github.com/owner/repo")
    with pytest.raises(ValueError):
        validate_github_url("https://github.com/owner")


def test_resolve_module_exact_and_parent():
    module_to_file = {
        "pkg": "pkg/__init__.py",
        "pkg.utils": "pkg/utils.py",
    }
    assert resolve_module("pkg.utils", module_to_file) == "pkg/utils.py"
    assert resolve_module("pkg.utils.helper_fn", module_to_file) == "pkg/utils.py"
    assert resolve_module("pkg.missing", module_to_file) == "pkg/__init__.py"
    assert resolve_module("external.lib", module_to_file) is None


def test_build_dependency_graph_resolves_src_layout_and_relative_imports(tmp_path):
    pkg_dir = tmp_path / "src" / "my_pkg"
    sub_dir = pkg_dir / "sub"
    sub_dir.mkdir(parents=True)

    (pkg_dir / "__init__.py").write_text("", encoding="utf-8")
    (pkg_dir / "core.py").write_text("VALUE = 1\n", encoding="utf-8")
    (sub_dir / "__init__.py").write_text("", encoding="utf-8")
    (sub_dir / "worker.py").write_text(
        "from my_pkg.core import VALUE\nfrom .. import core\n",
        encoding="utf-8",
    )
    (tmp_path / "app.py").write_text("import my_pkg.sub.worker\n", encoding="utf-8")

    file_paths = [
        "app.py",
        "src/my_pkg/__init__.py",
        "src/my_pkg/core.py",
        "src/my_pkg/sub/__init__.py",
        "src/my_pkg/sub/worker.py",
    ]
    graph = build_dependency_graph(str(tmp_path), file_paths)

    edges = {(edge["from"], edge["to"]) for edge in graph["edges"]}
    assert ("app.py", "src/my_pkg/sub/worker.py") in edges
    assert ("src/my_pkg/sub/worker.py", "src/my_pkg/core.py") in edges
    assert len(graph["nodes"]) == len(file_paths)


def test_build_dependency_graph_preserves_top_level_precedence(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    (tmp_path / "pkg" / "mod.py").write_text("X = 1\n", encoding="utf-8")
    (tmp_path / "src" / "pkg" / "mod.py").write_text("X = 2\n", encoding="utf-8")
    (tmp_path / "runner.py").write_text("import pkg.mod\n", encoding="utf-8")

    file_paths = ["pkg/mod.py", "src/pkg/mod.py", "runner.py"]
    graph = build_dependency_graph(str(tmp_path), file_paths)

    edges = {(edge["from"], edge["to"]) for edge in graph["edges"]}
    assert ("runner.py", "pkg/mod.py") in edges
    assert ("runner.py", "src/pkg/mod.py") not in edges
