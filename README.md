<h1 align="center">Robocon WheelDog 2026</h1>
<p align="center">Reinforcement Learning for Wheeled-Legged Locomotion</p>

<p align="center">
  <a href="https://github.com/isaac-sim/IsaacLab"><img alt="Isaac Lab" src="https://img.shields.io/badge/Isaac%20Lab-344054?style=flat-square"></a>
  <a href="https://pytorch.org/"><img alt="PyTorch" src="https://img.shields.io/badge/PyTorch-344054?style=flat-square"></a>
  <a href="https://github.com/google-deepmind/mujoco"><img alt="MuJoCo" src="https://img.shields.io/badge/MuJoCo-344054?style=flat-square"></a>
  <a href="https://docs.ros.org/en/humble/index.html"><img alt="ROS 2" src="https://img.shields.io/badge/ROS%202-344054?style=flat-square"></a>
  <a href="https://onnx.ai/"><img alt="ONNX" src="https://img.shields.io/badge/ONNX-344054?style=flat-square"></a>
  <a href="https://isocpp.org/"><img alt="C++" src="https://img.shields.io/badge/C%2B%2B-344054?style=flat-square"></a>
</p>

<p align="center"><strong>English</strong> · <a href="README_CN.md">简体中文</a></p>

## Overview

Robocon WheelDog 2026 is a four-wheeled, legged robot for challenging terrain in Robocon. The project uses PPO in Isaac Lab to train for platform climbing, blind stair traversal, rear-wheel balancing and driving, and autonomous fall recovery.

The workflow connects policy training in Isaac Lab, Sim2Sim validation in MuJoCo, and an embedded deployment path targeting RDK X5.

## Motion Showcase

| Task | Isaac Lab | MuJoCo |
| --- | :---: | :---: |
| **85 cm platform climbing** | <img src="docs/media/platform80cm_isaaclab.gif" width="320" alt="85 cm platform climbing in Isaac Lab"> | <img src="docs/media/platform80cm_mujoco.gif" width="320" alt="85 cm platform climbing in MuJoCo"> |
| **25 cm blind stair traversal** | <img src="docs/media/stair25cm_isaaclab.gif" width="320" alt="25 cm blind stair traversal in Isaac Lab"> | <img src="docs/media/stair25cm_mujoco.gif" width="320" alt="25 cm blind stair traversal in MuJoCo"> |
| **Rear-wheel locomotion and turning** | <img src="docs/media/biped_turns_isaaclab.gif" width="320" alt="Rear-wheel driving and turning in Isaac Lab"> | <img src="docs/media/biped_turns_mujoco.gif" width="320" alt="Rear-wheel driving and turning in MuJoCo"> |
| **Autonomous fall recovery (from the back)** | <img src="docs/media/recovery_supine_isaaclab.gif" width="320" alt="Supine recovery in Isaac Lab"> | <img src="docs/media/recovery_supine_mujoco.gif" width="320" alt="Supine recovery in MuJoCo"> |

