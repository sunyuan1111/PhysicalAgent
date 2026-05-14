<div align="center">
  <h1>PhysicalAgent</h1>
  <p><b>A general robot development repository for building physical agents across simulation and real hardware.</b></p>
  <p>
    <a href="./README.md">English</a> | <a href="./README_zh.md">中文</a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/version-0.1.4.post4-blue" alt="Version">
    <img src="https://img.shields.io/badge/python-%3E%3D3.11-blue" alt="Python">
    <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
  </p>
</div>

## Overview

**PhysicalAgent** is a repository for developing general-purpose physical agents: robots and embodied systems that can perceive, plan, act, and improve through agent workflows.

The project focuses on a practical developer loop for robotics:

- express robot state, tasks, constraints, and action requests in transparent local files;
- connect an agent reasoning layer to a physical execution layer through a clean protocol;
- test workflows in simulation before moving to real robots;
- add new embodiments through HAL drivers, profiles, and plugins;
- support long-horizon, multi-step robot tasks instead of only single demo commands.

PhysicalAgent is intended to be a foundation for robot developers who want a common workspace for simulation, hardware abstraction, semantic navigation, perception, action execution, and multi-robot coordination.

## Relationship To PhyAgentOS

This repository is **PhysicalAgent**, not the upstream PhyAgentOS project. Some internal module names, CLI commands, workspace paths, and diagrams may still use `PhyAgentOS`, `PAOS`, or `paos` naming while the codebase is being adapted and stabilized.

> This project is built with architectural inspiration and selected MIT-licensed components from PhyAgentOS.  
> PhyAgentOS: https://github.com/PhyAgentOS/PhyAgentOS

PhyAgentOS is an open-source embodied-agent / robot development framework. PhysicalAgent builds on ideas from that project while positioning this repository as a general robot development stack.

## Core Ideas

- **State-as-a-File protocol**: robot state, environment state, actions, lessons, and skills are represented as Markdown files such as `ENVIRONMENT.md`, `ACTION.md`, `EMBODIED.md`, and `LESSONS.md`.
- **Cognitive / physical decoupling**: the reasoning agent proposes and verifies actions, while an independent HAL watchdog reads committed actions and executes them through the selected driver.
- **HAL-first robot integration**: robot-specific behavior lives behind drivers in `hal/drivers/`, with embodiment capabilities described by profiles in `hal/profiles/`.
- **Simulation-to-real workflow**: the built-in simulator provides a lightweight loop for validating task planning, action schemas, and state updates before running on physical hardware.
- **Plugin-oriented extension**: external robot capabilities can be added without rewriting the core agent loop.
- **Fleet-ready design**: the workspace model supports both single-robot development and shared-workspace multi-robot coordination.

## Architecture

PhysicalAgent is organized around two cooperating layers:

| Layer | Role | Main Areas |
| :--- | :--- | :--- |
| Agent layer | Plans, validates, and writes structured actions | `PhyAgentOS/`, templates, skills, workspace files |
| Physical layer | Watches actions, talks to hardware, updates world state | `hal/`, drivers, profiles, simulation |

At runtime, the agent and hardware layer communicate through local workspace files. This keeps the system inspectable: developers can see what the agent believes, what it intends to do, what action is pending, and what the robot reports after execution.

<div align="center">
  <img src="docs/imgs/PhyAgentOS_en.png" alt="PhysicalAgent architecture" width="900">
</div>

## Demo Scenarios

The repository includes assets and examples for several physical-agent workflows:

<div align="center">
  <img src="docs/imgs/setup.gif" alt="One-click robot arm setup" width="900">
  <br>
  Robot-arm deployment workflow for AgileX PIPER.
</div>

<div align="center">
  <img src="docs/imgs/XLeRobot.gif" alt="XLeRobot dual-arm workflow" width="900">
  <br>
  XLeRobot connection, status checking, chassis movement, and dual-arm control.
</div>

<div align="center">
  <img src="docs/imgs/SAM3.gif" alt="SAM3 grasping workflow" width="900">
  <br>
  Natural-language-driven grasping through SAM3.
</div>

<div align="center">
  <img src="docs/imgs/ReKep.gif" alt="ReKep grasping workflow" width="900">
  <br>
  Natural-language-driven grasping through ReKep.
</div>

<div align="center">
  <img src="docs/imgs/Franka_QA_Pick&Up.gif" alt="Franka pick and place workflow" width="900">
  <br>
  Real-time dialog and pick-and-place workflow on Franka Research 3.
