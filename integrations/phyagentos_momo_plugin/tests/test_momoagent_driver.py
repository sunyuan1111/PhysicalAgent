from __future__ import annotations

import sys
from pathlib import Path

import pytest


PLUGIN_ROOT = Path(__file__).resolve().parent.parent
PHYSICALAGENT_ROOT = PLUGIN_ROOT.parent.parent
if (PHYSICALAGENT_ROOT / "hal" / "base_driver.py").is_file():
    sys.path.insert(0, str(PHYSICALAGENT_ROOT))
sys.path.insert(0, str(PLUGIN_ROOT))

from phyagentos_momo_plugin.driver import MomoAgentDriver

try:
    from hal.base_driver import BaseDriver
except Exception:  # pragma: no cover - plugin-only test environments may not have PhyAgentOS
    BaseDriver = None


def test_action_alias_maps_to_bridge_action(monkeypatch):
    called = {}

    def fake_invoke(self, action, params):
        called["action"] = action
        called["params"] = params
        return {"ok": True, "action": action, "connected": False}, None

    monkeypatch.setattr(MomoAgentDriver, "_invoke_bridge", fake_invoke)
    driver = MomoAgentDriver()
    msg = driver.execute_action("momo_preflight", {})

    assert called["action"] == "preflight"
    assert "preflight" in msg.lower()


def test_joint_delta_is_routed(monkeypatch):
    called = {}

    def fake_invoke(self, action, params):
        called["action"] = action
        called["params"] = params
        return {"ok": True, "action": action}, None

    monkeypatch.setattr(MomoAgentDriver, "_invoke_bridge", fake_invoke)
    driver = MomoAgentDriver()
    msg = driver.execute_action("joint_delta", {"joint": "shoulder_pan", "delta_deg": 3})

    assert called["action"] == "joint_delta"
    assert called["params"]["delta_deg"] == 3
    assert "succeeded" in msg.lower()


def test_unknown_action_returns_error_string():
    driver = MomoAgentDriver()
    msg = driver.execute_action("__nonexistent__", {})
    assert "unknown momoagent action" in msg.lower()


def test_driver_uses_physicalagent_base_driver():
    if BaseDriver is None:
        pytest.skip("PhysicalAgent hal.base_driver is not importable")
    assert issubclass(MomoAgentDriver, BaseDriver)


def test_registered_external_driver_loads_and_profile_installs(monkeypatch, tmp_path):
    if BaseDriver is None:
        pytest.skip("PhysicalAgent HAL is not importable")

    monkeypatch.setenv("PhyAgentOS_PLUGIN_HOME", str(tmp_path / "plugins"))

    from hal.hal_watchdog import _install_profile
    from hal.drivers import load_driver, list_drivers
    from hal.plugins import get_registry_path, register_plugin

    spec = register_plugin(PLUGIN_ROOT, source_url=str(PLUGIN_ROOT), ref="")

    assert spec.driver_name == "momoagent"
    assert spec.module_path == "phyagentos_momo_plugin.driver"
    assert spec.class_name == "MomoAgentDriver"
    assert spec.profile_path == PLUGIN_ROOT / "phyagentos_momo_plugin" / "profiles" / "momoagent.md"
    assert get_registry_path().exists()
    assert "momoagent" in list_drivers()

    driver = load_driver("momoagent")
    assert isinstance(driver, BaseDriver)
    assert driver.get_profile_path() == PLUGIN_ROOT / "phyagentos_momo_plugin" / "profiles" / "momoagent.md"

    workspace = tmp_path / "workspace"
    _install_profile(driver, workspace)

    embodied = workspace / "EMBODIED.md"
    assert embodied.exists()
    assert "MomoAgent Direct SDK" in embodied.read_text(encoding="utf-8")
