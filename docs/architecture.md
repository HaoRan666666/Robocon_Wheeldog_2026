# System architecture / 系统架构

The graph follows the reviewed RP_wd proprioceptive training path and the `wheel_quad` implementation on the upstream `CM5` branch. The export connects both validation targets. The identifiers of the checkpoints actually used for each demonstration are pending. Branches and commit baselines are listed in [MODULES.md](../MODULES.md).

```mermaid
---
config:
  htmlLabels: false
  flowchart:
    padding: 18
---
flowchart LR
  subgraph Train["Isaac Lab training"]
    Sim["RP_wd simulator"]
    Obs["Proprioception<br/>3-frame history"]
    Scan["Privileged<br/>terrain height scan"]
    Reward["Terrain-adaptive reward"]
    PPO["Asymmetric PPO<br/>actor–critic"]
    Sim --> Obs
    Sim --> Scan
    Sim --> Reward
    Obs -->|Actor and critic| PPO
    Scan -->|Critic on stair and platform tasks| PPO
    Reward --> PPO
    PPO -->|16 policy actions| Sim
  end
  PPO --> Export["Actor export<br/>Observation normalizer"]
  Export -->|TorchScript| MJ["MuJoCo Sim2Sim"]
  Export -->|ONNX| Infer
  subgraph RDK["RDK X5 · ROS 2 C++"]
    IMU["IMU feedback"]
    Feedback["Body-frame IMU<br/>and joint feedback"]
    Infer["50 Hz policy thread<br/>ONNX Runtime"]
    Control["400 Hz<br/>Motor control thread"]
    CAN["Four CAN buses"]
    Leg["12 leg joints<br/>Position targets"]
    Wheel["4 wheels<br/>Velocity targets"]
    IMU --> Feedback
    CAN -->|Motor feedback| Feedback
    Feedback --> Infer
    Infer -->|Mapped position and velocity targets| Control
    Control --> CAN
    CAN <--> Leg
    CAN <--> Wheel
  end
```

Isaac Lab has separate terrain scan paths for reward shaping and critic observations in the platform task. The optional visual tasks use raycast depth as an actor input and have a separate model interface. In the reviewed deployment code, the ROS 2 inference node handles commands and services, reads IMU and motor feedback through `RobotInterface`, and maintains separate inference and control threads. The [deployment guide](deployment.md) links the source entry points and the [policy interface](policy_interface.md) describes frame layout and coordinate conversions.
