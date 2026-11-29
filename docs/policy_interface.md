# Policy interface / 策略接口

Scope is the RP_wd proprioceptive training path and the `wheel_quad/default` configuration on the reviewed upstream `CM5` branch. See [reviewed commits](../MODULES.md). Vision policies and alternate robot profiles have separate contracts.

| Interface | Training / MuJoCo | Reviewed deployment configuration | Audit |
| --- | --- | --- | --- |
| Observation | Body angular velocity (3), projected gravity (3), velocity command (3), default-relative leg positions (12), all joint velocities (16), last action (16). | YAML field widths and C++ builders match. | 53 values per frame. ONNX input `obs` is float32 `[1, 159]`. |
| History | 3 frames, grouped by observation term with oldest-to-newest ordering. The audited MuJoCo code zero-pads history on startup. | `obs_major`, 3 frames, repeats the first measured sample during initialization. | Layout matches. Startup vectors can differ. Compare after reset and after the history fills. |
| Normalization and clipping | PPO running mean/std. Replay exporter passes actor normalizer. MuJoCo input clip ±150. | YAML observation scales are 1.0, clip ±1000. Default ONNX graph begins with `Sub` and `Div` ahead of the actor layers. | Different outer clipping. Compare exported-model outputs for identical, unnormalized policy vectors. |
| Joint order | Policy groups ABAD, HIP, KENN, FOOT. Each group follows LB, LF, RB, RF. The Sim2Sim remap matches the deployment map. | URDF order LF, RF, LB, RB with ABAD, HIP, KENN, FOOT within each leg. URDF→motor indices are identity in the reviewed config. | Policy→URDF index array is shown below. Verify joint directions on the intended hardware revision. |
| Direction | Policy convention follows simulated joint axes. | `motor_sign` converts motor feedback and targets between hardware and joint conventions. | Installation sign and zero calibration require a physical comparison. |
| Default position | Per leg `[0.0, 0.72, -1.41]` rad for ABAD/HIP/KENN in the reviewed flat asset and Sim2Sim. | Same leg default. The wheel velocity path uses no joint angle offset. | Config values match. |
| Action | 16 values, group scales `0.125 / 0.25 / 0.25 / 5.0`, default offset on leg positions only. | Same scales and position/velocity split. ONNX output `actions` is float32 `[1, 16]`. C++ clips model outputs at ±1000 and uses `act_alpha=0.9` to smooth motor targets. | MuJoCo clips scaled commands at ±150. Command-path differences need measured comparison. |
| Rates | 2.5 ms physics, action every 8 steps, 50 Hz. | 2.5 ms motor loop; 20 ms policy loop. | Nominal values match. Timing and jitter pending. |
| Gains | Nominal leg `Kp/Kd=100/3`, wheel `0/3` in training asset, with gain randomization. | YAML arrays specify leg `120/3`, wheel `0/10`. | Differences verified in actual YAML values. Some inline comments use older gains. |
| IMU | MuJoCo uses the orientation reported by `imu_quat` and projects world gravity into the base. | `omega_body = R * omega_imu`; `q_body = q_imu * inverse(q(R))` with quaternion order wxyz, followed by projection of world gravity into body. | Compare sign/axis with upright and rotated poses on the configured mount. |
| Fall handling | Platform training includes fallen starts on flat terrain. | The gravity guard shuts down inference when the configured tilt threshold is crossed. | Current runtime path conflicts with some recovery starts. |

```text
Policy → URDF (zero-based)
[8, 0, 12, 4, 9, 1, 13, 5, 10, 2, 14, 6, 11, 3, 15, 7]
```

The last-action observation in deployment reads the previous model output after model-output clipping and before scaling and target smoothing. Use precisely the same checkpoint/export and saved observation trace for equivalence tests across backends.

## Policy provenance / 策略溯源

| Policy | Training SHA and run | ONNX artifact | Deployment baseline | Status |
| --- | --- | --- | --- | --- |
| `wheel_quad/default` (flat, `CM5` branch) | Pending export provenance | `policy_flat_092243.onnx`, opset 18, SHA-256 `834080132319065549677de3796d94bd21393b90a92ce5b693cb2468112d701a` | `cf7e64ac9a2148d3f58135148c8eb75033c21758` | ONNX structural check passed. Numerical replay and hardware test pending. |
| Platform, blind stairs, biped and recovery | Pending per-task record | Pending artifact selection and approvals | Pending per-task configuration | Pending paired runs. |

For each release record training SHA, task ID, run/checkpoint and exporter revision, file digest, tensor signatures, normalization, history startup, maps and signs, default pose, action scales, gains, coordinate conventions, deployment SHA and matching replay/hardware result. Record calibration references in the team's private hardware documentation.

[Training environment](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/tasks/manager_based/RP_wd/walk_env_cfg.py) · [Upstream policy config](https://github.com/HaoRan666666/Dog_deploy/blob/cf7e64ac9a2148d3f58135148c8eb75033c21758/src/inference/robots/wheel_quad/configs/default.yaml) · [C++ inference](https://github.com/HaoRan666666/Dog_deploy/blob/cf7e64ac9a2148d3f58135148c8eb75033c21758/src/inference/src/inference_node.cpp)
