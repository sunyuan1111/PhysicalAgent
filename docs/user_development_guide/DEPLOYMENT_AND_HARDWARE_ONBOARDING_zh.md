# 部署环境与陌生硬件接入说明

本文只说明两件事：

1. 如何把 PhysicalAgent/PhyAgentOS 的运行环境部署起来。
2. 如何把一个陌生硬件接入系统，并以小智 MCP 接入为例说明落地方式。

## 一、部署环境

PhysicalAgent 的运行时可以理解为两层：

| 层级 | 入口 | 职责 |
|---|---|---|
| Agent 层 | `paos agent` / `paos gateway` | 理解用户意图、规划任务、写入动作队列 |
| HAL 层 | `python hal/hal_watchdog.py` | 读取 `ACTION.md`，调用硬件 driver 执行动作，回写 `ENVIRONMENT.md` |

两层通过同一个工作区通信，默认工作区是：

```text
~/.PhyAgentOS/workspace/
```

常见文件包括：

| 文件 | 作用 |
|---|---|
| `ENVIRONMENT.md` | 当前环境、机器人运行态和传感状态 |
| `ACTION.md` | 待执行动作队列 |
| `EMBODIED.md` | 当前机器人能力说明，由 watchdog 从 `hal/profiles/*.md` 安装 |
| `LESSONS.md` | 失败经验、动作拒绝原因和运行反馈 |

### 1.1 基础依赖

建议在 Ubuntu、macOS 或一台能访问硬件网络/串口/CAN/SDK 的开发机上部署。

| 依赖 | 建议版本 | 说明 |
|---|---|---|
| Python | 3.11 或 3.12 | 主运行时依赖 |
| Git | 任意较新版本 | 拉取仓库和插件 |
| LLM API Key | 按使用的模型提供方准备 | OpenAI、OpenRouter、Azure OpenAI 或兼容服务 |
| Node.js | 18+ | 仅桥接、渠道或前端相关功能需要 |
| 硬件 SDK/系统依赖 | 取决于设备 | 例如串口权限、CAN 驱动、ROS2、厂商 SDK 等 |

真实硬件接入时，优先使用源码部署。这样便于安装厂商 SDK、打开本机串口/USB/CAN 设备、调试网络连接，并且可以直接修改 driver。

### 1.2 安装项目

在仓库根目录执行：

```bash
cd PhysicalAgent
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
pip install -e .
pip install watchdog
```

安装后会得到 `paos` CLI。当前 Python package 和 CLI 仍沿用 `PhyAgentOS` / `paos` 命名。

### 1.3 配置模型提供方

初始化前后都可以编辑配置文件：

```text
~/.PhyAgentOS/config.json
```

一个最小配置示例：

```json
{
  "agents": {
    "defaults": {
      "model": "openrouter/openai/gpt-4o-mini",
      "workspace": "~/.PhyAgentOS/workspace"
    }
  },
  "providers": {
    "openrouter": {
      "api_key": "YOUR_API_KEY"
    }
  }
}
```

如果使用 OpenAI、Azure OpenAI 或本地兼容网关，把 `model` 和 `providers` 改成对应提供方即可。硬件接入文档通常不应写入真实密钥。

### 1.4 初始化工作区

执行：

```bash
paos onboard
```

它会创建或更新：

- `~/.PhyAgentOS/config.json`
- `~/.PhyAgentOS/workspace/`
- 工作区模板文件，例如 `ENVIRONMENT.md`、`ACTION.md`、`EMBODIED.md`

每次升级模板、切换机器或重建环境后，建议重新执行一次 `paos onboard`。

### 1.5 验证基础闭环

先不接真实硬件，用内置仿真确认 Agent 层和 HAL 层可以通信。

终端 A 启动 HAL watchdog：

```bash
python hal/hal_watchdog.py --driver simulation
```

终端 B 启动 Agent：

```bash
paos agent
```

也可以直接给一次消息：

```bash
paos agent -m "环境里有什么"
```

如果 `ACTION.md` 被写入、watchdog 能执行动作、`ENVIRONMENT.md` 能更新，说明基础部署已经可用。

### 1.6 启动真实硬件 driver

真实硬件通常需要一个 driver 配置文件。命令模式是：

```bash
python hal/hal_watchdog.py \
  --driver <driver_name> \
  --driver-config examples/<driver_name>_driver_config.json
```

