# spark-A D435 vision-guided grasping

This ROS Noetic package implements the task-book workflow for the Sagittarius arm
on spark-A: HSV detection of the red, blue, and green cubes, aligned D435 depth
localization, TF conversion to the arm base, and MoveIt! pick-and-place.
Color order and numbered drop-zone order are separate runtime inputs; all six
permutations of each are accepted and paired by task index.

## Build and dependencies

Install the ROS Noetic packages used by the existing workspace, including
`realsense2_camera`, `moveit_commander`, `cv_bridge`, `message_filters`,
`tf2_ros`, `actionlib`, `actionlib_msgs`, `common`, `b_turnbody_node`, and the
Sagittarius arm SDK. Then build from the workspace:

```bash
cd ~/spark_noetic
catkin_make
source devel/setup.bash
```

## Required hardware calibration

The following user-provided values are now populated in
`config/vision_grasp.yaml`. They must still be checked in RViz and validated
at reduced speed with the arm stationary before running a real task:

* `workspace_bounds.min/max`: collision-checked XYZ limits in `base_frame`.
* `drop_zones.1/2/3`: XYZ coordinates of the three placement regions in the
  initial `base_frame`. They are cached in `placement_fixed_frame` (default
  `odom`) before the task moves and transformed back to the current base frame
  after each chassis turn.
* `grasp_orientation_xyzw`: safe gripper quaternion in the base frame.
* `grasp_z_offset_m` and `place_z_offset_m`: offsets from the observed cube
  surface / placement reference to the MoveIt! end-effector target.

Unset values start as `UNCONFIGURED` strings so ROS1 can load the YAML. The
node rejects incomplete or out-of-bounds calibration and will not move the
arm. Keep MoveIt! collision checking enabled, use a clear test area, and
validate at reduced speed before the acceptance run. Calibrate HSV ranges
under the actual room lighting.

The repository does contain model-defined starting values for the fixed
camera mount, the gripper named states, and the arm `sleep`, `up`, and `home`
states. Task startup verifies that the arm is at `initial_pose_name` (default
`sleep`) and the gripper is at its `open` named state, within
`initial_state_tolerance_rad` (default `0.15` rad). The observation pose is
`sleep`, which the operator confirmed leaves the cubes visible to the camera.
At startup the node stays in this already verified pose for its first
detection; after each placement it returns to `sleep` before detecting the next
cube. After all three tasks, the
regular random-task mode returns to the initial `sleep` pose. The D435
mount model is configured with a `+60 degree` pitch about base Y, so the
camera X axis points downward at 30 degrees from vertical. The optional
static camera transform defaults use the model-derived
`sgr532/base_link -> camera_link` translation `(0.0504495, 0.0175, 0.5292)` m
and pitch `1.0471975512` rad. These values assume the camera rotates around
the URDF camera-joint mount point; measure the transform if the physical pivot
or mounting translation differs. The gripper commands use the SRDF named states `open` and
`close` (the close state is `[-0.028, -0.028]` rad), and the arm returns to its
SRDF `home` state (all six arm joints zero). These are model values, not
independent measurements of your assembled hardware. Verify them against the
installed camera mount and safely validate named poses before real operation.
Current supplied configuration is workspace min/max
`[0.10,-0.25,-0.116]` / `[0.50,0.25,0.35]` m; current grasp offset
`+0.0004` m; placement offset `+0.10` m; grasp quaternion
`[0,0.7068,0,0.7074]`; and place
quaternion `[0,0.5646,0,0.8253]`. From the confirmed top-view layout, the
grasp centers are A `[0.20,0.09]`, B `[0.20,0.00]`, C `[0.20,-0.09]` m in
base-frame XY. The original placement centers were pos1 `[0.09,-0.20]`, pos2
`[0.00,-0.20]`, pos3 `[-0.09,-0.20]` m. Per the latest instruction, all three
were moved 0.10 m forward along the base's `+X` after its `-90 degree` turn.
In the initial base frame this is a `-0.10 m` Y shift, so the configured
centers are pos1 `[0.09,-0.30]`, pos2 `[0.00,-0.30]`, pos3 `[-0.09,-0.30]` m.
After turning, the expected current-base XY is `[0.30,0.09]`, `[0.30,0.00]`,
and `[0.30,-0.09]`. The 0.09 m spacing is derived from a 0.04 m cube side plus
a 0.05 m edge gap. The grasp Z offset was lowered by 0.02 m, from `+0.0204` to
`+0.0004 m`. The placement Z offset was raised by 0.10 m to `+0.10 m`, making
the configured contact Z `+0.0044 m` relative to the prior `-0.0956 m` zone
reference. Verify this new height and the shifted placement coordinates at
reduced speed before any full task; keep MoveIt! workspace and collision checks
enabled.