The GIFs show simulation runs. See [Performance](#performance) for the evidence status.

## Technical Highlights

- **Terrain-adaptive rewards.** In platform training, height scans estimate local flatness and adjust body posture and joint penalties. This encourages stable motion on flat ground while allowing the pitch and leg movement needed for climbing. [Reward design](docs/methodology.md#terrain-adaptive-reward--地形自适应奖励)
- **Blind locomotion on challenging terrain.** The asymmetric Actor–Critic gives the Actor proprioceptive history and velocity commands, while the Critic also receives privileged terrain heights during training. A terrain curriculum increases obstacle difficulty as the robot progresses. At inference, the blind Actor uses IMU and motor feedback without a camera or terrain scanner. [Training methodology](docs/methodology.md)
- **Task-specific reinforcement learning.** Platform climbing, blind stair traversal and rear-wheel locomotion have dedicated training configurations. The platform task also trains fall recovery from randomized side and back poses on flat terrain. [Task designs](docs/methodology.md)
- **Sim2Sim and embedded deployment.** MuJoCo replays the TorchScript Actor. The deployment path exports ONNX for inference on RDK X5 and uses C++ and ROS 2 for separate policy and motor control loops. Integration checks cover observation history, IMU frame conventions and joint mapping. [Policy interface](docs/policy_interface.md) · [Deployment workflow](docs/deployment.md)

## System Architecture

```mermaid
flowchart TB
  subgraph Training["Reinforcement Learning Training"]
    Sim["Isaac Lab parallel simulation"]
    Sim --> Obs["Proprioceptive history and commands"]
    Sim --> Heights["Privileged terrain heights"]
    Sim --> Reward["Terrain-adaptive reward"]
    Obs -->|Actor and Critic| PPO["PPO Actor–Critic"]
    Heights -->|Critic only| PPO
    Reward --> PPO
    PPO --> Export["Trained Actor export"]
  end

  subgraph Validation["Sim2Sim Validation"]
    MJ["MuJoCo policy replay"]
  end

  subgraph Hardware["Hardware Deployment"]
    IMU["IMU data acquisition"] --> Infer["RDK X5 · 50 Hz policy inference"]
    Infer --> Ctrl["C++ / ROS 2 · 400 Hz motor control"]
    Ctrl -->|Motor commands| CAN["Four CAN buses"]
    CAN <--> Actuators["12 leg joints · 4 wheel motors"]
    CAN -->|Joint feedback| Infer
  end

  Export -->|TorchScript| MJ
  Export -->|ONNX| Infer
```

[Detailed system architecture](docs/architecture.md)

## Robot Specifications

| Item | Specification |
| --- | --- |
| Configuration | Quadruped with one wheel at each foot |
| Actuators | 16 |
| Leg joints | 12 |
| Wheel motors | 4 |
| Target computer | RDK X5 |
| Policy observation | 159 values across 3 frames for the reviewed default model |
| Policy inference | 50 Hz nominal |
| Motor control | 400 Hz nominal |
| Control modes | Leg position targets and wheel velocity targets |
| Motor communications | Four CAN buses |
| Deployment stack | C++ · ROS 2 Humble · ONNX Runtime |

The observation size and nominal rates come from the reviewed upstream `CM5` branch configuration. [Robot specifications](docs/robot_specifications.md)

## Performance

| Metric | Result | Evidence |
| --- | --- | --- |
| Maximum platform climb | **85 cm** reported | Isaac Lab and MuJoCo simulation clips are available. Run records and measured obstacle dimensions are pending. |
| Maximum blind stair height | **25 cm** | Shown in Isaac Lab and MuJoCo. Also the upper bound in the reviewed Isaac Lab terrain generator. |
| Rear-wheel locomotion | Balancing, driving and turning | Shown in Isaac Lab and MuJoCo. |
| Autonomous fall recovery | Self-righting from the back | Shown in Isaac Lab and MuJoCo. |
| Policy inference rate | **50 Hz** | Nominal system configuration. |
| Motor control rate | **400 Hz** | Nominal system configuration. |

Physical robot motion results and measured RDK X5 timing are pending. [Experiment record](docs/experiments.md)

## Repositories

This repository is the project homepage and entry point for the training and deployment modules.

| Module | Scope | Stack | Source |
| --- | --- | --- | --- |
| **Dog_train** | Terrain generation, rewards, curricula, policy training, MuJoCo Sim2Sim and policy export | Python, Isaac Lab, PyTorch, RSL-RL, MuJoCo | [Dog_train · `master`](https://github.com/HaoRan666666/Dog_train/tree/master) |
| **Dog_deploy** | Embedded ONNX inference, IMU acquisition, motor control and CAN communication | C++, ROS 2, ONNX Runtime | [Dog_deploy · `CM5`](https://github.com/HaoRan666666/Dog_deploy/tree/CM5) |

[Snapshot management and redistribution rules](MODULES.md)

## Quick Start

Clone the project portal and the source modules you need.

```bash
git clone https://github.com/HaoRan666666/Robocon_Wheeldog_2026.git
git clone --branch master https://github.com/HaoRan666666/Dog_train.git
git clone --branch CM5 https://github.com/HaoRan666666/Dog_deploy.git
```

- **Training and Sim2Sim** · [Dog_train guide](https://github.com/HaoRan666666/Dog_train/blob/master/README.md)
- **Deployment on RDK X5** · [Project deployment guide](docs/deployment.md) · [Upstream CM5 reference build](https://github.com/HaoRan666666/Dog_deploy/blob/CM5/CM5_BUILD.md)

## Acknowledgements

- **Software** · [Isaac Lab](https://github.com/isaac-sim/IsaacLab) · [PyTorch](https://pytorch.org/) · [RSL-RL](https://github.com/leggedrobotics/rsl_rl) · [MuJoCo](https://github.com/google-deepmind/mujoco) · [ROS 2 Humble](https://docs.ros.org/en/humble/index.html) · [ONNX Runtime](https://onnxruntime.ai/)
- **Algorithm** · [Proximal Policy Optimization Algorithms (Schulman et al.)](https://arxiv.org/abs/1707.06347)
- **Project layout reference** · [RoboParty ROBOTO ORIGIN](https://github.com/Roboparty/roboto_origin)

## License

This repository has no project-wide license declaration. Redistribution of source code, models, media and team materials requires documented approval for the specific files. [Component license notices and redistribution scope](MODULES.md)
