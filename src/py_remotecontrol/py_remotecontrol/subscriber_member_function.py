# Copyright 2016 Open Source Robotics Foundation, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import rclpy
from rclpy.node import Node

import struct

from unitree_hg.msg import LowState
from std_msgs.msg import Bool

class unitreeRemoteController:
    def __init__(self):
        # key
        self.Lx = 0           
        self.Rx = 0            
        self.Ry = 0            
        self.Ly = 0

        # button
        self.L1 = 0
        self.L2 = 0
        self.R1 = 0
        self.R2 = 0
        self.A = 0
        self.B = 0
        self.X = 0
        self.Y = 0
        self.Up = 0
        self.Down = 0
        self.Left = 0
        self.Right = 0
        self.Select = 0
        self.F1 = 0
        self.F3 = 0
        self.Start = 0
       
    def parse_button(self,data1,data2):
        self.R1 = (data1 >> 0) & 1
        self.L1 = (data1 >> 1) & 1
        self.Start = (data1 >> 2) & 1
        self.Select = (data1 >> 3) & 1
        self.R2 = (data1 >> 4) & 1
        self.L2 = (data1 >> 5) & 1
        self.F1 = (data1 >> 6) & 1
        self.F3 = (data1 >> 7) & 1
        self.A = (data2 >> 0) & 1
        self.B = (data2 >> 1) & 1
        self.X = (data2 >> 2) & 1
        self.Y = (data2 >> 3) & 1
        self.Up = (data2 >> 4) & 1
        self.Right = (data2 >> 5) & 1
        self.Down = (data2 >> 6) & 1
        self.Left = (data2 >> 7) & 1

    def parse_key(self,data):
        lx_offset = 4
        self.Lx = struct.unpack('<f', data[lx_offset:lx_offset + 4])[0]
        rx_offset = 8
        self.Rx = struct.unpack('<f', data[rx_offset:rx_offset + 4])[0]
        ry_offset = 12
        self.Ry = struct.unpack('<f', data[ry_offset:ry_offset + 4])[0]
        L2_offset = 16
        L2 = struct.unpack('<f', data[L2_offset:L2_offset + 4])[0] # Placeholder，unused
        ly_offset = 20
        self.Ly = struct.unpack('<f', data[ly_offset:ly_offset + 4])[0]

    def parse(self,remoteData):
        self.parse_key(remoteData)
        self.parse_button(remoteData[2],remoteData[3])

        res_map = {}

        res_map["Lx"] = self.Lx
        res_map["Rx"] = self.Rx
        res_map["Ly"] = self.Ly
        res_map["Ry"] = self.Ry 
        res_map["L1"] = self.L1
        res_map["L2"] = self.L2
        res_map["R1"] = self.R1
        res_map["R2"] = self.R2
        
        res_map["A"] = self.A
        res_map["B"] = self.B
        res_map["X"] = self.X
        res_map["Y"] = self.Y
        res_map["Up"] = self.Up
        res_map["Down"] = self.Down
        res_map["Left"] = self.Left
        res_map["Right"] = self.Right
        res_map["Select"] = self.Select
        res_map["F1"] = self.F1
        res_map["F3"] = self.F3
        res_map["Start"] = self.Start

        return res_map

class MinimalSubscriber(Node):

    def __init__(self):
        super().__init__('minimal_subscriber')
        self.subscription = self.create_subscription(
            LowState,
            '/lf/lowstate',
            self.listener_callback,
            10)
        self.subscription  # prevent unused variable warning
        self.unitreeRemoteController = unitreeRemoteController()
        self.res_map = {}
        self.get_logger().info('Initialized')

        self.left_hand_flag = False
        self.right_hand_flag = False

        self.left_hand_pub = self.create_publisher(
            Bool,
            '/dex3/left/command',
            10
        )

        self.right_hand_pub = self.create_publisher(
            Bool,
            '/dex3/right/command',
            10
        )

    def listener_callback(self, msg):
        res_map = self.unitreeRemoteController.parse(msg.wireless_remote)

        diff_map = {
            k: {"prev": self.res_map[k], "curr": v}
            for k, v in res_map.items()
            if k in self.res_map and self.res_map[k] != v
            }

        self.res_map = res_map

        if diff_map:
            if "Select" in diff_map.keys():
              if diff_map["Select"]["curr"] == 1 and "Left" in diff_map.keys() and diff_map["Left"]["curr"] == 1:
                  self.left_hand_flag = not self.left_hand_flag

                  left_hand_msg = Bool()
                  left_hand_msg.data = self.left_hand_flag
                  self.left_hand_pub.publish(left_hand_msg)

                  self.get_logger().info('Left hand flag: "%s"' % self.left_hand_flag)

              elif diff_map["Select"]["curr"] == 1 and "Right" in diff_map.keys() and diff_map["Right"]["curr"] == 1:
                  self.right_hand_flag = not self.right_hand_flag

                  right_hand_msg = Bool()
                  right_hand_msg.data = self.right_hand_flag
                  self.right_hand_pub.publish(right_hand_msg)

                  self.get_logger().info('Right hand flag: "%s"' % self.right_hand_flag)

            self.get_logger().info('I heard: "%s"' % diff_map)


def main(args=None):
    rclpy.init(args=args)

    minimal_subscriber = MinimalSubscriber()

    rclpy.spin(minimal_subscriber)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    minimal_subscriber.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