`--driver-config` 必须是 JSON object。里面的字段会作为关键字参数传给对应 driver 的 `__init__`。

例如小智 MCP：

```bash
python hal/hal_watchdog.py \
  --driver xiaozhi_mcp \
  --driver-config examples/xiaozhi_mcp_driver_config.json
```

watchdog 启动后会做几件事：

1. 根据 `--driver` 从 `hal/drivers/__init__.py` 加载 driver。
2. 把该 driver 的 profile 复制到工作区 `EMBODIED.md`。
3. 读取 `ENVIRONMENT.md` 初始化场景。
4. 轮询 `ACTION.md`。
5. 调用 `driver.execute_action(action_type, parameters)` 执行动作。
6. 把执行结果和运行态写回 `ACTION.md` / `ENVIRONMENT.md`。

## 二、陌生硬件接入流程（以小智为例）

接入陌生硬件时，核心不是让 Agent 直接理解设备 SDK，而是把设备封装成统一的 HAL driver 和 profile。

最小接入单元包含：

| 文件/模块 | 作用 | 小智示例 |
|---|---|---|
| Driver | 把系统动作映射到硬件 API | `hal/drivers/xiaozhi_mcp_driver.py` |
| Profile | 告诉 Agent 这台硬件是什么、能做什么、动作参数是什么 | `hal/profiles/xiaozhi_mcp.md` |
| Driver 注册 | 让 watchdog 能通过短名称加载 driver | `hal/drivers/__init__.py` 中的 `xiaozhi_mcp` |
| Driver 配置 | 保存 IP、端口、超时、设备 ID 等运行参数 | `examples/xiaozhi_mcp_driver_config.json` |
| 测试 | 不依赖真机或低风险验证动作路由 | `tests/test_xiaozhi_mcp_driver.py` |

### 2.1 先摸清陌生硬件

接入前先确认以下信息：

| 问题 | 需要得到的答案 |
|---|---|
| 连接方式是什么？ | LAN、WebSocket、HTTP、串口、USB、CAN、ROS2、ZMQ、SDK 等 |
| 硬件如何鉴权？ | token、配对码、串口权限、局域网白名单等 |
| 最小安全动作是什么？ | `connect`、`status`、`stop`、`home`、`disconnect` |
| 哪些动作会造成物理运动？ | 移动、转向、机械臂运动、夹爪、电机、舵机等 |
| 状态如何读取？ | 电量、连接状态、当前姿态、工具列表、错误码、传感器数据 |
| 是否支持 dry-run 或只读模式？ | 初次接入优先只读，确认后再开放运动动作 |
| 失败时如何停机？ | 紧急停止、断电、软件 stop、速度限制、人工接管 |

这一步的产物是一份动作表。建议先只接入低风险动作：

- `connect_robot`
- `check_connection`
- `disconnect_robot`
- `get_status` / `get_device_status`
- `stop`
- `home`

确认稳定后，再增加移动、抓取、转向、播放音频等能力。

### 2.2 定义动作 schema

Profile 是给 Agent 和 Critic 看的硬件说明书。它应说明：

- 设备身份：名称、类型、运行拓扑。
- 传感器：能读取哪些状态。
- 支持动作：`action_type`、参数、范围和含义。
- 连接方式：协议、默认地址、配置字段。
- 安全约束：速度限制、工作空间、首次测试建议。

小智 profile 已经定义在：

```text
hal/profiles/xiaozhi_mcp.md
```

其中动作包括：

| 动作 | 作用 |
|---|---|
| `connect_robot` | 连接小智本地 MCP WebSocket |
| `check_connection` | 检查连接状态，必要时自动重连 |
| `disconnect_robot` | 关闭连接 |
| `list_tools` | 枚举固件暴露的 MCP tools |
| `call_tool` | 按工具名调用任意 MCP tool |
| `get_device_status` | 调用 `self.get_device_status` |
| `set_volume` | 调用 `self.audio_speaker.set_volume` |
| `otto_action` | 调用 Otto 风格动作，例如 `walk`、`sit`、`home`、`hand_wave` |
| `otto_home` / `home` | 回到初始姿态 |
| `otto_stop` / `stop` | 停止或复位 |

