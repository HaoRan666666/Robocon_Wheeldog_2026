# Robocon WheelDog 2026

English · [简体中文](README_CN.md)

## Project Overview

Robocon WheelDog 2026 is a four-wheel-legged robot locomotion project for Robocon. Its 12 articulated leg joints move and support the body, and four independently driven wheels provide rolling motion. The project covers Isaac Lab policy training, stair and platform traversal, rear-wheel balancing, recovery training, MuJoCo replay and embedded ONNX control.

## Demonstrations

### 80 cm Platform Climbing

| Isaac Lab | MuJoCo Sim2Sim |
| --- | --- |
| ![80 cm platform climbing in Isaac Lab](docs/media/platform80cm_isaaclab.gif) | ![80 cm platform climbing in MuJoCo](docs/media/platform80cm_mujoco.gif) |

### 25 cm Blind Stair Traversal

| Isaac Lab | MuJoCo Sim2Sim |
| --- | --- |
| ![25 cm blind stair traversal in Isaac Lab](docs/media/stair25cm_isaaclab.gif) | ![25 cm blind stair traversal in MuJoCo](docs/media/stair25cm_mujoco.gif) |

### Fall Recovery from a Supine Position

| Isaac Lab | MuJoCo Sim2Sim |
| --- | --- |
| ![Supine recovery in Isaac Lab](docs/media/recovery_supine_isaaclab.gif) | ![Supine recovery in MuJoCo](docs/media/recovery_supine_mujoco.gif) |

### Bipedal Wheel Locomotion

| Isaac Lab | MuJoCo Sim2Sim |
| --- | --- |
| ![Rear-wheel locomotion and turning in Isaac Lab](docs/media/biped_turns_isaaclab.gif) | ![Rear-wheel locomotion and turning in MuJoCo](docs/media/biped_turns_mujoco.gif) |

## Key Features

| Training and simulation | Embedded control |
| --- | --- |
| PPO-based reinforcement learning, terrain-adaptive rewards and asymmetric actor–critic | ONNX policy deployment in C++ with ROS 2 |
| Terrain curriculum and task-specific locomotion policies | Multi-rate policy and motor control |
| MuJoCo Sim2Sim replay | Wheel–leg hybrid control with leg position and wheel velocity targets |

## Robot Specifications

| Item | Value |
| --- | --- |
| Configuration | Four wheel-legged |
| Actuators | 16, comprising 12 leg joints and 4 wheel motors |
| Control | Leg position, wheel velocity |
| Computer | RDK X5 |
| Nominal rates | 50 Hz policy inference and 400 Hz motor control |
| Policy observation | 3 frames and 159 values for the default model on the upstream `CM5` branch |
| Communications | Four CAN buses |
| Deployment | C++ / ROS 2 Humble / ONNX |

See the [robot specifications](docs/robot_specifications.md) for the parameter scope.

## System Architecture

```mermaid
flowchart LR
  IL["Isaac Lab RP_wd"] --> Obs["Proprioceptive history"]
  IL --> Crit["Privileged terrain height scan"]
  IL --> Reward["Terrain-adaptive rewards"]
  Obs --> PPO["PPO actor–critic"]
  Crit -->|Critic| PPO
  Reward --> PPO
  PPO --> Export["Actor export"]
  Export -->|TorchScript| MJ["MuJoCo Sim2Sim"]
  Export -->|ONNX| RDK["RDK X5 inference · 50 Hz"]
  IMU["IMU"] --> RDK
  RDK --> Ctrl["Motor control · 400 Hz"]
  Ctrl --> CAN["Four CAN buses"]
  CAN -->|Motor feedback| RDK
  CAN --> Leg["12 leg joints"]
  CAN --> Wheels["4 wheel motors"]
```

See the [system architecture](docs/architecture.md) for sensor and thread boundaries.

## Reinforcement Learning Methodology

