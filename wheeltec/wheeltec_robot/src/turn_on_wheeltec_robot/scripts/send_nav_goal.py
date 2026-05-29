#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
阿克曼转向车自主导航目标点发送节点
功能：向 move_base 发送导航目标点，实现基于 ROS Navigation Stack 的自主路径规划
机器人类型：阿克曼转向（Ackermann Steering）智能车
建图算法：LIO-SAM 3D SLAM
作者：Robot Development Team
日期：2026-03-23
"""

import rospy
import actionlib
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal
from geometry_msgs.msg import PoseStamped, Point, Quaternion
from tf.transformations import quaternion_from_euler


class NavigationGoalSender:
    """
    导航目标点发送器类
    负责与 move_base 交互，发送目标点并监听执行结果
    """
    
    def __init__(self):
        """
        初始化节点、action 客户端和相关参数
        """
        # 初始化 ROS 节点
        rospy.init_node('send_nav_goal_node', anonymous=False)
        rospy.loginfo("=" * 60)
        rospy.loginfo("正在启动阿克曼车自主导航目标点发送节点...")
        rospy.loginfo("=" * 60)
        
        # 创建 SimpleActionClient，连接到 move_base
        rospy.loginfo("正在连接到 move_base action 服务器...")
        self.client = actionlib.SimpleActionClient('move_base', MoveBaseAction)
        
        # 等待服务器启动（最多等待 30 秒）
        if not self.client.wait_for_server(rospy.Duration(30)):
            rospy.logerr("无法连接到 move_base 服务器！请确保 move_base 节点已启动。")
            rospy.logerr("启动命令：roslaunch turn_on_wheeltec_robot navigation.launch")
            raise Exception("move_base 服务器连接失败")
        
        rospy.loginfo("成功连接到 move_base 服务器！")
        rospy.loginfo("=" * 60)
        
        # 相对坐标系（机器人坐标系）
        self.relative_frame = "base_footprint"  # 也可以使用 "base_link"
        
        # 目标点参数
        self.target_distance = rospy.get_param('~target_distance', 3.0)  # 正前方距离（米）
        self.target_lateral = rospy.get_param('~target_lateral', 0.0)    # 侧向偏移（米）
        self.target_yaw = rospy.get_param('~target_yaw', 0.0)            # 目标朝向（弧度）
        
        rospy.loginfo(f"目标点参数：")
        rospy.loginfo(f"  - 前方距离: {self.target_distance} m")
        rospy.loginfo(f"  - 侧向偏移: {self.target_lateral} m")
        rospy.loginfo(f"  - 目标朝向: {self.target_yaw} rad ({self.target_yaw * 180 / 3.14159:.1f}°)")
    
    def create_goal(self, x=3.0, y=0.0, yaw=0.0):
        """
        创建导航目标点
        
        参数：
            x (float): 目标点的 X 坐标（相对于 base_footprint，向前为正）
            y (float): 目标点的 Y 坐标（相对于 base_footprint，向左为正）
            yaw (float): 目标朝向（弧度，0 表示与初始朝向相同）
        
        返回：
            MoveBaseGoal: 包含目标位置和朝向的目标消息
        """
        goal = MoveBaseGoal()
        
        # 设置目标坐标系（使用相对坐标系）
        goal.target_pose.header.frame_id = self.relative_frame
        goal.target_pose.header.stamp = rospy.Time.now()
        
        # 设置目标位置（相对坐标）
        goal.target_pose.pose.position.x = x
        goal.target_pose.pose.position.y = y
        goal.target_pose.pose.position.z = 0.0  # 地面高度
        
        # 设置目标朝向（四元数表示）
        # 使用 tf.transformations 将欧拉角（roll, pitch, yaw）转换为四元数
        quaternion = quaternion_from_euler(0, 0, yaw)  # (roll=0, pitch=0, yaw)
        goal.target_pose.pose.orientation.x = quaternion[0]
        goal.target_pose.pose.orientation.y = quaternion[1]
        goal.target_pose.pose.orientation.z = quaternion[2]
        goal.target_pose.pose.orientation.w = quaternion[3]
        
        return goal
    
    def send_goal(self, goal):
        """
        发送目标点到 move_base，并等待执行结果
        
        参数：
            goal (MoveBaseGoal): 要发送的导航目标
        
        返回：
            bool: 导航是否成功（True 表示成功，False 表示失败）
        """
        rospy.loginfo("=" * 60)
        rospy.loginfo("正在发送导航目标点到 move_base...")
        rospy.loginfo(f"目标坐标系: {goal.target_pose.header.frame_id}")
        rospy.loginfo(f"目标位置: X={goal.target_pose.pose.position.x:.2f}m, "
                     f"Y={goal.target_pose.pose.position.y:.2f}m")
        rospy.loginfo(f"目标朝向: 四元数 ({goal.target_pose.pose.orientation.x:.3f}, "
                     f"{goal.target_pose.pose.orientation.y:.3f}, "
                     f"{goal.target_pose.pose.orientation.z:.3f}, "
                     f"{goal.target_pose.pose.orientation.w:.3f})")
        rospy.loginfo("=" * 60)
        
        # 发送目标点
        self.client.send_goal(goal)
        
        # 等待导航完成（无超时限制）
        rospy.loginfo("正在等待导航完成...")
        self.client.wait_for_result()
        
        # 获取执行结果
        state = self.client.get_state()
        
        # 状态码解释：
        # 3 = SUCCEEDED (成功)
        # 4 = ABORTED (失败)
        # 5 = REJECTED (拒绝)
        # 8 = PREEMPTED (被中断)
        
        rospy.loginfo("=" * 60)
        if state == 3:  # SUCCEEDED
            rospy.loginfo("✓ 导航成功！机器人已到达目标点。")
            return True
        elif state == 4:  # ABORTED
            rospy.logerr("✗ 导航失败！move_base 执行被中止（可能是路径规划失败或碰撞检测触发）。")
            return False
        elif state == 5:  # REJECTED
            rospy.logerr("✗ 导航拒绝！目标点无效或不可达。")
            return False
        elif state == 8:  # PREEMPTED
            rospy.logwarn("⚠ 导航被中断！新的目标点被发送或用户手动停止。")
            return False
        else:
            rospy.logerr(f"✗ 导航异常！未知的状态码: {state}")
            return False
        rospy.loginfo("=" * 60)
    
    def send_relative_goal(self, distance=3.0, lateral=0.0, yaw=0.0):
        """
        发送相对坐标系下的导航目标点
        
        参数：
            distance (float): 沿 X 轴（前进方向）的距离（米）
            lateral (float): 沿 Y 轴（侧向）的距离（米），向左为正
            yaw (float): 目标朝向（弧度）
        
        返回：
            bool: 导航是否成功
        """
        # 创建目标点
        goal = self.create_goal(x=distance, y=lateral, yaw=yaw)
        
        # 发送目标点并等待结果
        return self.send_goal(goal)
    
    def run_example(self):
        """
        运行示例：发送一个相对坐标系下的目标点（正前方 3.0 米）
        """
        rospy.loginfo("运行示例：向正前方 3.0 米处发送导航目标...")
        
        # 创建目标点：正前方 3.0 米，不改变朝向
        goal = self.create_goal(x=self.target_distance, y=self.target_lateral, yaw=self.target_yaw)
        
        # 发送目标点
        success = self.send_goal(goal)
        
        if success:
            rospy.loginfo("示例执行完成！导航成功。")
        else:
            rospy.logwarn("示例执行完成！但导航失败，请检查环境和参数配置。")
        
        return success


def main():
    """
    主函数入口
    """
    try:
        # 创建导航目标点发送器实例
        sender = NavigationGoalSender()
        
        # 运行示例
        sender.run_example()
        
        rospy.loginfo("节点执行完毕。")
    
    except rospy.ROSInterruptException:
        rospy.loginfo("节点被用户中断。")
    
    except Exception as e:
        rospy.logerr(f"发生异常: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