## Run a randomly drawn task

Edit and save the calibrated values above, then run one complete assignment
using the color and placement slips drawn on site:

```bash
roslaunch spark_vision_grasp vision_grasp.launch \
  start_turn_action_server:=true \
  color_order:="blue,red,green" place_order:="pos3,pos1,pos2"
```

`start_turn_action_server` defaults to `false` to avoid starting a duplicate.
Set it to `true` only when `/turn_body` is not already provided by another
node; the chassis driver and gyro must be active either way. In the
`start_robot_stack:=false` example below, the action server can be started by
this launch while reusing the already-running robot drivers.

When this launch starts the robot stack, the vision-grasp launch allows a
trajectory up to three times its planned duration plus a 2 second margin before
MoveIt! cancels it. This accommodates slower real-arm execution than the
default 1.2 factor while retaining a finite timeout. It does not make a stalled
or unsafe arm motion acceptable; supervise every motion and stop if the arm
does not track its planned path. These limits are applied by the MoveIt! stack
at startup, so restart the stack after changing them. If reusing an already
running MoveIt! stack with `start_robot_stack:=false`, those parameters must
instead be configured in that stack before it starts.

This example creates the runtime mapping `blue -> pos3`, `red -> pos1`, and
`green -> pos2`. Enter the draw results in their drawn order; no source edit
is required. The program accepts both `pos1,pos2,pos3` and the legacy numeric
forms `1,2,3`. Each color and position must occur exactly once, supporting all
six color permutations and all six position permutations. The two lists are
paired by index, and one complete pick-and-place is executed for each pair.

The launch starts the existing Sagittarius MoveIt! configuration (including
RViz by default) and Spark D435/arm bringup. The camera driver publishes image
topics but does not open a video window; use `rqt_image_view` to view the live
stream. If those drivers are already running, start the node alone
with the same calibrated parameters instead of launching duplicate drivers:

```bash
roslaunch spark_vision_grasp vision_grasp.launch \
  start_robot_stack:=false \
  start_turn_action_server:=true \
  color_order:="blue,red,green" place_order:="pos3,pos1,pos2"
```

The standalone mode assumes MoveIt!, the arm and chassis drivers, the D435
streams, and the camera-to-base TF are already active. Ensure exactly one
`/turn_body` server is active: keep `start_turn_action_server:=true` if this
launch should start it, or remove that argument if the server is already up.
Orders are validated as exact permutations; invalid, incomplete, or duplicate
orders abort before any arm motion. The two orders are paired by position in
the lists, not by a fixed color-to-zone mapping.
The state topic publishes `WAITING_FOR_TASK`, `IDENTIFY_TARGET`,
`GET_VISION_COORDINATES`, `PLAN_GRASP`, `GRASP_AND_LIFT`,
`TRANSFER_AND_PLACE`, `RELEASE_OBJECT`, `NEXT_TARGET`, `VERIFY_PLACEMENT`, and
`ALL_COMPLETE_RESET` during normal task flow; failures publish `ERROR` and
log the reason. A target that is not detected stably before the configured
timeout, or any failed MoveIt! motion, aborts the task.
For every pair, the node selects the corresponding `drop_zones` XYZ using that
pair's drawn `pos1/pos2/pos3` value, turns the chassis right by the configured
angle (default `-90 degrees`), transforms the cached `odom` placement point
back into the current `base_frame`, releases the cube and retreats. It then
returns the arm to the camera-visible `sleep` observation pose, turns left by
`+90 degrees`, and continues to the next color. Camera-based placement
verification is disabled by default (`verify_placement_visually: false`)
because the current camera view does not reliably include the placement zones;
the node logs this explicitly and proceeds only after successful release,
retreat, and return motions. Enable that parameter only if the placed cubes are
visible from the `sleep` observation pose. This keeps numbered placement zones
fixed in the world while the chassis turns. Any action, planning, or enabled
verification failure stops the sequence; if the base
may remain turned, the error warns that its orientation needs manual assessment
before recovery. The task sheet specifies a random order of three numbered
placement regions; the right/left turn is the selected motion strategy for this
confirmed layout, not a fixed color-to-zone mapping. See
[`智能复合机器人视觉+机械臂抓取联动任务书.pdf`](../../../智能复合机器人视觉+机械臂抓取联动任务书.pdf).

