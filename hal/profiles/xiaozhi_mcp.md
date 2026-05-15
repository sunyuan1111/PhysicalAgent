# Robot Embodiment Declaration

This profile describes a XiaoZhi ESP32 robot exposed through the local MCP WebSocket control server.

## Identity

- **Name**: XiaoZhi MCP Robot
- **Type**: ESP32 voice robot / desktop robot / Otto-style robot with device-defined MCP tools
- **Runtime Topology**: PhysicalAgent HAL -> LAN WebSocket -> XiaoZhi firmware MCP server

## Sensors

- **Device status**: Available through `self.get_device_status` when the firmware exposes it
- **Battery**: Available through board-specific tools such as `self.battery.get_level`
- **Camera**: Available only on boards whose firmware exposes camera MCP tools

## Supported Actions

| Action | Parameters | Description |
|--------|------------|-------------|
| `connect_robot` | `robot_id` (optional) | Connect to the XiaoZhi local MCP WebSocket and initialize MCP |
| `check_connection` | `robot_id` (optional) | Check current connection state and reconnect when configured |
| `disconnect_robot` | `robot_id` (optional) | Close the WebSocket connection |
| `list_tools` | `robot_id` (optional) | Discover MCP tools exposed by the firmware |
| `call_tool` | `name`, `arguments` object, `timeout_s` (optional), `robot_id` (optional) | Call any MCP tool by name |
| `get_device_status` | `robot_id` (optional) | Call `self.get_device_status` |
| `set_volume` | `volume` 0-100, `robot_id` (optional) | Call `self.audio_speaker.set_volume` |
| `otto_action` | `action`, optional `steps`, `speed`, `direction`, `amount`, `arm_swing`, `robot_id` (optional) | Call `self.otto.action` on Otto-style firmware |
| `otto_home` / `home` | `robot_id` (optional) | Return Otto-style firmware to home pose |
| `otto_stop` / `stop` | `robot_id` (optional) | Stop/reset Otto-style firmware when `self.otto.stop` is available |

## Connection

- **Transport**: WebSocket JSON-RPC over LAN
- **Default endpoint**: `ws://192.168.66.237:8080/ws`
- **Preferred driver config keys**: `host`, `port`, `path`, `url`, `robot_id`, `connect_timeout_s`, `response_timeout_s`, `reconnect_interval_s`, `reconnect_policy`, `discover_on_connect`, `wait_for_responses`
- **Environment fallback**: `XIAOZHI_MCP_HOST`, `XIAOZHI_MCP_PORT`, `XIAOZHI_MCP_PATH`, `XIAOZHI_MCP_URL`, `XIAOZHI_MCP_ROBOT_ID`, `XIAOZHI_MCP_CONNECT_TIMEOUT_S`, `XIAOZHI_MCP_RESPONSE_TIMEOUT_S`, `XIAOZHI_MCP_RECONNECT_INTERVAL_S`, `XIAOZHI_MCP_WAIT_FOR_RESPONSES`
- **Watchdog CLI**: `python hal/hal_watchdog.py --driver xiaozhi_mcp --driver-config examples/xiaozhi_mcp_driver_config.json`

## Notes

- The XiaoZhi voice conversation pipeline is separate from this local control path. Voice ASR usually runs through the configured XiaoZhi backend, while this driver uses only the robot's local MCP control WebSocket.
- Always run `list_tools` first on unknown firmware. Board-specific tool names differ across XiaoZhi robots.
- Some firmware accepts local MCP WebSocket commands but does not broadcast JSON-RPC responses. For those builds, set `wait_for_responses` to `false` and use known tool names such as `self.otto.action` and `self.otto.stop`.
- For Otto-style robots, prefer short, low-speed first tests such as `otto_action` with `action=home`, `sit`, or one-step `walk`.
- Otto action names supported by the firmware include `walk`, `turn`, `jump`, `swing`, `moonwalk`, `bend`, `shake_leg`, `updown`, `whirlwind_leg`, `sit`, `showcase`, `home`, and, when hand servos exist, `hands_up`, `hands_down`, `hand_wave`, `windmill`, `takeoff`, `fitness`, `greeting`, `shy`, `radio_calisthenics`, `magic_circle`. Use `hand_wave` for waving; the driver also maps common aliases such as `wave` to `hand_wave`.
