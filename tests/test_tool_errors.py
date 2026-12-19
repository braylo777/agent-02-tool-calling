"""A failed tool must not crash the agent: the error goes back to the model as text (Rust Worker parity)."""
from agent02.agent import run_tool_agent, make_tools


def _loop(fetcher, call):
    replies = [{"tool_calls": [call]}, {"response": "done"}]
    seen = []
    def ai(_m, inp):
        seen.append(inp["messages"][-1]["content"])
        return replies.pop(0)
    return run_tool_agent(ai, "q", make_tools(fetcher)), seen


def test_fetch_exception_becomes_error_result():
    def boom(u, h=None):
        raise OSError("network down")
    r, seen = _loop(boom, {"name": "get_weather", "arguments": {"city": "Oslo"}})
    assert r["answer"] == "done"
    assert r["trace"][0]["result"] == "error: network down"
    assert "get_weather: error: network down" in seen[-1]


def test_forecast_without_current_gives_nan_not_crash():
    def f(u, h=None):
        if "geocoding" in u:
            return True, {"results": [{"name": "Oslo", "country": "NO", "latitude": 1, "longitude": 2}]}
        return False, None
    assert make_tools(f)["get_weather"]({"city": "Oslo"}) == "Oslo, NO: NaN°C, wind NaN km/h"


def test_non_object_or_non_string_arguments_are_empty():
    tools = make_tools(lambda u, h=None: (True, {"results": []}))
    assert tools["get_weather"](["Oslo"]) == "No city named "
    assert tools["get_weather"]({"city": 42}) == "No city named "
    r, _ = _loop(None, {"name": "calculator", "arguments": "6*7"})
    assert r["trace"][0]["result"] == "error: invalid expression"
