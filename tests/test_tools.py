from subscription_agent.config import Settings
from subscription_agent.tools import build_tools


def test_agent_exposes_required_tool_names(tmp_path):
    settings = Settings("key", "model", tmp_path / "data.json", "https://example.test", 1)
    assert [tool.name for tool in build_tools(settings)] == ["get_obligations", "convert_currency"]

