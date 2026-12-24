import importlib
import sys
import types
from unittest.mock import MagicMock, patch


def _load_generate_source_link():
    if "backend.agent" in sys.modules:
        return sys.modules["backend.agent"].generate_source_link

    try:
        from backend.agent import generate_source_link

        return generate_source_link
    except ModuleNotFoundError:
        dotenv_mod = types.ModuleType("dotenv")
        dotenv_mod.load_dotenv = lambda *args, **kwargs: False

        lc_openai = types.ModuleType("langchain_openai")
        lc_openai.ChatOpenAI = MagicMock()
        lc_openai.OpenAIEmbeddings = MagicMock()

        lg = types.ModuleType("langgraph")
        lg_graph = types.ModuleType("langgraph.graph")
        lg_graph.StateGraph = MagicMock()
        lg_graph.END = "END"

        stubs = {
            "dotenv": dotenv_mod,
            "langchain_openai": lc_openai,
            "langgraph": lg,
            "langgraph.graph": lg_graph,
        }
        with patch.dict(sys.modules, stubs):
            mod = importlib.import_module("backend.agent")
            return mod.generate_source_link


def test_valid_github_link_and_sha():
    fn = _load_generate_source_link()
    url = fn("src/app/main.py", "https://github.com/octocat/hello-world.git", "abc1234")
    assert url == "https://github.com/octocat/hello-world/blob/abc1234/src/app/main.py"


def test_rejects_spoofed_github_hosts_and_http():
    fn = _load_generate_source_link()
    for bad_url in (
        "https://evil.example/github.com/octocat/repo",
        "https://github.com.evil.example/octocat/repo",
        "http://github.com/octocat/repo",
        "https://github.com/only-owner",
    ):
        assert fn("a/b.py", bad_url) == "https://github.com/search?q=a%2Fb.py"


def test_encodes_special_chars_strips_traversal_and_validates_ref():
    fn = _load_generate_source_link()
    url = fn(
        "../dir with spaces/file#1.py",
        "https://github.com/octocat/repo",
        "not-a-sha/../../x",
    )
    assert url == "https://github.com/octocat/repo/blob/main/dir%20with%20spaces/file%231.py"
