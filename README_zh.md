<div align="center">
  <h1>PhysicalAgent</h1>
  <p><b>面向通用机器人开发的 Physical Agent 仓库，支持从仿真到真实硬件的具身智能工作流。</b></p>
  <p>
    <a href="./README.md">English</a> | <a href="./README_zh.md">中文</a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/version-0.1.4.post4-blue" alt="Version">
    <img src="https://img.shields.io/badge/python-%3E%3D3.11-blue" alt="Python">
    <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
  </p>
</div>

## 项目简介

**PhysicalAgent** 是一个面向通用机器人开发的仓库，用于构建能够感知、规划、执行并持续改进的 physical agent / 具身智能系统。

本项目关注机器人开发中的实际闭环：

- 用透明的本地文件描述机器人状态、环境状态、任务约束和动作请求；
- 通过清晰协议连接智能体推理层和物理执行层；
- 先在仿真中验证任务流程，再迁移到真实机器人；
- 通过 HAL driver、机器人 profile 和插件机制接入新的本体；
- 支持长程、多步骤任务，而不只是单条 demo 指令。

PhysicalAgent 的目标是为机器人开发者提供一个统一工作区，用于组织仿真、硬件抽象、语义导航、感知、动作执行和多机器人协同。

## 与 PhyAgentOS 的关系

本仓库是 **PhysicalAgent**，不是上游 PhyAgentOS 项目。当前代码中部分内部模块名、CLI 命令、工作区路径和架构图仍可能保留 `PhyAgentOS`、`PAOS` 或 `paos` 命名，这是为了兼容已有组件，并会随着项目演进逐步整理。

> This project is built with architectural inspiration and selected MIT-licensed components from PhyAgentOS.  
> PhyAgentOS: https://github.com/PhyAgentOS/PhyAgentOS

PhyAgentOS 是一个开源的具身智能 / 机器人开发框架。PhysicalAgent 借鉴了其中的架构思想，并复用了部分 MIT License 许可组件，同时将本仓库定位为面向通用机器人开发的 Physical Agent 技术栈。

## 核心思想

- **State-as-a-File 协议**：通过 `ENVIRONMENT.md`、`ACTION.md`、`EMBODIED.md`、`LESSONS.md` 等 Markdown 文件表达环境、动作、能力和经验。
- **认知层与物理层解耦**：智能体负责规划、校验并写入结构化动作；HAL watchdog 独立监听动作文件，并通过选定 driver 执行动作。
- **HAL 优先的机器人接入**：具体机器人能力封装在 `hal/drivers/` 中，机器人能力约束由 `hal/profiles/` 下的 profile 描述。
- **从仿真到真机的开发路径**：内置轻量仿真闭环，可先验证任务规划、动作 schema 和状态更新，再迁移到真实硬件。
- **插件化扩展**：新的机器人能力可以以插件或 driver 的方式接入，不需要重写核心 agent loop。
- **面向多机器人协同**：工作区模型同时支持单机器人开发和共享工作区下的 fleet / 多机器人协同。

## 架构

PhysicalAgent 由两个协作层组成：

| 层级 | 作用 | 主要目录 |
| :--- | :--- | :--- |
| Agent 层 | 规划、校验并写入结构化动作 | `PhyAgentOS/`、templates、skills、workspace files |
| Physical 层 | 监听动作、连接硬件、回写世界状态 | `hal/`、drivers、profiles、simulation |

运行时，智能体和硬件层通过本地工作区文件通信。开发者可以直接检查智能体当前理解的环境、即将执行的动作、机器人能力约束以及执行后的环境状态。

<div align="center">
  <img src="docs/imgs/PhyAgentOS_zh.png" alt="PhysicalAgent architecture" width="900">
</div>

## 演示场景

仓库中包含多个 physical agent 工作流相关的演示素材和示例：

<div align="center">
  <img src="docs/imgs/setup.gif" alt="Robot arm setup" width="900">
  <br>
  AgileX PIPER 机械臂部署流程。
</div>

<div align="center">
  <img src="docs/imgs/XLeRobot.gif" alt="XLeRobot dual-arm workflow" width="900">
  <br>
  XLeRobot 接入、状态检查、底盘移动与双臂控制流程。
</div>

<div align="center">
  <img src="docs/imgs/SAM3.gif" alt="SAM3 grasping workflow" width="900">
  <br>
  基于 SAM3 的自然语言驱动抓取流程。
</div>

<div align="center">
  <img src="docs/imgs/ReKep.gif" alt="ReKep grasping workflow" width="900">
  <br>
  基于 ReKep 的自然语言驱动抓取流程。
</div>

<div align="center">
  <img src="docs/imgs/Franka_QA_Pick&Up.gif" alt="Franka pick and place workflow" width="900">
  <br>
  Franka Research 3 上的实时对话、视觉理解与 pick-and-place 流程。
