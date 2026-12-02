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

### 实机演示

<p align="center">
  <img src="docs/media/wheeled_quadruped_hardware_demo.gif" width="480" alt="WheelDog 四轮足机器人实机运动演示">
</p>

### 仿真演示

| 任务 | Isaac Lab | MuJoCo |
| --- | :---: | :---: |
| **85 cm 高台攀爬** | <img src="docs/media/platform_isaaclab.gif" width="320" alt="Isaac Lab 85 cm 高台攀爬"> | <img src="docs/media/platform_mujoco.gif" width="320" alt="MuJoCo 85 cm 高台攀爬"> |
| **25 cm 无视觉台阶通行** | <img src="docs/media/stair25cm_isaaclab.gif" width="320" alt="Isaac Lab 25 cm 无视觉台阶通行"> | <img src="docs/media/stair25cm_mujoco.gif" width="320" alt="MuJoCo 25 cm 无视觉台阶通行"> |
| **后双轮平衡行走与转向** | <img src="docs/media/biped_turns_isaaclab.gif" width="320" alt="Isaac Lab 后双轮平衡行走与转向"> | <img src="docs/media/biped_turns_mujoco.gif" width="320" alt="MuJoCo 后双轮平衡行走与转向"> |
| **翻倒自主起身** | <img src="docs/media/recovery_supine_isaaclab.gif" width="320" alt="Isaac Lab 仰面起身"> | <img src="docs/media/recovery_supine_mujoco.gif" width="320" alt="MuJoCo 仰面起身"> |

## 系统架构

```mermaid
---
config:
  htmlLabels: false
  flowchart:
    padding: 18
---
flowchart TB
  subgraph Training["强化学习训练"]
    Sim["Isaac Lab<br/>并行仿真"]
    Sim --> Obs["本体历史观测<br/>与指令"]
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
    IMU["IMU 数据采集"] --> Infer["RDK X5 · 50 Hz<br/>策略推理"]
    Infer --> Ctrl["C++ / ROS 2 · 400 Hz<br/>电机控制"]
    Ctrl -->|电机指令| CAN["四路 CAN"]
    CAN <--> Actuators["12 个腿部关节<br/>4 个轮电机"]
    CAN -->|关节反馈| Infer
  end

  Export -->|TorchScript| MJ
  Export -->|ONNX| Infer
```

## 机器人规格

| 项目 | 规格 |
| --- | --- |
| 构型 | 四轮足 |
| 整机重量 | 约 20 kg |
| 材料 | 90% 3D 打印件，10% 铝合金 |
| 执行器数量 | 16 |
| 腿部关节 | 12 |
| 轮电机 | 4 |
| 部署主控 | RDK X5 |
| 策略观测 | 共 159 维 |
| 策略推理 | 50 Hz |
| 电机控制 | 400 Hz |
| 控制模式 | 腿部位置目标与轮端速度目标 |
| 电机通信 | 四路 CAN |
| 部署框架 | C++ · ROS 2 Humble · ONNX Runtime |

## 性能指标

| 指标 | 结果 |
| --- | --- |
| 最高高台攀爬 | **90 cm** |
| 最大无视觉台阶通行高度 | **25 cm** |
| 后双轮平衡行走 | 平衡与转向 |
| 翻倒自主起身 | 仰面/侧翻自主起身 |
| 策略推理频率 |  **50 Hz** |
| 电机控制频率 |  **400 Hz** |

## 项目仓库

本仓库是项目展示主页，也是训练与部署模块的入口。

| 模块 | 主要功能 | 技术栈 | 源仓库 |
| --- | --- | --- | --- |
| **Dog_train** | 地形生成、奖励函数、课程学习、策略训练、MuJoCo Sim2Sim 和策略导出 | Python、Isaac Lab、PyTorch、RSL-RL、MuJoCo | [Dog_train](https://github.com/HaoRan666666/Dog_train/tree/master) |
| **Dog_deploy** | 嵌入式 ONNX 推理、IMU 数据采集、电机控制和 CAN 通信 | C++、ROS 2、ONNX Runtime | [Dog_deploy · `RDK`](https://github.com/HaoRan666666/Dog_deploy/tree/RDK) |

## 快速开始

克隆总仓库，并按需克隆对应的源模块。

```bash
git clone https://github.com/HaoRan666666/Robocon_Wheeldog_2026.git
git clone --branch master https://github.com/HaoRan666666/Dog_train.git
git clone --branch RDK https://github.com/HaoRan666666/Dog_deploy.git
```

- **训练与 Sim2Sim** · [Dog_train 指南](https://github.com/HaoRan666666/Dog_train/blob/master/README.md)
- **RDK X5 部署** · [Dog_deploy 部署指南](https://github.com/HaoRan666666/Dog_deploy/blob/RDK/README_CN.md)

## 参考与致谢

- **软件依赖** · [Isaac Lab](https://github.com/isaac-sim/IsaacLab) · [PyTorch](https://pytorch.org/) · [RSL-RL](https://github.com/leggedrobotics/rsl_rl) · [MuJoCo](https://github.com/google-deepmind/mujoco) · [ROS 2 Humble](https://docs.ros.org/en/humble/index.html) · [ONNX Runtime](https://onnxruntime.ai/)
- **项目参考** · [RoboParty ROBOTO ORIGIN](https://github.com/Roboparty/roboto_origin)

