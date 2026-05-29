#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
无限续航探险家节点 (V2.1 极简工业版)
修复：利用 move_base 内置 TF 转换彻底解决坐标系不存在/漂移问题
保留了 V2.0 的神级功能：防死锁超时保护、动态交替逃脱、严格状态管理
"""

import rospy
import actionlib
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal
from tf.transformations import quaternion_from_euler

class EndlessExplorer:
    def __init__(self):
        rospy.init_node('endless_explorer_node', anonymous=False)
        rospy.loginfo("=" * 80)
        rospy.loginfo("启动无限续航探险家 (V2.1 极简工业版)")
        rospy.loginfo("=" * 80)
        
        # 1. 连接 move_base
        self.client = actionlib.SimpleActionClient('move_base', MoveBaseAction)
        if not self.client.wait_for_server(rospy.Duration(30)):
            rospy.logerr("无法连接到 move_base 服务器！")
            raise Exception("move_base 连接失败")
        
        # 2. 探险与逃脱参数
        self.forward_distance = rospy.get_param('~forward_distance', 3.0)
        self.escape_distance = rospy.get_param('~escape_distance', 2.0)
        self.escape_angle = rospy.get_param('~escape_angle', 1.5708)
        self.failure_threshold = rospy.get_param('~failure_threshold', 3)
        self.goal_timeout = rospy.get_param('~goal_timeout', 45.0)
        
        # 【核心修正】：直接使用小车基座坐标系，move_base 会自动将此瞬间的相对位置转换为 map 绝对坐标
        self.relative_frame = "base_footprint" 
        
        # 3. 状态管理变量
        self.exploration_count = 0
        self.failure_count = 0
        self.is_escaping = False
        self.escape_direction = 1  # 1 为向左逃脱，-1 为向右逃脱 (动态交替)
        
        rospy.loginfo("✓ 探险家初始化完成，准备出发！")

    def create_relative_goal(self, forward=3.0, lateral=0.0, yaw_offset=0.0):
        """直接生成基于车身当前的相对目标点"""
        goal = MoveBaseGoal()
        goal.target_pose.header.frame_id = self.relative_frame
        goal.target_pose.header.stamp = rospy.Time.now()
        
        goal.target_pose.pose.position.x = forward
        goal.target_pose.pose.position.y = lateral
        goal.target_pose.pose.position.z = 0.0
        
        q = quaternion_from_euler(0, 0, yaw_offset)
        goal.target_pose.pose.orientation.x = q[0]
        goal.target_pose.pose.orientation.y = q[1]
        goal.target_pose.pose.orientation.z = q[2]
        goal.target_pose.pose.orientation.w = q[3]
        
        return goal

    def send_exploration_goal(self):
        """发送常规探险目标"""
        self.client.cancel_all_goals()
        rospy.sleep(0.5)
        
        self.exploration_count += 1
        rospy.loginfo(f"\n{'=' * 60}")
        rospy.loginfo(f"探险 #{self.exploration_count} - 发送正前方 {self.forward_distance} 米的目标")
        
        goal = self.create_relative_goal(forward=self.forward_distance, lateral=0.0, yaw_offset=0.0)
        self.client.send_goal(goal)

    def send_escape_goal(self):
        """发送动态交替逃脱目标"""
        self.client.cancel_all_goals()
        rospy.sleep(0.5)
        
        self.is_escaping = True
        self.escape_direction *= -1 
        direction_str = "左后方" if self.escape_direction == 1 else "右后方"
        
        rospy.logwarn(f"\n{'!' * 60}")
        rospy.logwarn(f"触发逃脱机制！尝试向【{direction_str}】倒车脱困！")
        
        goal = self.create_relative_goal(
            forward=-self.escape_distance, 
            lateral=self.escape_distance * self.escape_direction, 
            yaw_offset=self.escape_angle * self.escape_direction
        )
        self.client.send_goal(goal)

    def run(self):
        """主状态机循环"""
        try:
            self.send_exploration_goal()
            
            while not rospy.is_shutdown():
                finished_within_time = self.client.wait_for_result(rospy.Duration(self.goal_timeout))
                
                if not finished_within_time:
                    rospy.logerr(f"⌛ 导航超时 ({self.goal_timeout}s)！机器人可能卡死了。")
                    self.client.cancel_all_goals()
                    self.failure_count += 1
                    
                    if self.failure_count >= self.failure_threshold:
                        self.send_escape_goal()
                    else:
                        self.send_exploration_goal()
                else:
                    state = self.client.get_state()
                    
                    if state == 3:  # 成功到达
                        rospy.loginfo("✓ 目标达成！")
                        self.failure_count = 0 
                        self.is_escaping = False
                        self.send_exploration_goal()
                        
                    elif state == 2:  # 被抢占/手动新目标
                        rospy.logwarn(" 导航被中断/更新。")
                        self.failure_count = 0 
                        self.send_exploration_goal()
                        
                    elif state in [4, 5]:  # 失败或被拒绝
                        self.failure_count += 1
                        if self.is_escaping or self.failure_count >= self.failure_threshold:
                            self.send_escape_goal()
                        else:
                            rospy.logwarn(f" 路径规划失败 ({self.failure_count}/{self.failure_threshold})，重试中...")
                            self.send_exploration_goal()
                            
                    else:  # 其他未知状态
                        rospy.logerr(f"未知状态码: {state}")
                        rospy.sleep(1.0)
                        self.send_exploration_goal()

        except rospy.ROSInterruptException:
            pass
        finally:
            self.client.cancel_all_goals()
            rospy.loginfo("探险家已安全退出。")

if __name__ == '__main__':
    try:
        explorer = EndlessExplorer()
        explorer.run()
    except Exception as e:
        rospy.logerr(f"致命错误: {e}")
