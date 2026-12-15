#ifndef BOT_SERIAL_H
#define BOT_SERIAL_H

// 系统标准头文件
#include <cstdint>
#include <cstring>
#include <string>
#include <cstdio>
#include <cmath>
#include <stdexcept>

// ROS2 核心
#include <rclcpp/rclcpp.hpp>
#include <rclcpp/exceptions.hpp>
#include <tf2_ros/transform_broadcaster.h>
#include "tf2_geometry_msgs/tf2_geometry_msgs.hpp"

// 消息类型
#include "geometry_msgs/msg/twist.hpp"
#include <nav_msgs/msg/odometry.hpp>

// 串口库
#include <serial/serial.h>

// 宏定义规范小写0x
#define SEND_DATA_CHECK   1          // 发送数据校验模式
#define READ_DATA_CHECK   0          // 接收数据校验模式
#define FRAME_HEADER      0x7B       // 帧头
#define FRAME_TAIL        0x7D       // 帧尾
#define RECEIVE_DATA_SIZE 24         // 下位机上行帧长度
#define SEND_DATA_SIZE    11         // ROS下行速度帧长度
#define PI                3.1415926f // 圆周率

// 里程计协方差矩阵全局常量
const double odom_pose_covariance[36] = {
    1e-3,    0,    0,   0,   0,    0,
    0, 1e-3,    0,   0,   0,    0,
    0,    0,  1e6,   0,   0,    0,
    0,    0,    0, 1e6,   0,    0,
    0,    0,    0,   0, 1e6,    0,
    0,    0,    0,   0,   0,  1e3
};

const double odom_pose_covariance2[36] = {
    1e-9,    0,    0,   0,   0,    0,
    0, 1e-3, 1e-9,   0,   0,    0,
    0,    0,  1e6,   0,   0,    0,
    0,    0,    0, 1e6,   0,    0,
    0,    0,    0,   0, 1e6,    0,
    0,    0,    0,   0,   0, 1e-9
};

const double odom_twist_covariance[36] = {
    1e-3,    0,    0,   0,   0,    0,
    0, 1e-3,    0,   0,   0,    0,
    0,    0,  1e6,   0,   0,    0,
    0,    0,    0, 1e6,   0,    0,
    0,    0,    0,   0, 1e6,    0,
    0,    0,    0,   0,   0,  1e3
};

const double odom_twist_covariance2[36] = {
    1e-9,    0,    0,   0,   0,    0,
    0, 1e-3, 1e-9,   0,   0,    0,
    0,    0,  1e6,   0,   0,    0,
    0,    0,    0, 1e6,   0,    0,
    0,    0,    0,   0, 1e6,    0,
    0,    0,    0,   0,   0, 1e-9
};

// 接收下位机串口数据包结构体，紧凑无内存对齐填充
typedef struct __attribute__((packed)) _RECEIVE_DATA_
{
    uint8_t rx[RECEIVE_DATA_SIZE];
    uint8_t Flag_Stop;
    uint8_t Frame_Header;
    float X_speed;
    float Y_speed;
    float Z_speed;
    uint8_t Frame_Tail;
} RECEIVE_DATA;

// ROS下发速度数据包结构体，紧凑对齐
typedef struct __attribute__((packed)) _SEND_DATA_
{
    uint8_t tx[SEND_DATA_SIZE];
    float X_speed;
    float Y_speed;
    float Z_speed;
    uint8_t Frame_Tail;
} SEND_DATA;

// 速度/位姿存储结构体
typedef struct Vel_Pos_Data
{
    float X;
    float Y;
    float Z;
} Vel_Pos_Data;

using std::placeholders::_1;

class turn_on_robot : public rclcpp::Node
{
public:
    turn_on_robot();
    ~turn_on_robot();
    void Control();

    // 串口对象恢复启用
    serial::Serial Stm32_Serial;

private:
    // 时间戳
    rclcpp::Time _Now, _Last_Time;
    float Sampling_Time;

    // 话题订阅&发布
    rclcpp::Subscription<geometry_msgs::msg::Twist>::SharedPtr Cmd_Vel_Sub;
    rclcpp::Publisher<nav_msgs::msg::Odometry>::SharedPtr odom_publisher;
    std::unique_ptr<tf2_ros::TransformBroadcaster> tf_broadcaster_;

    // 运动数据缓存
    Vel_Pos_Data Robot_Vel;
    Vel_Pos_Data Robot_Pos;

    // 串口收发结构体
    RECEIVE_DATA Receive_Data;
    SEND_DATA Send_Data;

    // 私有函数声明（实现全部移至cpp）
    bool Get_Sensor_Data_New();
    uint8_t Check_Sum(uint8_t Count_Number, uint8_t mode);
    void Cmd_Vel_Callback(const geometry_msgs::msg::Twist::SharedPtr twist_aux);
    void Publish_Odom();
    int16_t IMU_Trans(uint8_t Data_High, uint8_t Data_Low);
    float Odom_Trans(uint8_t Data_High, uint8_t Data_Low);
};

#endif // BOT_SERIAL_H