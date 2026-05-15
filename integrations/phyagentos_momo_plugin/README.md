# PhyAgentOS MomoAgent Plugin

External PhyAgentOS plugin draft for direct MomoAgent arm control through `soarmmoce_sdk`.

Control path:

```text
PhyAgentOS HAL Watchdog -> MomoAgentDriver -> runtime/momo_bridge.py -> soarmmoce_sdk -> serial robot
```

This plugin does not require `momo_robot_service` or an HTTP API layer.

## Quick Test

```bash
PYTHONDONTWRITEBYTECODE=1 python -B runtime/momo_bridge.py preflight --pretty
```

`state`, motion, gripper, home, stop, and torque actions can connect to the serial bus or affect real hardware. Use them only during an intentional hardware session.

See [README_ZH.md](README_ZH.md) for the fuller Chinese integration notes.
