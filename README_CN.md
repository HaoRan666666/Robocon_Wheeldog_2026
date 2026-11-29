# Robocon WheelDog 2026

简体中文 · [English](README.md)

## 项目概览

Robocon WheelDog 2026 是面向 Robocon 的四轮足机器人运动控制项目。机器人有 12 个腿部关节和 4 个轮电机，可利用腿部支撑、改变机身姿态并由轮端驱动。项目覆盖 Isaac Lab 强化学习训练、高台与台阶任务、后双轮平衡、翻倒恢复训练、MuJoCo 跨仿真回放，以及嵌入式 ONNX 推理和电机控制。

## 运动演示

### 80 cm 高台攀爬

| Isaac Lab | MuJoCo Sim2Sim |
| --- | --- |
| ![Isaac Lab 中的 80 cm 高台攀爬](docs/media/platform80cm_isaaclab.gif) | ![MuJoCo 中的 80 cm 高台攀爬](docs/media/platform80cm_mujoco.gif) |

### 25 cm 无视觉台阶通行

| Isaac Lab | MuJoCo Sim2Sim |
| --- | --- |
| ![Isaac Lab 中的 25 cm 无视觉台阶通行](docs/media/stair25cm_isaaclab.gif) | ![MuJoCo 中的 25 cm 无视觉台阶通行](docs/media/stair25cm_mujoco.gif) |

### 翻倒自主起身（仰面）

| Isaac Lab | MuJoCo Sim2Sim |
| --- | --- |
| ![Isaac Lab 仰面起身演示](docs/media/recovery_supine_isaaclab.gif) | ![MuJoCo 仰面起身演示](docs/media/recovery_supine_mujoco.gif) |

### 后双轮平衡行走

| Isaac Lab | MuJoCo Sim2Sim |
| --- | --- |
| ![Isaac Lab 后双轮平衡行走与转向](docs/media/biped_turns_isaaclab.gif) | ![MuJoCo 后双轮平衡行走与转向](docs/media/biped_turns_mujoco.gif) |

## 核心特性

| 训练与仿真 | 嵌入式部署 |
| --- | --- |
| PPO 强化学习、地形自适应奖励、非对称 Actor–Critic | ONNX 策略部署、C++ / ROS 2 |
| 地形课程学习、多任务运动策略 | 策略与电机多频率控制 |
| MuJoCo Sim2Sim 验证路径 | 腿部位置控制与轮端速度控制 |

## 机器人规格

| 项目 | 参数 |
| --- | --- |
| 构型 | 四轮足 |
| 执行器 | 16 个，含 12 个腿部关节和 4 个轮电机 |
| 控制模式 | 腿部位置控制，轮端速度控制 |
| 主控 | RDK X5 |
| 标称频率 | 策略推理 50 Hz，电机控制 400 Hz |
| 默认策略观测 | 3 帧，共 159 维（上游 `CM5` 分支） |
| 通信 | 四路 CAN |
| 部署 | C++ / ROS 2 Humble / ONNX |

参数范围见[机器人规格](docs/robot_specifications.md)。

## 系统架构

```mermaid
flowchart LR
  IL["Isaac Lab RP_wd"] --> Obs["本体历史观测"]
  IL --> Crit["Critic 特权高度扫描"]
  IL --> Reward["地形自适应奖励"]
  Obs --> PPO["PPO Actor–Critic"]
  Crit -->|Critic| PPO
  Reward --> PPO
  PPO --> Export["Actor 导出"]
  Export -->|TorchScript| MJ["MuJoCo Sim2Sim"]
  Export -->|ONNX| RDK["RDK X5 策略推理 · 50 Hz"]
  IMU["IMU"] --> RDK
  RDK --> Ctrl["电机控制 · 400 Hz"]
  Ctrl --> CAN["四路 CAN"]
  CAN -->|电机反馈| RDK
  CAN --> Leg["12 个腿部关节"]
  CAN --> Wheels["4 个轮电机"]
```

传感器、数据流和线程边界见[系统架构](docs/architecture.md)。

## 强化学习方法