The node publishes its finite-state status on
`/sgr532/vision_grasp_node/state`, the annotated image on
`/sgr532/vision_grasp_node/debug_image`, a color-coded threshold mask on
`/sgr532/vision_grasp_node/mask_image`, and JSON detections on
`/sgr532/vision_grasp_node/detections`. Each detection includes `color`, pixel
center `u` and `v`, and `area_px`. Normal grasp mode synchronizes the color and
aligned-depth images. Vision-only mode subscribes to the color image by itself,
so HSV recognition can be tested without depth, camera calibration, MoveIt!,
or arm motion. Camera calibration and TF are needed for 3D localization; 2D
color detections are still published if camera calibration is missing or
valid depth cannot be sampled near the center. Invalid image encodings or
unsynchronized streams in grasp mode are skipped.

The integrated main program is
[`scripts/vision_grasp_node.py`](./scripts/vision_grasp_node.py). It validates
the two runtime orders, pairs them by index, waits for a stable detection of
the requested color, requires valid depth and camera-to-base TF, then performs
pregrasp, descend, close/grasp verification, lift, transfer, release, retreat,
and placement verification. Before the next pair it returns to the SRDF
`observation_pose_name` (default `sleep`); after the last pair it returns to
`initial_pose_name` (default `sleep`). The configured observation, home, and
initial pose names are checked against the MoveIt! SRDF named targets at
startup. A missing target or invalid depth is reported
after `target_wait_timeout_s`; TF and MoveIt! failures abort immediately,
publish `ERROR`, stop the arm/gripper commands, and shut down the task node.

## Supervised single-cube hardware test

After checking camera/TF, MoveIt! planning, the turn action server, and the
gripper, run one cube through the supervised pick-and-place sequence, including
the configured chassis turn and return.
This mode does not require three-item lottery orders. It uses the selected
`test_color` and `test_position`, first verifies the arm is in `sleep` and the
gripper is open, then plans a supervised move to the observation pose before
looking for the cube. It plans each arm/gripper motion before execution, and
waits for an explicit ROS service confirmation before every arm, gripper, and
base-turn action. If the reported initial joint state does not match
`sleep`/`open`, the node aborts without moving. Clear the work area and keep
the emergency stop available first.

With the robot drivers, MoveIt!, D435, and TF already running, start exactly
one test node. Ensure there will be exactly one `/turn_body` action server:

```bash
roslaunch spark_vision_grasp vision_grasp.launch \
  start_robot_stack:=false \
  start_turn_action_server:=true \
  single_grasp_test:=true \
  test_color:=blue test_position:=pos1 \
  color_order:="" place_order:=""
```

Replace `blue` with `red` or `green`, and `pos1` with `pos2` or `pos3` as
appropriate. The node detects the selected color, computes its base-frame
point, and plans one step at a time. In a second terminal, watch the requested
step:

```bash
rostopic echo /sgr532/vision_grasp_node/test_step
```

Each successful plan is published to the MoveIt! planned-trajectory display
topic (`/sgr532/move_group/display_planned_path`). In RViz, inspect the
proposed arm or gripper motion. Only after reviewing the trajectory, verifying
the area is clear, and deciding the step is safe, authorize that single step:

```bash
rosservice call /sgr532/vision_grasp_node/confirm_step "{}"
```

Call the service once per requested step; an early call is rejected, and no
step proceeds without its confirmation. The sequence includes pregrasp,
descent, gripper close, lift, a confirmed right chassis turn, transfer to the
selected numbered zone, placement, release, retreat, observation pose, and a
confirmed left chassis return. On planning, grasp verification, or execution
failure, the test aborts rather than continuing to the next step; the operator
must assess the arm/object and chassis state before recovery. This is still a
real hardware motion test, not a simulation, and service confirmation does not
replace collision checks, supervision, or the emergency stop.

## Test camera-frame 3D coordinates without moving the arm

Keep the D435 launch running and start localization-only mode in a second
terminal:

```bash
roslaunch spark_vision_grasp vision_grasp.launch \
  depth_position_only:=true start_robot_stack:=false \
  color_order:="" place_order:=""
```

