cmake_minimum_required(VERSION 3.0.2)
project(wheeltec_nav)
find_package(catkin REQUIRED COMPONENTS
  roscpp move_base costmap_2d nav_msgs sensor_msgs geometry_msgs tf2_ros
)
catkin_package()