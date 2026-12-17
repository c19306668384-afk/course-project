# Spark-A 机器人竞赛项目 — 工作记忆文档

> 生成时间：2026-11-30
> 项目：智能复合机器人物流仓储定点巡航
> 目的：记录机器人硬软件配置、已修改的文件、测试结果、当前问题与解决方案

---

## 一、机器人基本信息

### 硬件平台
| 组件 | 型号 | 关键参数 |
|---|---|---|
| 机器人本体 | Spark-A | 差速驱动移动底盘 + 机械臂 + 激光雷达 + 深度相机 |
| 激光雷达 | YDLIDAR G6 | 三角测距，波特率 512000，10Hz，360°全向，25m 量程 |
| 深度相机 | Astra Pro | （未详细测试） |
| 底盘驱动 | 差速驱动 | 自带内置 IMU |
| 上位机 | 工控机 | Ubuntu 20.04 + ROS Noetic |

### 软件与环境
| 项目 | 值 |
|---|---|
| ROS 版本 | Noetic |
| 工作空间 | `~/spark_noetic` |
| 串口设备（雷达） | `/dev/ydlidar`（udev 规则自动创建） |
| 串口设备（底盘） | `/dev/sparkBase`（udev 规则自动创建，VendorID `1a86` / ProductID `7523`） |

### ROS 话题与坐标系
| 话题 | 频率 | frame_id | 说明 |
|---|---|---|---|
| `/scan` | ~10Hz | `lidar_link` | YDLIDAR G6 激光数据 |
| `/odom` | ~12.5Hz | `odom_wheel` → `base_footprint` | Spark-A 轮式里程计 |
| `/imu_data` | — | `IMU_link` | Spark-A 内置 IMU（含 orientation + angular_velocity + linear_acceleration） |
| `/cmd_vel` | — | — | 速度指令订阅 |
| `/map` | — | `map` | gmapping 发布的栅格地图 |

### URDF 中的关键坐标系关系（`spark_lidar.urdf`）
```
base_link ──[xyz: 0,0,0.08; rpy: 0,0,π]──► lidar_link
```
注意：雷达反装，yaw 方向有 180° 偏移。

---

## 二、已修改的文件清单

### 修改 1：修复雷达 frame_id 与 TF 对齐 URDF

**根因**：URDF 中雷达坐标系叫 `lidar_link`，但 ydlidar launch 里写的是 `laser_frame`，导致 `/scan` 数据无法关联到 TF 树。

**修改文件**（全部批量修改）：
- `src/spark_driver/lidar/ydlidar_g6/launch/G6_G7.launch`
- `src/spark_driver/lidar/ydlidar_g6/launch/G6_7hz.launch`
- `src/spark_driver/lidar/ydlidar_g6/launch/` 下共 9 个 `.launch` 文件
- `src/spark_driver/lidar/ydlidar_g2/launch/` 下共 4 个 `.launch` 文件

**改动内容**：
```xml
<!-- 修改前 -->
<param name="frame_id" value="laser_frame"/>

<!-- 修改后 -->
<param name="frame_id" value="lidar_link"/>
```

**同时恢复了被注释的 static_transform_publisher**（位置：`G6_G7.launch` 原第 35~36 行，现已恢复）：
```xml
<node pkg="tf" type="static_transform_publisher" name="base_link_to_lidar_link"
      args="0 0 0.08 0 0 3.14 base_link lidar_link 40"/>
```
参数完全对齐 URDF 定义（xyz: 0,0,0.08; rpy: 0,0,π）。

---

## 三、测试结果汇总

### ✅ 已验证通过的项

| # | 测试内容 | 命令 | 结果 |
|---|---|---|---|
| 1 | 雷达串口设备存在 | `ls -l /dev/ydlidar` | ✅ udev 规则生效，软链接正确，权限 666 |
| 2 | 雷达驱动启动无报错 | `roslaunch ydlidar_ros_driver G6_G7.launch` | ✅ 雷达旋转，终端无 ERROR，Firmware 3.2 / Hardware 3 |
| 3 | `/scan` 话题频率 | `rostopic hz /scan` | ✅ 稳定 ~10Hz |
| 4 | RViz 点云可视化 | `rosrun rviz rviz` | ✅ 墙壁显示为清晰弧线，Fixed Frame 设为 `lidar_link` |
| 5 | 底盘驱动启动 | `roslaunch spark_base spark_base.launch` | ✅ `/cmd_vel` 和 `/odom` 话题存在 |
| 6 | 键盘遥控 | `rosrun spark_teleop spark_teleop_node 0.14 0.5` | ✅ 机器人能前进/后退/转向 |
| 7 | `/odom` 话题频率 | `rostopic hz /odom` | ✅ 稳定 12.5Hz |
| 8 | TF 链完整性 | `rosrun tf tf_echo odom base_footprint` | ✅ 持续输出 Transform，完整 TF 链：`map → odom → base_footprint → base_link → lidar_link` |


### ❌ 未解决的问题

| # | 问题 | 现象 | 根因分析 |
|---|---|---|---|
| 1 | **机器人走不直** | 按键盘 `i` 前进，机器人总是向右弯 | 见下方"问题根因深度分析" |
| 2 | **转弯后定位飘** | 旋转 RViz 中机器人位置漂移，地图重影 | 航向角完全靠轮式编码器差分开环计算，每次转向累积误差 |
| 3 | **建图精度不够** | 绕场地走一圈，墙壁不完全闭合，弯道处有重影 | 上述 1+2 导致的里程计漂移 |

---


## 四、重要提醒

1. **G6 的波特率必须是 512000**，不要抄 G2 launch 里的 230400
2. **frame_id 已经从 laser_frame 改成 lidar_link**，后续所有 launch 文件都用 `lidar_link`
3. **URDF 中雷达 yaw 有 180° 偏移**（反装），任何手动补 TF 时别忘了这个参数
