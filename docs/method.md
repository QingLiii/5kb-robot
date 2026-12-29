# How the controller was built

## Development and prior knowledge

This is a human-guided experiment in [Heuristic Learning](https://trinkle23897.github.io/beating-neural-nets/). A human set goals, challenged assumptions and chose which constraints to remove. Codex wrote and revised Python code using feedback from development episodes, contact traces and image probes. Each iteration changed source code. The deployed controller calls no language model, loads no learned weights and consumes no demonstration trajectories.

The developer and coding agent had access to task descriptions and public [INTACT-Zero demonstrations](https://roboparty.github.io/INTACT-Zero/). Early probes used simulator ground truth to debug contact and kinematics. We subsequently removed this access from the policy. We did not train the coding model or audit its pretraining corpus. We make no claim that the tasks, videos, algorithms or similar examples were absent from its training data. In this repository, JEPA means arranging the four physical letters J, E, P and A. The experiment does not implement or evaluate a joint-embedding predictive architecture.

Three examples of code changes driven by failures:

- A square top cannot distinguish four headings. The first cube controller assumed a blue top. The current version combines a fourth image moment with the colors of the top and a visible side. When blue faces down, the robot tips the cube, releases it, and takes another image before attempting the next grasp.
- An open case lid can hide a docking slot. Locating the lip at desk height and using a 16 mm band gives a more reliable case center than using the apparent center of the lid.
- The wrists could collide during overlapping approaches. The second arm now waits 125 control ticks in the earbud task. This is a hand-designed timing choice that depends on the workspace.

## Observation and action boundaries

The policy receives a 1280 × 840 RGB array when it requests one, otherwise None. Both arms share the same frame. The evaluator chooses the scene and sets the initial state. It never passes the condition name, seed, camera pose, object coordinates, segmentation, depth or measured joint state to the policy. The renderer knows the scene state. The scorer observes it independently. A replay can run the controller on recorded images without importing MuJoCo.

The lens intrinsics and rectangular desk size are known. Four fitted table edges give corners for a perspective pose estimate. One image can be reprojected at different heights. Marker cups are identified by their top rims at 78 mm. The case is located by the wall at table level. The controller uses color, geometry and left/right work zones to select task-specific code. Marker and earbud trials use one initial frame. The cube can be photographed again after tipping. The letters are checked during approach and descent for new pixels outside a dilated mask.

Each arm generates waypoints. A shared cubic interpolation and inverse kinematics routine converts them into joint targets. Every 20 ms the policy returns five 4 ms position commands. The simulator implements position servos and gravity compensation. The scorer uses actual contacts and final poses. The extra movie camera only renders the stored trajectory after scoring.

## Scoring guide

Distances below are in millimeters. The full numeric rules are in [certify.py](../targets/certify.py) and [letters.py](../targets/letters.py). The original [frozen protocol](../targets/protocol.md) and [holdout plan](../targets/holdout.md) are retained in Chinese to preserve their hashes.

| Condition | Randomization and required outcome |
| --- | --- |
| cube | All six stable starting faces, continuous yaw over a full turn, center x from −92 to −16 and y from −72 to 8. A single outer layer can rotate. With center height ≥80, four finger pads must hold the intended bodies simultaneously for at least 600 ms and achieve 85–95° relative rotation in the same continuous grip. Body orientation error ≤5°. Set down and release within 15.44 s. The second arm is side-mounted for this scene. |
| marker | Two 140 mm pens. Left and right cup centers are independently sampled in x from −300 to −100 and 100 to 300, respectively, and y from 195 to 315. Both pens must be lifted, turned upright and released. Each must finish within 17 mm of its cup axis and 12° of vertical in 5.4 s. |
| buds | Two simplified earbuds and a passive lid. The case center is sampled in x from −75 to 75 and y from 50 to 130. Each bud must be grasped and lifted. Before closure both must be seated in their own slots. A physical push on the lid is required. Final slot errors <8 mm horizontally, <2 mm vertically, orientation error <12°, lid error <3° in 7.4 s. |
| plain | Lift, arrange and release all four letters. Across the final 320 ms the maximum horizontal, vertical and orientation errors must stay within 5 mm, 2 mm and 5° respectively. Total time 7.4 s. |
| push and late | Identical letter goals with a 140 ms horizontal force during approach or early descent. The selected letter must measurably move at least 35 mm. A trial with no valid shove is counted as a miss. |

The evaluator also checks stability, command bounds, collisions and release. Both cups and the case are stationary after reset. The same policy is used across scenes, but robot mounts and the physical models differ. The experiment does not solve a scrambled Rubik's Cube, test electrical charging, simulate a moving human hand, or measure real-world performance.

## What a new seed tests

Developing code against scene feedback can overfit even without gradient updates. Known colors, fixed lighting, camera intrinsics, object geometry and scene generation rules all simplify this benchmark. New seeds test unseen draws inside those assumptions. They do not establish generalization to a different robot, sensor, layout distribution or renderer.

The primary evaluation used separate seeds from development. After freezing the source, a second evaluation drew 6,000 distinct episode seeds from an OS-generated master seed. We recorded the manifest before evaluating it. We kept failures and did not use this holdout to tune the frozen policy. This is a local holdout without third-party custody. The two sets are reported separately. A new experiment can use a master seed provided by someone else.

Changing only the target locations in the input photographs while holding the physical scenes fixed reduced marker success from 100/100 to 0/100 and earbud success from 100/100 to 1/100. This [paired control](../targets/results/swap.csv) shows that these actions depend on the target image. It does not test robustness to unseen object classes.