</div>

## Quick Start

### 1. Install

```bash
cd PhysicalAgent
python -m venv .venv
source .venv/bin/activate
pip install -e .
pip install watchdog
```

The current Python package and CLI still use the upstream-compatible `PhyAgentOS` / `paos` namespace.

### 2. Initialize A Workspace

```bash
paos onboard
```

This creates the configuration and workspace files used by the agent and HAL layer. In single-robot mode, the default workspace is currently `~/.PhyAgentOS/workspace/`.

After onboarding, add the required model/API configuration in the generated config file before starting the agent.

### 3. Start The Physical Layer

Open a terminal for the HAL watchdog:

```bash
python hal/hal_watchdog.py --driver simulation
```

To use another driver:

```bash
python hal/hal_watchdog.py --driver <driver_name>
```

To pass driver-specific runtime configuration:

```bash
python hal/hal_watchdog.py \
  --driver <driver_name> \
  --driver-config path/to/driver.json
```

The driver config file must be a JSON object. Its keys are passed through to the selected driver as keyword arguments.

### 4. Start The Agent Layer

Open a second terminal:

```bash
paos agent
```

Example instruction:

> Look at what is on the table, then grasp the apple.

The agent writes an action request into the workspace. The HAL watchdog reads it, executes it through the selected driver, and writes the updated environment state back to the workspace.

## Repository Layout

```text
PhysicalAgent/
├── PhyAgentOS/              # Current agent runtime package and CLI namespace
│   ├── agent/               # Agent logic and workflows
│   ├── skills/              # Built-in agent skills
│   ├── templates/           # Workspace Markdown templates
│   └── ...
├── hal/                     # Hardware abstraction layer and simulation layer
│   ├── drivers/             # Robot and simulator drivers
│   ├── profiles/            # Embodiment capability profiles
│   ├── simulation/          # Local simulation utilities
│   └── hal_watchdog.py      # Action watcher and physical execution daemon
├── bridge/                  # Bridge utilities and integration code
├── docs/                    # Manuals, development guides, and reports
├── examples/                # Example workflows and usage snippets
├── scripts/                 # Helper scripts for deployment and plugins
├── tests/                   # Test suite
├── README.md                # English README
└── README_zh.md             # Chinese README
```

## Documentation

- [Documentation Hub](docs/README.md): documentation map and reading paths.
- [User Manual](docs/user_manual/README.md): installation, usage, fleet mode, and embodiment guides.
- [Development Guide](docs/user_development_guide/README.md): communication protocol, HAL drivers, plugins, perception, and ROS2 integration.
- [Simulation Guide](docs/README_paos_env.md): built-in simulation and Isaac Sim setup.

Some documentation pages still retain upstream naming while the repository is being migrated toward PhysicalAgent terminology.

## Supported Development Targets

PhysicalAgent is designed around a driver/profile model. Availability depends on local hardware, SDKs, and driver configuration.

| Target | Status | Notes |
| :--- | :--- | :--- |
| Built-in simulator | Supported | Lightweight file-backed simulation loop |
| AgileX PIPER | Supported / examples included | Robot-arm workflows with SAM3 and ReKep examples |
| XLeRobot | Supported / examples included | Dual-arm and chassis-control workflows |
| Unitree Go2 | Partial | Mobility and semantic-navigation oriented workflows |
| Unitree G1 | Partial | Navigation and simulation profiles included |
| Franka Research 3 | Supported / examples included | Dialog, visual reasoning, and pick-and-place workflows |
| Dobot Nova 2 | Supported / examples included | ReKep-oriented manipulation workflow |
| IoT devices | Experimental | Voice and device-control integrations are evolving |

New robots can be integrated by adding a HAL driver, an embodiment profile, and any required runtime configuration.

## Contributing

Issues and pull requests are welcome. For architecture and extension details, start with:

- [Development Guide](docs/user_development_guide/README.md)
- [HAL Driver Guide](docs/user_development_guide/HAL_DRIVER.md)
- [Plugin Development Guide](docs/user_development_guide/PLUGIN_DEVELOPMENT_GUIDE.md)

## License And Attribution

PhysicalAgent is released under the MIT License. See [LICENSE](LICENSE).

This project is built with architectural inspiration and selected MIT-licensed components from PhyAgentOS.  
PhyAgentOS: https://github.com/PhyAgentOS/PhyAgentOS

Additional thanks to [nanobot](https://github.com/HKUDS/nanobot) for the lightweight agent framework that influenced parts of the stack.
