# Module sources / 模块来源

| Role | Repository and review branch | Reviewed commit | Managed snapshot |
| --- | --- | --- | --- |
| Umbrella | [Robocon_Wheeldog_2026](https://github.com/HaoRan666666/Robocon_Wheeldog_2026) · `main` | `008b37442d026324207e80007ed2406f50c7c630` (initial remote README) | Documentation and automation |
| Training & Simulation | [Dog_train · master](https://github.com/HaoRan666666/Dog_train/tree/master) | `fc5688f76e3275c5dada356d7cb23bd077c7bf3b` | `modules/training/` |
| Robot Deployment | [Dog_deploy · CM5](https://github.com/HaoRan666666/Dog_deploy/tree/CM5) | `cf7e64ac9a2148d3f58135148c8eb75033c21758` | `modules/deployment/` |

GitHub identifies `Dog_train` as the renamed `Dog` repository. The training default branch is `master`. Deployment defaults to `main` and this project uses its `CM5` branch. Both upstream repositories retain their own branches, history, issues and pull requests.

## Clone and update / 克隆与更新

Clone the umbrella repository with the commands below. The new integration documentation will appear after its reviewed changes are published.

```bash
git clone https://github.com/HaoRan666666/Robocon_Wheeldog_2026.git
cd Robocon_Wheeldog_2026
git pull --ff-only
```

## Redistribution / 再分发

| Scope | Evidence |
| --- | --- |
| Training | Public visibility and no root license on the reviewed branch. The BPX asset package has a scoped BSD 3-Clause notice. |
| Deployment | Public visibility and no root license on the reviewed branch. `src/inference/LICENSE` contains GPLv3; vendored cnpy carries an MIT notice. Inspect notices and applicable obligations alongside the code selected for redistribution. |
| Team materials | Permission for broader team code, competition material, hardware documents, robot model assets, videos and weights is pending. |

Before enabling a source in [modules.json](modules.json), record approval for the repository, branch and exact paths or path patterns, including third-party notices and any disclosure obligations. Keep patterns narrow. A directory-wide pattern also matches future files, so use it only where the approval covers that scope. Continue review in the source repository when the branch receives new files or licensing changes. The two entries are disabled until a documented approval and reviewed paths are available.

## Snapshot maintenance / 快照维护

The [workflow](.github/workflows/sync_modules.yml) runs daily at 03:23 China Standard Time (19:23 UTC) or via manual dispatch on the destination default branch. It serializes runs and uses the job's short-lived token for destination writes. The local script uses Python 3.9+, Git and a POSIX filesystem.

```bash
python3 scripts/sync_modules.py --check-config
python3 scripts/sync_modules.py
python3 -m unittest discover -s scripts/tests -v
```

With an approved module, the script checks that the canonical upstream is still public, fetches its branch tip anonymously, and reads committed Git blobs matching the reviewed include patterns. It strips Git metadata, skips symbolic links and gitlinks, excludes common sensitive and generated paths and artifact formats, applies 512 KiB per-file and 20 MiB per-module budgets, and stops on recognized credential signatures. Explicit path review is required for sensitive data and secrets outside the detectable formats. Large models and weights belong in upstream releases or an authorized artifact store with checksums and provenance. Approved demo assets can be linked from the README.

The script stages all approved modules and replaces the managed directory only after all fetches and checks succeed. It detects local edits using snapshot hashes and rolls back on promotion errors. After interruption, run it again to recover an interrupted directory swap before making other changes. `modules/manifest.json` records the source URL, branch, commit, UTC sync time, file hashes and executable flags. If only excluded files change, the published snapshot and its metadata remain at the source commit that produced its contents. Git commits and pushes occur only if staged snapshot files actually differ. The job requires a default branch that permits its write token to push. If branch rules reject the update, review the workflow result and use the repository's normal review path.

Files under `modules/` are generated. Make code changes upstream and let sync bring them in. If a previously published path loses permission, suspend synchronization and arrange removal with the repository maintainer, including any history remediation authorization.