Read `/sgr532/vision_grasp_node/detections`. Each color entry includes
`depth_valid`, `depth_m`, `camera_frame_id`, and `xyz_camera_m` when depth is
valid. The node also prints valid camera-frame coordinates in meters. It does
not initialize MoveIt! or command the arm. A zero-only/invalid depth
neighborhood is reported with `depth_valid: false` and `depth_error`; no
fabricated XYZ is output.

For optical-frame coordinates, +X points right in the image, +Y points down,
and +Z points forward from the camera. The pinhole equations are
`X = (u - cx) * Z / fx`, `Y = (v - cy) * Z / fy`, and `Z = measured_depth`.
The implementation uses the median of valid samples in a small window around
`(u,v)` to avoid a single zero-depth hole; `16UC1` depth is converted from
millimeters to meters, and `32FC1` is treated as meters.

### Camera calibration checks

* Use `/camera/color/camera_info` for the color image's matching resolution;
  `K[0]`, `K[4]`, `K[2]`, and `K[5]` are `fx`, `fy`, `cx`, and `cy`. The CameraInfo
  distortion coefficients in `D` are applied to the detected pixel too.
* The depth image must be aligned to the color image and have the same pixel
  dimensions. Do not use raw, unaligned depth with color-image `(u,v)`.
* Preserve the image and CameraInfo frame/resolution pair. Use the D435's
  calibrated CameraInfo; do not substitute guessed focal lengths or image
  center. If the stream profile, resolution, or image processing changes,
  verify the matching CameraInfo and alignment again.
* These XYZ values are in the camera optical frame, not the robot base frame.
  Robot motion additionally requires a correctly published camera-to-base TF
  (and camera-to-robot extrinsic calibration); localization-only mode never
  moves the arm.

### Transform camera XYZ into the arm base frame

The node listens to TF2 in depth-position and grasp modes. For every valid
camera-frame point it transforms the `PointStamped` at the image timestamp
from `camera_info.header.frame_id` into `base_frame` (default
`sgr532/base_link`). Successful detections also contain `base_frame_id` and
`xyz_base_m`, and the node prints `Base-frame XYZ` in meters. If TF is missing,
the camera-frame coordinates remain available and the detection reports
`tf_error`; the node does not substitute identity coordinates.

The launch file can optionally publish a static transform. It is disabled by
default so it does not conflict with a robot-description/driver TF publisher.
For a model-based localization check when that TF edge is not already present,
set `publish_static_camera_tf:=true`. The launch defaults use the model-derived
translation; override the parameters only with another measured transform:

```bash
roslaunch spark_vision_grasp vision_grasp.launch \
  depth_position_only:=true start_robot_stack:=false \
  publish_static_camera_tf:=true \
  base_frame:=sgr532/base_link camera_frame:=camera_link \
  camera_tf_x:=0.0504495 camera_tf_y:=0.0175 camera_tf_z:=0.5292 \
  camera_tf_yaw:=0.0 camera_tf_pitch:=1.0471975512 camera_tf_roll:=0.0 \
  color_order:="" place_order:=""
```

These are model-derived values, not a hand-eye calibration result. They come
from the Spark chassis D435 mount and Sagittarius arm base origins in the
robot descriptions, assuming both are assembled as described and share
`base_footprint`: the camera joint mount point is
`(0.0836242, 0, 0.65095)` m in chassis `base_link`, and the camera link is
offset from that point by `(0, 0.0175, 0.0125)` m. With the configured
`+60-degree` pitch, rotating that offset and subtracting the arm base origin
produces the stated `sgr532/base_link -> camera_link` translation. The chassis
`base_footprint -> base_link` and arm `base_footprint -> sgr532/base_link`
origins are `(0, 0, 0.01)` m and `(0.044, 0, 0.138)` m, respectively.
ROS1's `static_transform_publisher` arguments are
`x y z yaw pitch roll parent child`.
Thus this launch publishes `base_frame -> camera_frame`; TF2 uses that edge
inversely when converting a point from camera to base. For the D435, set
`camera_frame:=camera_link` so the static edge connects to the existing
RealSense frame tree; the optical frame from CameraInfo is already a child
further down that tree. Do not add a competing parent directly to
`camera_color_optical_frame`.

