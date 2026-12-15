#include "rclcpp/rclcpp.hpp"
#include "geometry_msgs/msg/twist.hpp"
#include "nav_msgs/msg/odometry.hpp"
#include "tf2_geometry_msgs/tf2_geometry_msgs.hpp"
#include <tf2/LinearMath/Quaternion.h>
#include <tf2/LinearMath/Matrix3x3.h>
#include "bow_path_planner.hpp" // 确保包含头文件

using namespace std::chrono_literals;

class CleanBowNode : public rclcpp::Node
{
public:
    CleanBowNode() : Node("bow_clean_node"), planner_(1.0, 0.2) // 行距设为0.5米
    {
        twist_pub_ = this->create_publisher<geometry_msgs::msg::Twist>("/cmd_vel", 10);
        odom_sub_ = this->create_subscription<nav_msgs::msg::Odometry>(
            "odom", 10, std::bind(&CleanBowNode::odom_cb, this, std::placeholders::_1));
        
        // 控制频率 20Hz (50ms)
        timer_ = this->create_wall_timer(50ms, std::bind(&CleanBowNode::control_loop, this));

        linear_speed_ = 0.3;   // 线速度 m/s
        angular_speed_ = 0.5;  // 角速度 rad/s
        fresh_odom_ = false;
        last_odom_time_ = this->now();
        
        RCLCPP_INFO(this->get_logger(), "弓字清扫节点启动 (已修复逻辑)");
    }

private:
    rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr twist_pub_;
    rclcpp::Subscription<nav_msgs::msg::Odometry>::SharedPtr odom_sub_;
    rclcpp::TimerBase::SharedPtr timer_;

    BowPathPlanner planner_;
    double linear_speed_;
    double angular_speed_;
    std::tuple<double, double, double> current_pose_;
    bool fresh_odom_;
    rclcpp::Time last_odom_time_;
    double current_angular_vel_ = 0.0;

    void odom_cb(const nav_msgs::msg::Odometry::SharedPtr msg)
    {
        double x = msg->pose.pose.position.x;
        double y = msg->pose.pose.position.y;
        
        tf2::Quaternion q(
            msg->pose.pose.orientation.x,
            msg->pose.pose.orientation.y,
            msg->pose.pose.orientation.z,
            msg->pose.pose.orientation.w
        );
        
        double roll, pitch, yaw;
        tf2::Matrix3x3(q).getRPY(roll, pitch, yaw);
        
        current_pose_ = std::make_tuple(x, y, yaw);
        
        // 建议：同时缓存角速度，用于上面的看门狗检测
        current_angular_vel_ = msg->twist.twist.angular.z; 
        
        fresh_odom_ = true;
        last_odom_time_ = this->now();
    }

    void control_loop()
    {
        // 1. 安全保护：里程计丢失检测
        if ((this->now() - last_odom_time_).seconds() > 0.5) {
            publish_stop();
            if(fresh_odom_) {
                RCLCPP_WARN(this->get_logger(), "里程计数据丢失，紧急停车！");
                fresh_odom_ = false; 
            }
            return;
        }

        if (!fresh_odom_) return;

        ActionType act;
        double remain_val;
        double move_axis; 
        planner_.update(current_pose_, act, remain_val, move_axis);

        geometry_msgs::msg::Twist cmd{};
        bool should_move = false;

        if (act == ActionType::FORWARD || act == ActionType::STRAFE) {
            // 直线/横移模式：严格禁止旋转
            cmd.angular.z = 0.0;
            if (move_axis > 0.5) {
                cmd.linear.x = linear_speed_;
                cmd.linear.y = 0.0;
            } else {
                cmd.linear.x = 0.0;
                cmd.linear.y = linear_speed_;
            }
            should_move = true;
        }
        else if (act == ActionType::ROTATE) {
            // 2. 原地旋转模式优化：
            // 关键点：必须严格清零线速度，防止全向轮运动学解算时产生分力干扰
            cmd.linear.x = 0.0;
            cmd.linear.y = 0.0;
            
            // 死区处理：防止在目标点附近抖动
            double abs_remain = std::abs(remain_val);
            if (abs_remain < 0.05) { // 阈值设为0.05rad (~3度)
                cmd.angular.z = 0.0;
            } else {
                // 方向控制
                cmd.angular.z = (remain_val > 0) ? angular_speed_ : -angular_speed_;
                
                // 3. 减速缓冲：接近目标时降低速度，提高停止精度
                // 当剩余角度小于30度(0.52rad)时开始减速
                if (abs_remain < 0.52) {
                    double ratio = abs_remain / 0.52; // 0~1的比例
                    // 限制最小速度，防止停转
                    if (ratio < 0.2) ratio = 0.2; 
                    cmd.angular.z *= ratio;
                }
                should_move = true;
            }
        }
        else if (act == ActionType::FINISHED) {
            publish_stop();
            RCLCPP_INFO(this->get_logger(), "单轮弓步完成，重置规划器...");
            planner_.reset();
            return;
        }

        // 4. 增加旋转看门狗（可选）
        // 如果发了旋转指令但角速度反馈长期为0，可能是底层解算问题或打滑
        static int rotate_stuck_count = 0;
        if (should_move && act == ActionType::ROTATE && std::abs(cmd.angular.z) > 0.1) {
            // 假设您在odom_cb中记录了 current_angular_vel_
            if (std::abs(current_angular_vel_) < 0.05) {
                rotate_stuck_count++;
                if (rotate_stuck_count > 20) { // 约0.2秒无响应
                    RCLCPP_WARN_THROTTLE(this->get_logger(), *this->get_clock(), 1000, 
                                        "旋转指令已下发但角速度反馈过低，检查是否打滑或运动学参数错误。");
                }
            } else {
                rotate_stuck_count = 0;
            }
        }

        twist_pub_->publish(cmd);
    }

    void publish_stop() {
        geometry_msgs::msg::Twist stop_cmd{};
        twist_pub_->publish(stop_cmd);
    }
};

int main(int argc, char** argv)
{
    rclcpp::init(argc, argv);
    auto node = std::make_shared<CleanBowNode>();
    rclcpp::spin(node);
    rclcpp::shutdown();
    return 0;
}