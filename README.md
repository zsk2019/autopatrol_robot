# FishBot ROS 2 Workspace

本目录包含 FishBot 的 Gazebo 仿真、Nav2 导航、自动巡航、语音播报和到点拍照功能。

## 功能包

- `fishbot_description`：机器人模型、Gazebo 仿真、传感器与 ros2_control 配置。
- `fishbot_navigation2`：地图、定位、路径规划和 Nav2 参数。
- `autopatrol_interfaces`：自动巡航使用的 ROS 2 接口。
- `autopatrol_robot`：循环巡航、语音播报和到点拍照节点。
- `fishbot_application`：FishBot 应用示例。

## 构建

在工作区根目录执行：

```bash
cd ~/rosStudy/chapter7/chapt7_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
source install/setup.bash
```

## 运行

启动 Gazebo 仿真：

```bash
ros2 launch fishbot_description gazebo_sim.launch.py
```

新终端中启动 Nav2：

```bash
cd ~/rosStudy/chapter7/chapt7_ws
source install/setup.bash
ros2 launch fishbot_navigation2 navigation2.launch.py
```

新终端中启动自动巡航和语音播报：

```bash
cd ~/rosStudy/chapter7/chapt7_ws
source install/setup.bash
ros2 launch autopatrol_robot autopatrol.launch.py
```

机器人会循环访问 `autopatrol_robot/config/patrol_config.yaml` 中配置的目标点，到达后拍摄一张图片、播报到达信息，并停留 3 秒再前往下一个目标点。

## 配置

巡航目标点、相机话题和图片目录位于：

```text
autopatrol_robot/config/patrol_config.yaml
```

图片默认保存到：

```text
~/autopatrol_images
```

Nav2 的目标位置和朝向容差位于：

```text
fishbot_navigation2/config/nav2_params.yaml
```

## 语音依赖

```bash
sudo apt install espeak-ng
python3 -m pip install --user --break-system-packages py-espeak-ng
```
