# Sim2Sim and robot deployment / 跨仿真与实机部署

1. Train and replay the selected RP_wd task in Isaac Lab. The standard replay entry point writes TorchScript `policy.pt` and ONNX `policy.onnx` beside the checkpoint in `exported/`. Vision models have separate encoder/actor exports. [Training README](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/README.md)
2. Use the MuJoCo runner with the TorchScript export and the matching MJCF. The runner builds the three-frame term-major observation, remaps joints and applies leg position and wheel velocity commands. Use the separate depth runner for vision checkpoints. [Sim2Sim guide](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/sim2sim/README.md)
3. The target device is RDK X5. Match the ONNX artifact and the settings on the reviewed upstream `CM5` branch against the [policy interface](policy_interface.md). The reviewed configuration uses ROS 2 Humble to host the C++ node and ONNX Runtime session. IMU angular velocity and attitude are transformed into the body convention, and motor feedback is mapped into policy joint order. The two threads run at nominal 50 Hz inference and 400 Hz control. The control thread applies smoothed position targets to the leg joints and velocity targets to the wheels through four CAN interfaces. [CM5 build and launch instructions](https://github.com/HaoRan666666/Dog_deploy/blob/cf7e64ac9a2148d3f58135148c8eb75033c21758/CM5_BUILD.md)
4. Follow the upstream staged hardware test procedure. Review gravity and joint-limit shutdown and motor offline reporting before assessing a policy. The deployed gravity cutoff prevents some fallen states from reaching inference, which leaves the training recovery behavior unverified on this configuration. [Upstream deployment test procedure](https://github.com/HaoRan666666/Dog_deploy/blob/cf7e64ac9a2148d3f58135148c8eb75033c21758/DEPLOYMENT_TEST.md)

## Reproduction entry points / 复现入口

With an Isaac Lab environment already configured, install the training package from the training repository root and run a short blind-stair training smoke test. Replay an existing checkpoint to export the actor, then use the TorchScript file with the MuJoCo runner. Replace both checkpoint paths with your actual files.

```bash
python -m pip install -e source/Dog
python scripts/rsl_rl/train.py --task RP_wd_Walk_Terrain --num_envs 8 --max_iterations 2 --headless
python scripts/rsl_rl/play.py --task RP_wd_Walk_Terrain_Play --num_envs 1 --checkpoint /path/to/model.pt --real-time
python sim2sim/lab2mujoco2.py --ckpt /path/to/exported/policy.pt --input gamepad --no-foxglove
```

These examples follow the upstream README. The Sim2Sim command accepts additional policy checkpoints via its task-specific options and uses the supplied primary model for the default scene flow. The upstream `CM5` build guide documents the reference build and launch sequence. Verify board-specific dependencies, device permissions and CAN/IMU interface names on RDK X5 before launching the control node.

This integration review inspected source, configuration and ONNX structure. It did not run the control node, send hardware commands or replay a simulator.