陌生硬件可以仿照这个结构，把设备 SDK 或协议里的原生命令收敛成少量稳定的 `action_type`。

### 2.3 实现 HAL driver

所有内置 driver 都继承：

```text
hal/base_driver.py
```

必须实现四个方法：

| 方法 | 作用 |
|---|---|
| `get_profile_path()` | 返回 profile 文件路径 |
| `load_scene(scene)` | 从 `ENVIRONMENT.md` 初始化内部场景 |
| `execute_action(action_type, params)` | 执行动作并返回人类可读结果 |
| `get_scene()` | 返回当前环境状态，用于回写 `ENVIRONMENT.md` |

建议实现这些可选方法：

| 方法 | 作用 |
|---|---|
| `connect()` | 建立连接 |
| `disconnect()` | 关闭连接 |
| `is_connected()` | 返回连接状态 |
| `health_check()` | 轻量健康检查 |
| `get_runtime_state()` | 返回连接、电量、导航、工具列表等运行态 |
| `close()` | 释放硬件资源 |

小智 driver 的模式是：

1. `XiaoZhiMcpWebSocketClient` 负责底层 WebSocket JSON-RPC/MCP 通信。
2. `XiaoZhiMcpDriver` 负责实现 `BaseDriver` 接口。
3. `execute_action()` 把系统动作分发到具体 MCP tool。
4. `get_runtime_state()` 把连接状态、工具列表和错误信息回写到 `ENVIRONMENT.md`。

陌生硬件也建议保持同样分层：

- 底层 client 只负责协议通信。
- driver 只负责动作映射、参数校验、状态回写。
- profile 只负责把能力说清楚。

### 2.4 注册 driver

内置 driver 需要在：

```text
hal/drivers/__init__.py
```

注册短名称：

```python
DRIVER_REGISTRY: dict[str, str] = {
    "xiaozhi_mcp": "hal.drivers.xiaozhi_mcp_driver.XiaoZhiMcpDriver",
}
```

陌生硬件可以新增：

```python
DRIVER_REGISTRY: dict[str, str] = {
    "my_device": "hal.drivers.my_device_driver.MyDeviceDriver",
}
```

之后 watchdog 就可以这样启动：

```bash
python hal/hal_watchdog.py --driver my_device
```

如果硬件依赖很重、包含厂商私有 SDK、需要独立发版，优先做成外部插件，而不是直接放进主仓库。

### 2.5 编写 driver 配置

driver 配置放在 `examples/` 下，便于复用和现场修改。

小智示例：

```json
{
  "host": "192.168.66.237",
  "port": 8080,
  "path": "/ws",
  "robot_id": "xiaozhi_robot_001",
  "connect_timeout_s": 2.0,
  "response_timeout_s": 2.0,
  "reconnect_interval_s": 5.0,
  "reconnect_policy": "auto",
  "discover_on_connect": false,
  "wait_for_responses": false
}
```

字段含义：

| 字段 | 说明 |
|---|---|
| `host` / `port` / `path` | 小智本地 MCP WebSocket 地址，组成 `ws://host:port/path` |
| `robot_id` | 写入运行态的机器人 ID |
| `connect_timeout_s` | 建连超时 |
| `response_timeout_s` | 等待 MCP 响应的超时 |
| `reconnect_interval_s` | 自动重连间隔 |
| `reconnect_policy` | 重连策略，`auto` 表示健康检查时自动尝试重连 |
| `discover_on_connect` | 连接后是否自动 `list_tools` |
| `wait_for_responses` | 固件是否会返回 JSON-RPC 响应 |

有些小智固件能接收 MCP WebSocket 指令，但不返回完整 JSON-RPC 响应。这种情况下保持：

```json
{
  "wait_for_responses": false,
  "discover_on_connect": false
}
```

如果固件支持响应和工具枚举，可以改成：

```json
{
  "wait_for_responses": true,
  "discover_on_connect": true
}
```

陌生硬件的配置也应遵循同样原则：只放运行参数，不放业务逻辑。常见字段包括：

- `host`
- `port`
- `url`
- `robot_id`
- `serial_port`
- `baudrate`
- `can_interface`
- `connect_timeout_s`
- `response_timeout_s`
- `safe_max_speed`
- `dry_run`
- `enable_motion`

### 2.6 启动小智接入

