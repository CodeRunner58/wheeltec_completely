#!/bin/bash
source /opt/ros/noetic/setup.bash
# 确保以下路径在你的机器上真实存在
source /home/ubuntu2004/home/wheeltec/wheeltec_lidar/devel/setup.bash
source /home/ubuntu2004/home/wheeltec/wheeltec_robot/devel/setup.bash
source /home/ubuntu2004/home/wheeltec/Autoware_navigation/devel/setup.bash

# 启动导航
roslaunch wheeltec_nav navigation.launch
