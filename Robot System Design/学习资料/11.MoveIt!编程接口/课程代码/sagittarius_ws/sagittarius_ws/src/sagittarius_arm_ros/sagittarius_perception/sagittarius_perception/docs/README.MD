# 视觉功能包说明

## 硬件安装

以A4纸的大小打印路径为`sagittarius_perception/sagittarius_perception_toolbox/images/tags/tag41_12_00341_01826_00908_01611.pdf`的文件。

剪下其中一个二维码，粘贴到机械臂6号舵机上。二维码中心对准舵机中心

![1](.\image\1.jpg)



## 软件安装与编译

将功能包放到`~/sagittarius_ws/src/sagittarius_arm_ros/`中

**apriltag**

如果未安装 apriltag 的依赖库，安装方法如下

先复制 `~/sagittarius_ws/src/sagittarius_arm_ros/sagittarius_perception/3rd_app/apriltag.zip` 到其他目录, 例如 `~/Downloads`

  解压 apriltag.zip 得到 apriltag 文件夹, 打开终端并输入下列指令

```
cd ~/Downloads/apriltag
cmake
sudo make install
cd ~/sagittarius_ws
```

**编译**

打开终端执行下面指令编译

```
cd ~/sagittarius_ws
catkin_make
```

## 标定

深度摄像头手眼标定的方案是eye-to-hand

连接机械臂数据线与深度摄像头数据线

打开终端1，执行以下命令

```bash
cd ~/sagittarius_ws/
source devel/setup.bash
roslaunch sagittarius_perception calibrate.launch
```

![1](.\image\2.png)

执行后会启动rviz、PointCloud Tuner GUI、ArmTag Tuner GUI三个界面，标定使用 ArmTag Tuner GUI

**ArmTag Tuner GUI**

用于标定摄像头与机械臂之间的位置关系

1. 把摄像头放置到能看到机械臂标定二维码和识别区域的地方
2. 点击开始捕获
3. 如果点云正确的附着在机械臂表面，则标定成功，如果不正确，需要调整摄像头位置，或检查标定二维码的方向是否正确

标定完成后会自动保存标定参数，可直接退出程序

## 调整识别的参数

打开终端1，执行以下命令

```bash
cd ~/sagittarius_ws/
source devel/setup.bash
roslaunch sagittarius_perception calibrate.launch
```

执行后会启动rviz、PointCloud Tuner GUI、ArmTag Tuner GUI三个界面，调整识别的参数使用 PointCloud Tuner GUI

**PointCloud Tuner GUI**

用于过滤点云，识别物体的调整器，过滤器说明如下：

**裁剪框过滤器**：裁剪点云，减少识别范围

**体素网格过滤器**：将立方体范围内多个点合成为一个点。增加值能有效减少点的数量，但过大点云会变得粗糙，可能导致细节丢失

**平面分割过滤器**：用于识别代表平面的点并分割（如桌面，平面）。"最大迭代次数" 是识别平面最大迭代的次数；默认 50。"切割距离阀值 [m]" 是切割面两面的切割距离

**半径异常过滤器**：用于过滤上面过滤器过滤后仍然存在的噪点，点云中任意一点，如果半径范围内至少有x个点，则保留这个点，否则去除这个点。"搜索半径" 是搜索的半径，"最少邻近点" 是半径内最少的邻近点

**集群过滤器**：用于识别集群。"集群范围阈值 [m]" 指任意一点，与其他点的距离的阈值，阈值范围内视为同一个集群；"最大规模" 指同个集群内，超过最大规模点的数量时，不再视为集群；"最小规模" 指同个集群内，超过最小规模点的数量时，才视为集群



调整参数后，需要手动保存参数到目录。默认启动的路径是`pkg{sagittarius_perception}/config/filter_params.yaml`

## 识别与抓取

### 物体识别

打开终端1，执行以下命令

```bash
cd ~/sagittarius_ws/
source devel/setup.bash
roslaunch sagittarius_perception do.launch
```

为了不让机械臂干扰识别，建议控制机械臂末端，移动到识别区以外的地方。

打开终端2，执行以下命令

```bash
cd ~/sagittarius_ws/
source devel/setup.bash
rosrun sagittarius_perception get_cube_msg.py __ns:="sgr532"
```

终端打印识别到的物体信息

![3](.\image\3.png)

### 物品抓取

打开终端1，执行以下命令

```bash
cd ~/sagittarius_ws/
source devel/setup.bash
roslaunch sagittarius_perception do.launch
```

为了不让机械臂干扰识别，建议控制机械臂末端，移动到识别区以外的地方。

打开终端2，执行以下命令

```bash
cd ~/sagittarius_ws/
source devel/setup.bash
rosrun sagittarius_perception pick_place_sa.py __ns:="sgr532"
```

识别到的物体抓取，并放置到固定位置

### 颜色识别分类

打开终端1，执行以下命令

```bash
cd ~/sagittarius_ws/
source devel/setup.bash
roslaunch sagittarius_perception do.launch
```

为了不让机械臂干扰识别，建议控制机械臂末端，移动到识别区以外的地方。

打开终端2，执行以下命令

```bash
cd ~/sagittarius_ws/
source devel/setup.bash
rosrun sagittarius_perception color_classifcation.py __ns:="sgr532"
```

识别到的物体抓取，并分类到位置
