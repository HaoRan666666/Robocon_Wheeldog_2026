# Experiments / 实验记录

| Stage / 阶段 | Evidence currently available / 当前证据 | Missing / 待补充 |
| --- | --- | --- |
| Isaac Lab training | Source definitions for platform, blind stairs, biped and recovery. Stair height parameter ends at 25 cm. | Train/evaluation runs, seeds, checkpoint IDs, terrain dimensions, ablations and learning curves. |
| MuJoCo Sim2Sim | Tracked TorchScript runner and RP_wd model path. | Per-task replay logs and original video, exact checkpoint and matched model/scene revisions. |
| Embedded deployment on RDK X5 | Upstream `CM5` branch configuration specifies 50 Hz inference and 400 Hz control. Default ONNX passes static schema validation. | Hardware traces showing rate, jitter, inference latency and overrun counts. |
| Physical robot motion | Upstream staged hardware test procedure. The project reports below still need stage assignments. | Per-task evidence and an explicit stage assignment for each claim. |

| Task | Project report | Source evidence |
| --- | --- | --- |
| High platform climbing | Up to **85 cm** | Isaac Lab and MuJoCo showcase clips. Run records and measured obstacle dimensions are pending. |
| Blind stair traversal | Up to **25 cm** | Blind actor and stair curriculum with a 25 cm height bound. |
| Bipedal wheel locomotion | Rear two-wheel balancing and locomotion | Biped task, contact constraints and velocity tracking. |
| Fall recovery | Autonomous self-righting | Fallen resets and stand-up shaping in the platform task. Fall shutdown is enabled in the default code path on the upstream `CM5` branch. |

The project reports above need dated evidence and assignment to Isaac Lab, MuJoCo or a physical test. Success rates, maximum speed, recovery time and repeatability are pending.

For each run, record stage, date, task, scene or measured obstacle geometry, training SHA, model digest, test software/config SHA, initial conditions, trial count and success criterion. For deployment traces include platform and loop timing. Attach raw logs and approved photo/video links. See [policy provenance](policy_interface.md) and [publication guidance](../MODULES.md).
