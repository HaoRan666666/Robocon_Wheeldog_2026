<h1 align="center">Robocon WheelDog 2026</h1>
<p align="center">基于强化学习的四轮足机器人复杂地形运动控制</p>

<p align="center">
  <a href="https://github.com/isaac-sim/IsaacLab"><img alt="Isaac Lab" src="https://img.shields.io/badge/Isaac%20Lab-344054?style=flat-square"></a>
  <a href="https://pytorch.org/"><img alt="PyTorch" src="https://img.shields.io/badge/PyTorch-344054?style=flat-square"></a>
  <a href="https://github.com/google-deepmind/mujoco"><img alt="MuJoCo" src="https://img.shields.io/badge/MuJoCo-344054?style=flat-square"></a>
  <a href="https://docs.ros.org/en/humble/index.html"><img alt="ROS 2" src="https://img.shields.io/badge/ROS%202-344054?style=flat-square"></a>
  <a href="https://onnx.ai/"><img alt="ONNX" src="https://img.shields.io/badge/ONNX-344054?style=flat-square"></a>
  <a href="https://isocpp.org/"><img alt="C++" src="https://img.shields.io/badge/C%2B%2B-344054?style=flat-square"></a>
</p>

<p align="center"><strong>简体中文</strong> · <a href="README.md">English</a></p>

## 项目概览

Robocon WheelDog 2026 是面向 Robocon 复杂地形任务的四轮足机器人。项目在 Isaac Lab 中使用 PPO 训练高台攀爬、无视觉台阶通行、后双轮平衡行走和翻倒自主起身。

工程链路覆盖 Isaac Lab 策略训练、MuJoCo Sim2Sim 验证，以及面向 RDK X5 的嵌入式部署。

## 运动演示

| 任务 | Isaac Lab | MuJoCo |
| --- | :---: | :---: |
| **85 cm 高台攀爬** | <img src="docs/media/platform80cm_isaaclab.gif" width="320" alt="Isaac Lab 85 cm 高台攀爬"> | <img src="docs/media/platform80cm_mujoco.gif" width="320" alt="MuJoCo 85 cm 高台攀爬"> |
| **25 cm 无视觉台阶通行** | <img src="docs/media/stair25cm_isaaclab.gif" width="320" alt="Isaac Lab 25 cm 无视觉台阶通行"> | <img src="docs/media/stair25cm_mujoco.gif" width="320" alt="MuJoCo 25 cm 无视觉台阶通行"> |
| **后双轮平衡行走与转向** | <img src="docs/media/biped_turns_isaaclab.gif" width="320" alt="Isaac Lab 后双轮平衡行走与转向"> | <img src="docs/media/biped_turns_mujoco.gif" width="320" alt="MuJoCo 后双轮平衡行走与转向"> |
| **翻倒自主起身（仰面）** | <img src="docs/media/recovery_supine_isaaclab.gif" width="320" alt="Isaac Lab 仰面起身"> | <img src="docs/media/recovery_supine_mujoco.gif" width="320" alt="MuJoCo 仰面起身"> |