- **地形自适应奖励**用射线命中地面高度的 P95−P5 判断平坦度。高度差小于 5 cm 时强化机身水平和腿部默认姿态约束。地形不平时放开俯仰，并保留侧倾及分组关节惩罚。
- **非对称 Actor–Critic**给盲走策略输入本体历史和速度指令。Critic 训练时额外接收高度扫描，部署端的 Actor 输入无需地形扫描。
- **地形课程学习**根据机器人相对地形原点的平面位移推进地形等级。达到升级距离时提高难度。未升级且位移低于指令行程一半时降低难度。
- **后双轮平衡**通过竖直姿态奖励、沿朝向的前向速度跟踪、世界系偏航速度跟踪和前腿接触约束，塑造后轮支撑的运动。
- **翻倒恢复**在平台任务的平地部分引入侧躺和仰面随机初始化，以直立度塑造起身动作，并门控部分干扰项。上游 `CM5` 分支的默认推理路径有翻倒停机保护。

公式、课程阈值、复位和终止条件见[强化学习方法](docs/methodology.md)。

## 性能与实验

| 任务或指标 | 结果 | 证据 |
| --- | --- | --- |
| 高台攀爬 | 90 cm | 项目报告，待补记录、测试阶段及障碍尺寸。 |
| 无视觉台阶通行 | 25 cm | 项目报告，Isaac Lab 地形参数上限为 25 cm，待补通行记录及阶段。 |
| 后双轮平衡行走 | 后双轮支撑及移动 | 已有训练任务，待补演示记录及阶段。 |
| 翻倒恢复 | 翻倒自主起身 | 已有训练机制，待补演示记录及阶段。 |
| 策略 / 电机频率 | 50 Hz / 400 Hz | 上游 `CM5` 分支配置值，待补 RDK X5 实测频率和抖动。 |

[实验记录](docs/experiments.md)列出训练、Sim2Sim、嵌入式与实机运动各阶段的证据。成功率、最大速度、推理延迟、训练曲线和消融结果待补。

## Sim2Sim 与实机部署

普通 Actor 导出 TorchScript 用于 MuJoCo、ONNX 用于在 RDK X5 上部署。默认策略按观测分量分组拼接 3 帧。运行端将 IMU 姿态和角速度转换至机身约定，映射 16 个关节索引，并输出腿部位置与轮端速度目标。[策略接口](docs/policy_interface.md)记录归一化、帧序、映射、方向、控制增益和已发现的差异。[部署说明](docs/deployment.md)提供上游构建及分阶段硬件测试入口。

## 资源导航

| 模块 | 功能与技术栈 | 源仓库 | 快照路径 |
| --- | --- | --- | --- |
| 强化学习训练与仿真 | Python、Isaac Lab、RSL-RL、MuJoCo | [Dog_train · master](https://github.com/HaoRan666666/Dog_train/tree/master) | `modules/training/` |
| 实机部署 | C++、ROS 2、ONNX Runtime、IMU、CAN | [Dog_deploy · CM5](https://github.com/HaoRan666666/Dog_deploy/tree/CM5) | `modules/deployment/` |

总仓库聚合已获授权的快照。模块代码修改、Issue 和 PR 提交至对应源仓库。待确认再分发授权后才生成快照。详见[模块管理](MODULES.md)和[贡献指南](CONTRIBUTING.md)。

## 快速开始

总仓库可用下方命令克隆。已有工作副本可执行 `git pull --ff-only`。训练和部署依赖的完整资源随对应源仓库提供。

```bash
git clone https://github.com/HaoRan666666/Robocon_Wheeldog_2026.git
git clone --branch master https://github.com/HaoRan666666/Dog_train.git
git clone --branch CM5 https://github.com/HaoRan666666/Dog_deploy.git
```

部署设备为 RDK X5，上游部署源码使用 `CM5` 分支。训练、回放及导出见[训练仓库说明](https://github.com/HaoRan666666/Dog_train/blob/master/README.md)。构建与启动见 [CM5 构建文档](https://github.com/HaoRan666666/Dog_deploy/blob/CM5/CM5_BUILD.md)。

## 参考与致谢

- 实际依赖包括 [Isaac Lab](https://github.com/isaac-sim/IsaacLab)、[RSL-RL](https://github.com/leggedrobotics/rsl_rl)、[MuJoCo](https://github.com/google-deepmind/mujoco)、[ROS 2 Humble](https://docs.ros.org/en/humble/) 和 [ONNX Runtime](https://github.com/microsoft/onnxruntime)。
- PPO 算法参考 Schulman 等人的论文。[Proximal Policy Optimization Algorithms](https://arxiv.org/abs/1707.06347)
- 快照聚合与上游贡献流程参考。[RoboParty roboto_origin](https://github.com/Roboparty/roboto_origin)

## 许可证

项目源码、模型、演示素材和团队资料须按具体文件确认再分发权限。已查到的组件许可证及其范围见[模块管理](MODULES.md)。目前总仓库尚无统一许可证声明。
