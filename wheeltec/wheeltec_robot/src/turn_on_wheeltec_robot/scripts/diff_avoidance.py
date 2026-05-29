#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
差速驱动小车持续运动与基础避障 ROS 节点
功能：小车在雷达安全距离内持续直行，遇到障碍物时原地旋转避障
作者：Robot Development Team
日期：2026-03-20
"""

import rospy
import math
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist
from std_msgs.msg import Float32


class DifferentialAvoidance:
    """差速驱动小车避障控制类"""
    
    def __init__(self):
        """初始化节点、发布者、订阅者和参数"""
        # 初始化 ROS 节点
        rospy.init_node('diff_avoidance_node', anonymous=False)
        rospy.loginfo("正在启动差速驱动避障节点...")
        
        # 发布器：发布速度命令给底层驱动
        self.cmd_vel_pub = rospy.Publisher('/cmd_vel', Twist, queue_size=10)
        
        # 调试发布器：发布当前距离信息
        self.min_distance_pub = rospy.Publisher('/min_distance', Float32, queue_size=10)
        
        # 订阅器：订阅激光雷达扫描数据
        self.scan_sub = rospy.Subscriber('/scan', LaserScan, self.scan_callback)
        
        # 避障参数
        self.safety_distance = rospy.get_param('~safety_distance', 0.6)  # 安全距离（米）
        self.forward_speed = rospy.get_param('~forward_speed', 0.2)      # 直行速度（m/s）
        self.rotate_speed = rospy.get_param('~rotate_speed', 0.5)        # 旋转速度（rad/s）
        self.detection_angle = rospy.get_param('~detection_angle', 20)   # 前方检测角度（度）
        
        # 状态变量
        self.min_distance = float('inf')  # 当前前方最小距离
        self.is_rotating = False          # 是否正在旋转避障
        self.scan_data = None             # 最新的激光雷达数据
        self.last_update_time = rospy.get_time()
        
        # 循环频率（Hz）
        self.loop_rate = rospy.Rate(10)
        
        rospy.loginfo(f"避障节点初始化完成。安全距离={self.safety_distance}m, "
                     f"直行速度={self.forward_speed}m/s, 旋转速度={self.rotate_speed}rad/s")
    
    def scan_callback(self, msg):
        """
        激光雷达扫描数据回调函数
        处理 LaserScan 消息，提取前方左右各20度的距离数据
        """
        self.scan_data = msg
        
        # 获取雷达基本参数
        angle_min = msg.angle_min  # 最小角度（通常是 -π）
        angle_increment = msg.angle_increment  # 角度增量
        ranges = msg.ranges  # 距离数组
        
        # 计算需要检测的角度范围（正前方左右各 detection_angle 度）
        detection_angle_rad = math.radians(self.detection_angle)
        
        # 计算 0 度（正前方）对应的数组索引
        # 通常情况下：angle_min = -π，所以 0 度对应的索引约为 len(ranges) // 2
        center_idx = len(ranges) // 2
        
        # 计算左右检测范围的索引偏移量
        angle_idx_offset = int(detection_angle_rad / abs(angle_increment))
        
        # 安全边界检查
        left_idx = max(0, center_idx - angle_idx_offset)
        right_idx = min(len(ranges) - 1, center_idx + angle_idx_offset)
        
        # 提取前方左右各 20 度范围内的距离数据
        front_ranges = list(ranges[left_idx:right_idx + 1])
        
        # 过滤无效数据（0.0 表示无反射，过大的值表示超出范围）
        valid_ranges = [r for r in front_ranges if 0.1 < r < msg.range_max]
        
        # 计算最小距离
        if valid_ranges:
            self.min_distance = min(valid_ranges)
        else:
            self.min_distance = float('inf')  # 没有有效数据，认为距离很远
        
        rospy.logdebug(f"扫描数据: 有效距离数={len(valid_ranges)}, 最小距离={self.min_distance:.2f}m")
    
    def update_state(self):
        """
        更新避障状态机
        根据前方距离决定小车的运动状态
        """
        # 状态 1：安全距离内，持续直行
        if self.min_distance >= self.safety_distance:
            if self.is_rotating:
                rospy.loginfo("前方已清空，恢复直行模式")
                self.is_rotating = False
            
            # 发布直行命令
            cmd = Twist()
            cmd.linear.x = self.forward_speed
            cmd.linear.y = 0.0
            cmd.linear.z = 0.0
            cmd.angular.x = 0.0
            cmd.angular.y = 0.0
            cmd.angular.z = 0.0
            
            self.cmd_vel_pub.publish(cmd)
            rospy.loginfo(f"[直行] 前方距离: {self.min_distance:.2f}m (安全) -> 速度: {self.forward_speed}m/s")
        
        # 状态 2：障碍物在安全距离内，倒车打方向避障
        else:
            if not self.is_rotating:
                rospy.logwarn(f"[倒车避障] 检测到障碍物! 前方距离: {self.min_distance:.2f}m (危险) "
                            f"< 安全距离: {self.safety_distance}m -> 执行倒车避障")
                self.is_rotating = True
            
            # 发布倒车命令（倒车 + 打方向盘左转）
            cmd = Twist()
            cmd.linear.x = -0.2  # 倒车速度
            cmd.linear.y = 0.0
            cmd.linear.z = 0.0
            cmd.angular.x = 0.0
            cmd.angular.y = 0.0
            cmd.angular.z = self.rotate_speed  # 打方向盘（向左转）
            
            self.cmd_vel_pub.publish(cmd)
            rospy.loginfo(f"[倒车避障] 当前距离: {self.min_distance:.2f}m -> 倒车速度: -0.2m/s, 转向速度: {self.rotate_speed}rad/s")
        
        # 发布最小距离信息（用于监控和调试）
        self.min_distance_pub.publish(Float32(self.min_distance))
    
    def run(self):
        """主控制循环，10Hz 频率运行"""
        rospy.loginfo("差速避障节点开始运行，主循环频率为 10Hz")
        
        try:
            while not rospy.is_shutdown():
                # 如果还没有接收到激光雷达数据，等待
                if self.scan_data is None:
                    rospy.logwarn_once("等待激光雷达数据...")
                    self.loop_rate.sleep()
                    continue
                
                # 更新状态并发布命令
                self.update_state()
                
                # 按 10Hz 频率循环
                self.loop_rate.sleep()
        
        except rospy.ROSInterruptException:
            rospy.loginfo("节点被中断，正在停止小车...")
            # 发送停止命令
            stop_cmd = Twist()
            self.cmd_vel_pub.publish(stop_cmd)
            rospy.sleep(0.5)
            rospy.loginfo("节点已安全退出")


def main():
    """主函数入口"""
    try:
        controller = DifferentialAvoidance()
        controller.run()
    except Exception as e:
        rospy.logerr(f"发生异常: {e}")
        rospy.sleep(1)


if __name__ == '__main__':
    main()