确认小智和运行 PhysicalAgent 的电脑在同一个局域网，并且固件已经打开本地 MCP WebSocket 服务。

编辑：

```text
examples/xiaozhi_mcp_driver_config.json
```

把 `host` 改成小智设备 IP。

启动 watchdog：

```bash
python hal/hal_watchdog.py \
  --driver xiaozhi_mcp \
  --driver-config examples/xiaozhi_mcp_driver_config.json
```

启动后检查：

- 终端里是否打印 `Driver : xiaozhi_mcp`
- 是否安装了 `EMBODIED.md`
- `~/.PhyAgentOS/workspace/ENVIRONMENT.md` 中是否出现 `xiaozhi_robot_001`
- 连接状态是否为 `connected`、`disconnected` 或带有明确 `last_error`

### 2.7 直接写 ACTION.md 测试

初次接入陌生硬件时，建议先直接写 `ACTION.md`，不要一开始就让 Agent 自由规划。

工作区路径：

```text
~/.PhyAgentOS/workspace/ACTION.md
```

连接测试：

```json
{
  "schema_version": "PhyAgentOS.action_queue.v1",
  "actions": [
    {
      "id": "xiaozhi_connect",
      "action_type": "connect_robot",
      "parameters": {
        "robot_id": "xiaozhi_robot_001"
      },
      "status": "pending"
    }
  ]
}
```

如果 `wait_for_responses=true`，可以测试工具枚举：

```json
{
  "schema_version": "PhyAgentOS.action_queue.v1",
  "actions": [
    {
      "id": "xiaozhi_list_tools",
      "action_type": "list_tools",
      "parameters": {
        "robot_id": "xiaozhi_robot_001"
      },
      "status": "pending"
    }
  ]
}
```

低风险动作测试：

```json
{
  "schema_version": "PhyAgentOS.action_queue.v1",
  "actions": [
    {
      "id": "xiaozhi_home",
      "action_type": "otto_action",
      "parameters": {
        "robot_id": "xiaozhi_robot_001",
        "action": "home"
      },
      "status": "pending"
    }
  ]
}
```

如果硬件没有返回响应，watchdog 会在 `wait_for_responses=false` 时采用 fire-and-forget 模式，`ACTION.md` 里的结果会类似：

```text
self.otto.action -> sent (request_id=1, no response expected)
```

### 2.8 通过 Agent 调用

确认直接写 `ACTION.md` 可用后，再启动 Agent：

```bash
paos agent
```

可以用明确、低风险的指令验证：

```text
检查小智连接状态。
```

```text
让小智回到初始姿态。
```

```text
把小智音量设置为 30。
```

Agent 会读取工作区里的 `EMBODIED.md`，知道小智支持哪些动作，然后把动作写入 `ACTION.md`。watchdog 执行后会把结果回写。

### 2.9 陌生硬件接入 checklist

把小智示例抽象成通用流程：

1. 确认硬件通信方式和最小安全动作。
2. 写 `hal/profiles/<device>.md`，先声明身份、连接方式、状态读取、低风险动作和安全限制。
3. 写 `hal/drivers/<device>_driver.py`，继承 `BaseDriver`。
4. 在 driver 内完成参数校验，尤其是速度、角度、距离、时间、目标 ID。
5. 实现 `connect()`、`disconnect()`、`health_check()`、`get_runtime_state()`。
6. 在 `hal/drivers/__init__.py` 注册 `<device>` 短名称。
7. 写 `examples/<device>_driver_config.json`，不要把密钥和现场敏感信息提交到仓库。
8. 先用 mock client 写单元测试，确认动作路由和参数校验。
9. 再用真实硬件跑只读动作：连接、状态、电量、工具列表。
10. 最后开放运动动作：`home`、`stop`、短距离移动、低速度动作。
11. 通过直接写 `ACTION.md` 验证。
12. 通过 `paos agent` 验证自然语言到动作执行闭环。

接入完成的判断标准：

- watchdog 能稳定加载新 driver。
- `EMBODIED.md` 能正确说明硬件能力。
- `ACTION.md` 中的动作能被执行并写回结果。
- `ENVIRONMENT.md` 中能看到连接状态和关键运行态。
- 断连、超时、参数错误、硬件异常都有可读的错误信息。
- 至少有一组不依赖真实硬件的 mock 测试覆盖动作分发逻辑。
