# Reinforcement learning methodology / 强化学习方法

This page describes the RP_wd implementation at the training commit listed in [MODULES.md](../MODULES.md). The runner uses RSL-RL PPO and enables running observation normalization for actor and critic. [PPO configuration](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/tasks/manager_based/RP_wd/agents/rsl_rl_ppo_cfg.py)

## Terrain-adaptive reward / 地形自适应奖励

A fixed large posture penalty discourages the body pitch and leg excursion needed at a ledge. The platform task switches term weights using the ground geometry. A yaw-aligned raycaster attached to the base link samples a 1.0 × 0.4 m grid at 0.05 m resolution with a forward offset of 0.10 m. It uses world-frame hit heights on the ground mesh. Define the flatness mask and weight lookup as

$$
F=\mathbf{1}\left[ Q_{0.95}(z_{\rm hit})-Q_{0.05}(z_{\rm hit})<0.05\,\mathrm{m}\right],
\qquad w_i(F)=F w_{i,\rm flat}+(1-F)w_{i,\rm nonflat}.
$$

Let $g_b=(g_x,g_y,g_z)$ be projected unit gravity and $c$ the terrain column. Let $G=1-\mathbf{1}[c\ge7\land -g_z<0.5]$ be the gate for selected joint penalties. For a joint group $S$, set

$$
J_S=\lVert q_S-q_{S,0}\rVert_2
\begin{cases}
1 & \|u\|_2>0 \ \text{or}\ \|v_{b,xy}\|_2>v_{\rm th},\\
5 & \text{otherwise},
\end{cases}
$$

where $u$ is the velocity command. The threshold is 0.3 m/s for all-leg, HIP and KENN terms and 0.1 m/s for ABAD. The terrain-adaptive part of the per-step reward is

$$
r_{\rm adaptive}= -2.5F(g_x^2+g_y^2)-4(1-F)g_y^2
-G\left[0.3F J_{\rm leg}+(1-F)(0.01J_{\rm HIP}+0.03J_{\rm KENN}+0.15J_{\rm ABAD})\right].
$$

These six terms have outer reward weights of one. The Isaac Lab reward manager sums their contributions with the other configured weighted terms, including tracking, contacts, action rate and recovery, and multiplies by the environment step interval. After climbing onto flat terrain, the stronger horizontal posture and nominal-pose penalties take effect again. The team reports an **85 cm** climb. The showcase includes Isaac Lab and MuJoCo clips, and the run records and obstacle measurements are pending. The audited terrain generator defaults to a pit depth range of 0.10–0.80 m. [Platform configuration](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/tasks/manager_based/RP_wd/walk_env_platform_cfg.py) · [Reward functions](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/tasks/manager_based/RP_wd/mdp/rewards.py) · [Platform terrain](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/assets/terrain/platform_terrain.py)

## Asymmetric actor–critic / 非对称 Actor–Critic

The blind stair task `RP_wd_Walk_Terrain` uses a three-frame history of body angular velocity, projected gravity, velocity command, relative leg positions, joint velocities and previous actions. The critic also receives height scan observations for value estimation. The exported actor consumes the proprioceptive history and command, so its deployment requires IMU and motor feedback with no terrain scanner input. `RP_wd_Walk_Stair` uses an additional depth input and is a separate task. [Blind stair configuration](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/tasks/manager_based/RP_wd/walk_env_terrain_cfg.py) · [Policy interface](policy_interface.md)

## Terrain curriculum / 地形课程

Stairs use 30 rows and 10 terrain columns, difficulty from 0 to 1, and stair-height bounds of 0.02–0.25 m for both ascending and descending terrain types. Stair training initializes at level 0. At reset, let $d$ be the XY displacement from the terrain origin, $L$ the tile length, $u_{xy}$ the commanded planar velocity and $T$ the maximum episode duration. The curriculum raises the level if $d>L/2$, otherwise lowers it if $d<0.5\lVert u_{xy}\rVert_2T$. The importer updates environment origins for the new levels. The platform task uses the same progression rule with a 20 × 10 terrain grid and no velocity curriculum. The team reports **25 cm** blind traversal. The generator independently confirms the configured upper parameter bound. [Curriculum source](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/tasks/manager_based/RP_wd/mdp/curriculums.py) · [Stair terrain](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/assets/terrain/step_terrain.py)

## Bipedal wheel locomotion / 后双轮平衡行走

`RP_wd_Walk_Biped` penalizes $g_y^2+g_z^2$ with weight −2.5. The gravity penalty is sign-symmetric about body X. Front-leg and body contact penalties shape the intended nose-up motion, while rear wheels support differential driving. Commands include heading-relative forward speed and world-Z yaw rate with zero lateral command. The configuration penalizes front contact and spinning front wheels, gates foreleg tuck targets on upright progress, and retains limit penalties on ABAD and KENN. The shared action interface sends positions to the legs and velocities to the wheels. [Biped configuration](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/tasks/manager_based/RP_wd/walk_env_biped_cfg.py)

## Fall recovery / 翻倒恢复

The platform task includes recovery in its plane columns. At reset the plane starts upright, on its side or on its back with probabilities 40%, 40% and 20%. Fallen poses randomize yaw and set the starting base height to 0.20 m relative to the terrain origin. The weighted stand-up term is $6\mathbf{1}[c\ge7]\,(-g_z-1)$. The plane-fallen gate disables selected joint and contact penalties below uprightness 0.5. The episode times out after 10 s. The separate fall termination checks $g_z>0.1$ in pit columns only. The audited task uses a shaping objective and timeout for plane recovery. A held-standing success predicate and recorded recovery time remain open evaluation items. The default model on the upstream `CM5` branch is a flat policy, and the deployment fall protection shuts down at its tilt threshold. [Reset events](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/tasks/manager_based/RP_wd/mdp/events.py) · [Termination code](https://github.com/HaoRan666666/Dog_train/blob/fc5688f76e3275c5dada356d7cb23bd077c7bf3b/source/Dog/Dog/tasks/manager_based/RP_wd/mdp/terminations.py) · [Deployment behavior](deployment.md)