- **Terrain-adaptive rewards** use the 95th–5th percentile spread of ground raycast hits. Below 5 cm, the platform task applies stronger horizontal posture and nominal leg-position penalties. On uneven terrain it allows body pitch, penalizes roll and retains selected joint constraints.
- **Asymmetric actor–critic** gives the blind stair actor proprioceptive history and velocity commands. The critic has an additional height scan during training.
- **Terrain curriculum** advances levels based on environment displacement and reduces difficulty when displacement falls below half the commanded travel distance, unless the upgrade condition is met.
- **Bipedal wheel locomotion** trains a vertical body orientation, heading-relative speed and world-frame yaw tracking. Contact and front-leg tuck terms favor rear-wheel support.
- **Fall recovery** uses randomized side and back starts on the flat portion of the platform task. An uprightness term shapes recovery while selected penalties are gated. The default inference path on the upstream `CM5` branch includes a fall shutdown.

See the [methodology](docs/methodology.md) for equations, curriculum thresholds and reset and termination rules.

## Performance and Evaluation

| Task or metric | Result | Evidence |
| --- | --- | --- |
| High platform climbing | 90 cm | Project report. Run, stage and geometry pending. |
| Blind stair traversal | 25 cm | Project report. The Isaac Lab parameter reaches 25 cm. Run and stage pending. |
| Bipedal wheel locomotion | Rear two-wheel balancing and driving | Task implemented. Performance report needs run and stage. |
| Fall recovery | Autonomous self-righting | Recovery training implemented. Performance report needs run and stage. |
| Inference / motor control | 50 Hz / 400 Hz | Nominal settings on the upstream `CM5` branch. RDK X5 timing pending. |

The [evaluation record](docs/experiments.md) tracks Isaac Lab runs, Sim2Sim runs, embedded timing and physical robot tests. Success rate, maximum speed, latency, learning curves and ablations remain pending.

## Sim2Sim and Real Robot Deployment

Standard actor exports target TorchScript for MuJoCo and ONNX for deployment on RDK X5. The default policy expects three frames in observation-term order. The runtime projects gravity into the body frame, maps 16 policy joints into hardware order and applies scaled leg positions and wheel velocities. The [policy interface](docs/policy_interface.md) records normalization, frame ordering, signs, gains, and observed differences. The [deployment guide](docs/deployment.md) points to the upstream build and staged hardware test procedures.

## Resource Guide

| Module | Scope and stack | Source | Snapshot |
| --- | --- | --- | --- |
| Training & Simulation | Python, Isaac Lab, RSL-RL, MuJoCo | [Dog_train · master](https://github.com/HaoRan666666/Dog_train/tree/master) | `modules/training/` |
| Robot Deployment | C++, ROS 2, ONNX Runtime, IMU and CAN | [Dog_deploy · CM5](https://github.com/HaoRan666666/Dog_deploy/tree/CM5) | `modules/deployment/` |

The umbrella repository aggregates approved snapshots. Submit module changes, issues and pull requests to their source repositories. Snapshot publication is pending redistribution review. See [module management](MODULES.md) and [contributing](CONTRIBUTING.md).

## Quick Start

Clone the umbrella and any upstream module you use. Run `git pull --ff-only` in an existing checkout to update it. The upstream modules carry the runtime assets.

```bash
git clone https://github.com/HaoRan666666/Robocon_Wheeldog_2026.git
git clone --branch master https://github.com/HaoRan666666/Dog_train.git
git clone --branch CM5 https://github.com/HaoRan666666/Dog_deploy.git
```

The deployment target is RDK X5. The upstream deployment source is tracked on the `CM5` branch. Follow the upstream [training and export guide](https://github.com/HaoRan666666/Dog_train/blob/master/README.md) or [CM5 build guide](https://github.com/HaoRan666666/Dog_deploy/blob/CM5/CM5_BUILD.md).

## References and Acknowledgements

- Used software includes [Isaac Lab](https://github.com/isaac-sim/IsaacLab), [RSL-RL](https://github.com/leggedrobotics/rsl_rl), [MuJoCo](https://github.com/google-deepmind/mujoco), [ROS 2 Humble](https://docs.ros.org/en/humble/) and [ONNX Runtime](https://github.com/microsoft/onnxruntime).
- PPO algorithm reference by Schulman et al. [Proximal Policy Optimization Algorithms](https://arxiv.org/abs/1707.06347)
- Repository layout reference for snapshot aggregation and upstream contributions. [RoboParty roboto_origin](https://github.com/Roboparty/roboto_origin)

## License

Redistribution of project source, models, media and team materials requires documented approval covering those files. Component notices and their scope are recorded in [MODULES.md](MODULES.md). The umbrella repository has no project-wide license declaration at this stage.