</div>

## 快速开始

### 1. 安装

```bash
cd PhysicalAgent
python -m venv .venv
source .venv/bin/activate
pip install -e .
pip install watchdog
```

当前 Python package 和 CLI 仍沿用上游兼容命名空间 `PhyAgentOS` / `paos`。

### 2. 初始化工作区

```bash
paos onboard
```

该命令会生成智能体层和 HAL 层需要使用的配置与工作区文件。单机器人模式下，默认工作区当前为 `~/.PhyAgentOS/workspace/`。

初始化后，请在生成的配置文件中补充模型/API 配置，再启动 agent。

### 3. 启动物理执行层

打开一个终端，启动 HAL watchdog：

```bash
python hal/hal_watchdog.py --driver simulation
```

使用其他 driver：

```bash
python hal/hal_watchdog.py --driver <driver_name>
```

向 driver 传递运行时配置：

```bash
python hal/hal_watchdog.py \
  --driver <driver_name> \
  --driver-config path/to/driver.json
```

其中 driver config 必须是 JSON object，其字段会作为关键字参数透传给选定 driver。

### 4. 启动 Agent 层

打开第二个终端：

```bash
paos agent
```

示例指令：

> 看看桌子上有什么，然后把那个苹果抓起来。

Agent 会把动作请求写入工作区；HAL watchdog 读取后通过选定 driver 执行动作，并将更新后的环境状态写回工作区。

## 仓库结构

```text
PhysicalAgent/
├── PhyAgentOS/              # 当前 agent runtime package 和 CLI 命名空间
│   ├── agent/               # Agent 逻辑与工作流
│   ├── skills/              # 内置 agent skills
│   ├── templates/           # Workspace Markdown 模板
│   └── ...
├── hal/                     # 硬件抽象层与仿真层
│   ├── drivers/             # 机器人和仿真 driver
│   ├── profiles/            # 机器人能力 profile
│   ├── simulation/          # 本地仿真工具
│   └── hal_watchdog.py      # 动作监听与物理执行守护进程
├── bridge/                  # 桥接与集成工具
├── docs/                    # 用户手册、开发指南与技术报告
├── examples/                # 示例工作流与使用片段
├── scripts/                 # 部署和插件辅助脚本
├── tests/                   # 测试代码
├── README.md                # 英文说明
└── README_zh.md             # 中文说明
```

## 文档

- [文档中心](docs/README_zh.md)：文档地图和按角色组织的阅读路径。
- [用户手册](docs/user_manual/README_zh.md)：安装、基础使用、fleet 模式和机器人本体接入。
- [开发手册](docs/user_development_guide/README_zh.md)：通信协议、HAL driver、插件、感知导航和 ROS2 集成。
- [仿真指南](docs/README_paos_env_zh.md)：内置仿真和 Isaac Sim 环境配置。

部分文档页面仍保留上游命名，后续会逐步迁移到 PhysicalAgent 术语。

## 支持的开发目标

PhysicalAgent 围绕 driver/profile 模型设计。具体可用性取决于本地硬件、SDK 和 driver 配置。

| 目标 | 状态 | 说明 |
| :--- | :--- | :--- |
| 内置仿真器 | 支持 | 基于文件协议的轻量仿真闭环 |
| AgileX PIPER | 支持 / 含示例 | 机械臂任务，含 SAM3 和 ReKep 工作流示例 |
| XLeRobot | 支持 / 含示例 | 双臂与底盘控制工作流 |
| Unitree Go2 | 部分支持 | 面向移动和语义导航的工作流 |
| Unitree G1 | 部分支持 | 已包含导航和仿真 profile |
| Franka Research 3 | 支持 / 含示例 | 对话、视觉理解和 pick-and-place 工作流 |
| Dobot Nova 2 | 支持 / 含示例 | 面向 ReKep 的操作任务工作流 |
| IoT 设备 | 实验中 | 语音和设备控制集成仍在演进 |

接入新机器人通常需要新增 HAL driver、机器人 profile 和必要的运行时配置。

## 参与贡献

欢迎提交 Issue 和 Pull Request。架构与扩展开发可以从以下文档开始：

- [开发手册](docs/user_development_guide/README_zh.md)
- [HAL Driver 指南](docs/user_development_guide/HAL_DRIVER_zh.md)
- [插件开发指南](docs/user_development_guide/PLUGIN_DEVELOPMENT_GUIDE_zh.md)

## License 与致谢

PhysicalAgent 使用 MIT License 发布。详见 [LICENSE](LICENSE)。

This project is built with architectural inspiration and selected MIT-licensed components from PhyAgentOS.  
PhyAgentOS: https://github.com/PhyAgentOS/PhyAgentOS

同时感谢 [nanobot](https://github.com/HKUDS/nanobot) 提供的轻量级 agent framework 思路，本仓库的部分设计受其启发。
