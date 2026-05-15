# PhyAgentOS MomoAgent 插件

这个目录是一个 PhyAgentOS 外部插件草案，用于把 MomoAgent 机械臂以 **直接 SDK 控制** 的方式接入 PhyAgentOS。

它不要求启动 `momo_robot_service`，也不通过 HTTP API 控制机械臂。运行链路是：

```text
PhyAgentOS HAL Watchdog -> MomoAgentDriver -> runtime/momo_bridge.py -> soarmmoce_sdk -> 串口机械臂
```

## 目录结构

```text
integrations/phyagentos_momo_plugin/
├── PhyAgentOS_plugin.toml
├── pyproject.toml
├── phyagentos_momo_plugin/
│   ├── driver.py
│   └── profiles/momoagent.md
├── runtime/
│   ├── momo_bridge.py
│   ├── README.md
│   └── requirements.txt
└── tests/
```

## SDK 布局

当前插件已经内置 MomoAgent SDK：

```text
runtime/third_party/MomoAgent/sdk/
```

`runtime/momo_bridge.py` 会按以下顺序查找 `soarmmoce_sdk`：

1. `MOMOAGENT_SDK_SRC`
2. `$MOMOAGENT_REPO_ROOT/sdk/src`
3. 插件内 `runtime/third_party/MomoAgent/sdk/src`
4. 插件根目录或附近的 `sdk/src`

推荐保持插件自包含，不要求用户必须设置 `MOMOAGENT_REPO_ROOT`。如果要做成新的独立插件仓库，至少复制：

```text
integrations/phyagentos_momo_plugin/  -> 新插件仓库根目录
sdk/                                  -> 新插件仓库 runtime/third_party/MomoAgent/sdk/
```

不要复制：

- `.env` / `env`
- API keys
- `__pycache__`
- `.pytest_cache`
- runtime session/log 文件
- 其他机器人机器上的 calibration/config，除非你确认硬件一致

## 安装依赖

建议使用 MomoAgent README 中的 Python 3.12 conda 环境。最小 direct SDK 依赖：

```bash
conda create -n momoagent -c conda-forge python=3.12 pip pyyaml pybullet -y
conda activate momoagent
python -m pip install -U pip
python -m pip install -e ./sdk lerobot ftservo-python-sdk feetech-servo-sdk numpy scipy kinpy
```

如果插件已被复制成独立仓库，并且 SDK 位于 `runtime/third_party/MomoAgent/sdk/`：

```bash
python -m pip install -e ./runtime/third_party/MomoAgent/sdk
python -m pip install -r runtime/requirements.txt
```

## 本地调试

在插件根目录：

```bash
PYTHONDONTWRITEBYTECODE=1 python -B runtime/momo_bridge.py preflight --pretty
```

默认验证只跑不连接硬件的 `preflight`。下面命令可能连接真实串口或移动真实机械臂，只在确认现场安全后执行：

```bash
PYTHONDONTWRITEBYTECODE=1 python -B runtime/momo_bridge.py state --pretty

PYTHONDONTWRITEBYTECODE=1 python -B runtime/momo_bridge.py joint_delta \
  --params-json '{"joint":"shoulder_pan","delta_deg":3,"duration":1.0,"speed_percent":30}' \
  --pretty
```

真机联调顺序建议是：先 `preflight`，再 `state`，最后小动作。初始动作保持 `joint_delta <= 3` 到 `5` 度、`cartesian_delta <= 0.01 m`、`speed_percent <= 30`。

## 部署到 PhyAgentOS

根据 PhyAgentOS 插件文档，插件仓库根目录必须有 `PhyAgentOS_plugin.toml`。本目录已经具备这个结构。

在 PhysicalAgent/PhyAgentOS 主仓库中注册本地插件：

```bash
cd /Users/moce/code/PhysicalAgent

python - <<'PY'
from pathlib import Path
from hal.plugins import register_plugin, get_registry_path

plugin_path = Path("integrations/phyagentos_momo_plugin").resolve()
spec = register_plugin(plugin_path, source_url=str(plugin_path), ref="")
print(f"registered driver: {spec.driver_name}")
print(f"plugin repo: {spec.repo_path}")
print(f"registry: {get_registry_path()}")
PY
```

注册后可以启动 HAL Watchdog：

```bash
python -m hal.hal_watchdog --driver momoagent --workspace ~/.PhyAgentOS/workspace
```

`hal_watchdog.py` 会把 `phyagentos_momo_plugin/profiles/momoagent.md` 安装为 workspace 里的 `EMBODIED.md`，然后读取 `ACTION.md` 中的 pending action。

## ACTION.md 示例

PhyAgentOS 当前 action queue 格式是一个 Markdown 里的 JSON 代码块。下面是安全预检动作，不连接硬件：

````markdown
```json
{
  "schema_version": "PhyAgentOS.action_queue.v1",
  "actions": [
    {
      "id": "momo_preflight",
      "action_type": "momo_preflight",
      "parameters": {
        "connect": false
      },
      "status": "pending"
    }
  ]
}
```
````

读取真机状态会连接串口，但不会主动移动机械臂：

````markdown
```json
{
  "schema_version": "PhyAgentOS.action_queue.v1",
  "actions": [
    {
      "id": "momo_state",
      "action_type": "momo_state",
      "parameters": {},
      "status": "pending"
    }
  ]
}
```
````

小角度关节动作示例。真实运动前先确认上一步 `state` 正常，且机械臂周围无遮挡：

````markdown
```json
{
  "schema_version": "PhyAgentOS.action_queue.v1",
  "actions": [
    {
      "id": "momo_joint_delta_test",
      "action_type": "momo_joint_delta",
      "parameters": {
        "joint": "shoulder_pan",
        "delta_deg": 3,
        "duration": 1.0,
        "speed_percent": 30
      },
      "status": "pending"
    }
  ]
}
```
````
