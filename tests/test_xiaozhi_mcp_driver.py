from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from hal.drivers.xiaozhi_mcp_driver import XiaoZhiMcpDriver


class FakeMcpClient:
    def __init__(self, *, fail_connect: bool = False) -> None:
        self.fail_connect = fail_connect
        self.is_connected = False
        self.calls: list[tuple[str, dict]] = []

    def connect(self) -> None:
        if self.fail_connect:
            raise RuntimeError("connect failed")
        self.is_connected = True

    def close(self) -> None:
        self.is_connected = False

    def initialize(self) -> dict:
        return {"protocolVersion": "2024-11-05"}

    def list_tools(self, *, with_user_tools: bool = True) -> list[dict]:
        return [
            {"name": "self.get_device_status"},
            {"name": "self.audio_speaker.set_volume"},
            {"name": "self.otto.action"},
            {"name": "self.otto.stop"},
        ]

    def call_tool(self, name: str, arguments: dict | None = None, *, timeout_s: float | None = None) -> dict:
        args = arguments or {}
        self.calls.append((name, dict(args)))
        return {
            "content": [{"type": "text", "text": f"ok:{name}:{args}"}],
            "isError": False,
        }

    def send_tool_call(self, name: str, arguments: dict | None = None) -> int:
        args = arguments or {}
        self.calls.append((name, dict(args)))
        return len(self.calls)


def _driver_with_fake_client(client: FakeMcpClient | None = None) -> tuple[XiaoZhiMcpDriver, FakeMcpClient]:
    client = client or FakeMcpClient()
    driver = XiaoZhiMcpDriver(
        host="127.0.0.1",
        port=8080,
        robot_id="xiaozhi_test",
        connect_timeout_s=0.1,
        response_timeout_s=0.1,
    )
    driver._build_client = lambda: client  # type: ignore[method-assign]
    return driver, client


def test_connect_list_disconnect_lifecycle() -> None:
    driver, client = _driver_with_fake_client()

    assert driver.execute_action("connect_robot", {}) == "XiaoZhi MCP connection established."
    assert client.is_connected is True
    assert driver.execute_action("check_connection", {}) == "connected"

    result = driver.execute_action("list_tools", {})
    assert "Available MCP tools (4)" in result
    assert "self.otto.action" in result

    runtime = driver.get_runtime_state()["robots"]["xiaozhi_test"]
    assert runtime["connection_state"]["status"] == "connected"
    assert runtime["mcp"]["tool_count"] == 4

    assert driver.execute_action("disconnect_robot", {}) == "XiaoZhi MCP connection closed."
    assert client.is_connected is False


def test_generic_call_tool_and_otto_action() -> None:
    driver, client = _driver_with_fake_client()

    result = driver.execute_action(
        "call_tool",
        {"name": "self.get_device_status", "arguments": {}},
    )
    assert "self.get_device_status -> ok:self.get_device_status:{}" in result

    result = driver.execute_action(
        "otto_action",
        {"action": "walk", "steps": 1, "speed": 1200, "direction": 1},
    )
    assert "self.otto.action -> ok:self.otto.action" in result
    assert client.calls[-1] == (
        "self.otto.action",
        {"action": "walk", "steps": 1, "speed": 1200, "direction": 1},
    )


def test_otto_action_maps_wave_alias_and_drops_bad_semantic_speed() -> None:
    driver, client = _driver_with_fake_client()

    result = driver.execute_action(
        "otto_action",
        {"action": "wave", "speed": 1},
    )

    assert "self.otto.action -> ok:self.otto.action" in result
    assert client.calls[-1] == ("self.otto.action", {"action": "hand_wave"})


def test_set_volume_validates_range() -> None:
    driver, client = _driver_with_fake_client()

    assert "self.audio_speaker.set_volume" in driver.execute_action("set_volume", {"volume": 30})
    assert client.calls[-1] == ("self.audio_speaker.set_volume", {"volume": 30})

    result = driver.execute_action("set_volume", {"volume": 101})
    assert result == "Error: volume must be between 0 and 100"


def test_connection_failure_returns_diagnostic() -> None:
    driver, _client = _driver_with_fake_client(FakeMcpClient(fail_connect=True))

    result = driver.execute_action("connect_robot", {})
    assert "Connection error" in result
    assert "connect failed" in result


def test_robot_id_mismatch_is_rejected() -> None:
    driver, _client = _driver_with_fake_client()

    result = driver.execute_action("list_tools", {"robot_id": "other"})
    assert result.startswith("Error: robot_id mismatch:")


def test_fire_and_forget_mode_sends_tool_call_without_waiting() -> None:
    driver, client = _driver_with_fake_client()
    driver.wait_for_responses = False

    result = driver.execute_action("otto_action", {"action": "sit"})

    assert result == "self.otto.action -> sent (request_id=1, no response expected)"
    assert client.calls[-1] == ("self.otto.action", {"action": "sit"})
