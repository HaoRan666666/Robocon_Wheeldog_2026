# Robot specifications / 机器人规格

| Item / 项目 | Confirmed value / 确认值 |
| --- | --- |
| Configuration / 构型 | Quadruped with a wheel at each foot / 四轮足 |
| Robot mass / 整机重量 | Approx. 20 kg / 约 20 kg |
| Materials / 材料 | 90% 3D-printed parts, 10% aluminum alloy / 90% 3D 打印件，10% 铝合金 |
| Actuators / 执行器 | 16 total, 12 leg joints and 4 wheel motors / 12 腿部关节和 4 轮电机 |
| Leg control / 腿部控制 | Position targets / 位置目标 |
| Wheel control / 轮控 | Velocity targets / 速度目标 |
| Target computer / 主控 | RDK X5 |
| Policy loop / 策略周期 | 50 Hz nominal (20 ms) / 配置值 |
| Motor control loop / 电机控制周期 | 400 Hz nominal (2.5 ms) / 配置值 |
| Policy history / 历史观测 | 3 frames / 帧 |
| Policy observation / 策略观测 | 159 floats for the default model on the reviewed `CM5` branch / 已核对默认模型 |
| Motor communications / 电机通信 | Four CAN buses / 四路 CAN |
| Deployment / 部署框架 | C++ / ROS 2 Humble (reviewed upstream configuration) |
| Format / 策略格式 | ONNX (ONNX Runtime) |

The loop rates come from the reviewed upstream `CM5` branch settings. RDK X5 loop rate and jitter measurements are pending. Exact mass, geometry, wheel diameter, battery and actuator ratings require team-approved mechanical or hardware records. See [CM5 build notes](https://github.com/HaoRan666666/Dog_deploy/blob/cf7e64ac9a2148d3f58135148c8eb75033c21758/CM5_BUILD.md) and the [policy contract](policy_interface.md).