表中 GIF 均为仿真演示，证据状态见[性能指标](#性能指标)。

## 技术亮点

- **地形自适应奖励机制。** 高台训练通过高度扫描估计局部平坦度，动态调整机身姿态和关节惩罚权重，在平地鼓励稳定运动，在越障时给俯仰和腿部动作留出空间。[奖励设计](docs/methodology.md#terrain-adaptive-reward--地形自适应奖励)
- **无视觉复杂地形运动控制。** 非对称 Actor–Critic 为 Actor 提供本体历史观测和速度指令，Critic 在训练时额外接收特权地形高度。地形课程根据训练进展逐步提高越障难度。部署时 Actor 依赖 IMU 和电机反馈，无需摄像头或地形扫描输入。[训练方法](docs/methodology.md)
- **多运动任务强化学习。** 高台攀爬、无视觉台阶通行和后双轮平衡行走各有专用训练配置。高台任务的平地区域还通过随机侧躺和仰面起始姿态训练翻倒恢复。[任务设计](docs/methodology.md)
- **Sim2Sim 与嵌入式部署。** MuJoCo 使用 TorchScript Actor 回放。嵌入式链路导出 ONNX，由 RDK X5 推理，C++ 和 ROS 2 分别调度策略与电机控制循环。跨平台对齐涵盖历史观测、IMU 坐标约定和关节映射。[策略接口](docs/policy_interface.md) · [部署流程](docs/deployment.md)

## 系统架构

```mermaid
flowchart TB
  subgraph Training["强化学习训练"]
    Sim["Isaac Lab 并行仿真"]
    Sim --> Obs["本体历史观测与指令"]
    Sim --> Heights["特权地形高度"]
    Sim --> Reward["地形自适应奖励"]
    Obs -->|Actor 与 Critic| PPO["PPO Actor–Critic"]
    Heights -->|仅 Critic| PPO
    Reward --> PPO
    PPO --> Export["导出训练后的 Actor"]
  end

  subgraph Validation["Sim2Sim 验证"]
    MJ["MuJoCo 策略回放"]
  end

  subgraph Hardware["实机部署"]
    IMU["IMU 数据采集"] --> Infer["RDK X5 · 50 Hz 策略推理"]
    Infer --> Ctrl["C++ / ROS 2 · 400 Hz 电机控制"]
    Ctrl -->|电机指令| CAN["四路 CAN"]
    CAN <--> Actuators["12 个腿部关节 · 4 个轮电机"]
    CAN -->|关节反馈| Infer
  end

  Export -->|TorchScript| MJ
  Export -->|ONNX| Infer
```

[详细系统架构](docs/architecture.md)

## 机器人规格

| 项目 | 规格 |
| --- | --- |
| 构型 | 四轮足，每条腿末端配一个轮 |
| 执行器数量 | 16 |
| 腿部关节 | 12 |
| 轮电机 | 4 |
| 部署主控 | RDK X5 |
| 策略观测 | 已核对的默认模型为 3 帧，共 159 维 |
| 策略推理 | 标称 50 Hz |
| 电机控制 | 标称 400 Hz |
| 控制模式 | 腿部位置目标与轮端速度目标 |
| 电机通信 | 四路 CAN |
| 部署框架 | C++ · ROS 2 Humble · ONNX Runtime |

观测维度和标称频率来自已审查的上游 `CM5` 分支配置。[整机规格](docs/robot_specifications.md)

## 性能指标

| 指标 | 结果 | 证据 |
| --- | --- | --- |
| 最高高台攀爬 | 项目报告 **85 cm** | Isaac Lab 和 MuJoCo 均有仿真演示，试验记录和障碍实测尺寸待补。 |
| 最大无视觉台阶通行高度 | **25 cm** | Isaac Lab 和 MuJoCo 均有演示，也是已核对的 Isaac Lab 地形生成参数上限。 |
| 后双轮平衡行走 | 平衡、行走与转向 | Isaac Lab 和 MuJoCo 均有演示。 |
| 翻倒自主起身 | 仰面自主起身 | Isaac Lab 和 MuJoCo 均有演示。 |
| 策略推理频率 | **50 Hz** | 系统标称配置。 |
| 电机控制频率 | **400 Hz** | 系统标称配置。 |

实机运动结果和 RDK X5 实测时序待补。[实验记录](docs/experiments.md)

## 项目仓库

本仓库是项目展示主页，也是训练与部署模块的入口。

| 模块 | 主要功能 | 技术栈 | 源仓库 |
| --- | --- | --- | --- |
| **Dog_train** | 地形生成、奖励函数、课程学习、策略训练、MuJoCo Sim2Sim 和策略导出 | Python、Isaac Lab、PyTorch、RSL-RL、MuJoCo | [Dog_train](https://github.com/HaoRan666666/Dog_train/tree/master) |
| **Dog_deploy** | 嵌入式 ONNX 推理、IMU 数据采集、电机控制和 CAN 通信 | C++、ROS 2、ONNX Runtime | [Dog_deploy](https://github.com/HaoRan666666/Dog_deploy/tree/CM5) |

[模块快照管理与再分发规则](MODULES.md)

## 快速开始

克隆总仓库，并按需克隆对应的源模块。

```bash
git clone https://github.com/HaoRan666666/Robocon_Wheeldog_2026.git
git clone --branch master https://github.com/HaoRan666666/Dog_train.git
git clone --branch CM5 https://github.com/HaoRan666666/Dog_deploy.git
```

- **训练与 Sim2Sim** · [Dog_train 指南](https://github.com/HaoRan666666/Dog_train/blob/master/README.md)
- **RDK X5 部署** · [项目部署说明](docs/deployment.md) · [上游 CM5 参考构建指南](https://github.com/HaoRan666666/Dog_deploy/blob/CM5/CM5_BUILD.md)

## 参考与致谢

- **软件依赖** · [Isaac Lab](https://github.com/isaac-sim/IsaacLab) · [PyTorch](https://pytorch.org/) · [RSL-RL](https://github.com/leggedrobotics/rsl_rl) · [MuJoCo](https://github.com/google-deepmind/mujoco) · [ROS 2 Humble](https://docs.ros.org/en/humble/index.html) · [ONNX Runtime](https://onnxruntime.ai/)
- **算法参考** · [Proximal Policy Optimization Algorithms（Schulman 等）](https://arxiv.org/abs/1707.06347)
- **项目布局参考** · [RoboParty ROBOTO ORIGIN](https://github.com/Roboparty/roboto_origin)

## 许可证

本仓库尚无统一许可证声明。再分发项目源码、模型、演示素材和团队资料前，须取得覆盖具体文件的书面授权。[组件许可证及再分发范围](MODULES.md)