Only launch this static edge if no robot-description/driver node already
publishes the camera under the chassis and no other node publishes the same
base-to-camera transform. If `start_robot_stack:=true` already builds the full
Spark description with its D435 sensor, keep `publish_static_camera_tf:=false`
and use the robot's existing TF tree. A D435 rigidly mounted on the arm needs
eye-in-hand calibration and a TF chain that follows the arm; a fixed transform
is appropriate only for a stationary camera or fixed mount. Treat the
model-derived transform as a configuration starting point: verify it on the
assembled hardware before using converted coordinates for motion.

With the robot and camera TF publishers running, verify the transform in one
terminal:

```bash
rosrun tf tf_echo sgr532/base_link camera_color_optical_frame
```

In another terminal, run the depth-position-only command above and inspect
the node log or `/sgr532/vision_grasp_node/detections`. Each depth-valid
object should have `xyz_base_m` when TF is available. Compare values after
moving a target: base coordinates should change consistently with its
position. This validates the transform path, not the calibration accuracy;
compare against known measured points before using the transform for any
robot motion.

## Tune and verify HSV recognition

For a camera-only check, start the launch in vision-only mode. This starts the
image-processing node without initializing MoveIt! or requiring motion
calibration, and it never commands arm motion:

```bash
roslaunch spark_vision_grasp vision_grasp.launch \
  vision_only:=true color_order:="" place_order:=""
```

If camera and robot drivers are already running, add
`start_robot_stack:=false`. Open two terminals:

```bash
rosrun rqt_image_view rqt_image_view
# In the viewer, select /camera/color/image_raw, then
# /sgr532/vision_grasp_node/mask_image, or /sgr532/vision_grasp_node/debug_image.
```

1. Place one red, one blue, and one green cube in view, with space between
   them. First confirm the unprocessed color image is correctly exposed and
   the cubes occupy enough pixels.
2. The `hsv_ranges` in `config/vision_grasp.yaml` use OpenCV's H range
   **0–179** and S/V ranges **0–255**. Tune one color at a time using the mask:
   mask pixels should cover the cube, not the background. Lower/raise H to
   adjust hue; lower S to accept less saturated colors; lower V to accept
   darker pixels. Raise S/V lower bounds to reject gray/dark background noise.
   Red hue wraps around zero, so adjust both red ranges together as needed.
3. If cube masks have holes or isolated pixels, adjust S/V bounds first. The
   detector applies 3x3 morphological opening (remove specks) and closing
   (fill small holes), then rejects contours smaller than `min_contour_area`
   square pixels. Lower that area only if distant cubes are being filtered;
   raise it if small background blobs remain.
4. Save the YAML and restart the node to load the new thresholds. Confirm that
   the overlay labels show the right color and `(u,v)` center on every cube.
   `area_px` is the contour area in square pixels, not the filled pixel count.
5. In another terminal, inspect the per-frame machine-readable detections:

   ```bash
   rostopic echo /sgr532/vision_grasp_node/detections
   ```

   With all three cubes visible, each JSON message's `objects` list should
   contain red, blue, and green entries with plausible centers and nonzero
   areas. Move each cube separately and confirm only that cube's center moves;
   cover one cube and confirm its entry disappears. Test at the actual working
   distance and under the expected lighting. Repeat at least 10 frames per
   color and record true detections and false positives. Do not start the arm
   until camera-only tests pass and the robot's motion calibration is complete.

## Task states and failure handling

For each assignment, the state machine waits for a stable color/depth
detection, transforms the 3D point through TF, moves to pregrasp and grasp,
closes and verifies the gripper using the Sagittarius servo feedback service,
lifts, transfers, places, opens, retreats, returns to the camera-visible
`sleep` pose, and turns the chassis back before the next color detection.
Camera-based placement verification is optional and disabled by default;
enable `verify_placement_visually` only if the placed cubes are actually in
view from `sleep`. It returns to `sleep` after all three cubes. Missing/unstable
pick targets, invalid depth, TF errors, out-of-workspace targets, failed
MoveIt! execution, and failed gripper verification stop the current task and
report `ERROR`; no automatic retry or blind release is performed.

The included tests exercise all six color orders, all six placement orders,
all 36 color/placement order pairings, synthetic simultaneous red/blue/green
cubes, multiple same-color contours, center/area output, and noise filtering.
Run them with:

```bash
cd ~/spark_noetic
catkin_make run_tests_spark_vision_grasp
```
