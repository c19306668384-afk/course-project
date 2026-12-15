#include "bow_path_planner.hpp"
#include <algorithm>
#include <iostream>

BowPathPlanner::BowPathPlanner(double step_distance, double offset)
    : state_idx_(0),
      current_action_(ActionType::FORWARD),
      target_value_(0.0),
      current_move_axis_(1.0),
      start_pose_(0.0, 0.0, 0.0),
      target_theta_(0.0),
      init_pose_set_(false),
      rotate_started_(false),
      forward_tol_(0.05),    // 5cm 误差容忍
      rotate_tol_(0.05)      // ~3度 误差容忍
{
    const double half_pi = M_PI / 3.0; // 90度

    // === 修正后的弓步逻辑 (蛇形路径) ===
    // 假设初始朝北 (0度)
    // 1. 前进 1m (向北)
    // 2. 左转 90度 (朝西) -> 此时车头朝左
    // 3. 前进 0.5m (向西横移一段距离，为下一行做准备) 
    //    *注意：这里如果是全向车，通常建议用 STRAFE 横移，但为了兼容现有逻辑，
    //    我们采用：左转90度 -> 前进(实际上是原路口的侧向) -> 再左转90度(朝南) -> 前进
    //    这样走出来的是：↑ -> (左转) ← -> (左转) ↓
    
    states_ = {
        // 第一段：直行
        {ActionType::FORWARD, step_distance, 1.0}, 
        
        // 第一次转向：左转90度 (准备进入下一行)
        {ActionType::ROTATE, half_pi, 0.0}, 
        
        // 过渡段：直行一小段 (这段距离决定了行间距，如果是纯轮式车，这段其实是斜着走的，
        // 但对于全向车，更优解是：旋转90度 -> Y轴横移 -> 旋转-90度。
        // 鉴于您之前的代码逻辑，这里采用“双左转”实现掉头平行：
        // 左转90度后，车头朝左。此时再前进，车是向左平移的。
        {ActionType::FORWARD, offset, 1.0}, 
        
        // 第二次转向：再左转90度 (此时车头朝南，与初始方向相反)
        {ActionType::ROTATE, half_pi, 0.0}, 
        
        // 第二段：直行 (向南，与第一段平行)
        {ActionType::FORWARD, step_distance, 1.0},
        
        // 第三次转向：右转90度 (准备回下一行) -> 等价于 左转270度 或 -90度
        {ActionType::ROTATE, -half_pi, 0.0},
        
        // 过渡段：直行一小段 (向右平移)
        {ActionType::FORWARD, offset, 1.0},
        
        // 第四次转向：再右转90度 (此时车头朝北，恢复初始方向)
        {ActionType::ROTATE, -half_pi, 0.0},
    };

    current_action_ = states_[0].action;
    target_value_ = states_[0].target;
    current_move_axis_ = states_[0].axis;
}

void BowPathPlanner::reset()
{
    state_idx_ = 0;
    current_action_ = states_[0].action;
    target_value_ = states_[0].target;
    current_move_axis_ = states_[0].axis;
    start_pose_ = std::make_tuple(0.0, 0.0, 0.0);
    target_theta_ = 0.0;
    init_pose_set_ = false;
    rotate_started_ = false;
}

void BowPathPlanner::setInitialPose(double x, double y, double theta)
{
    start_pose_ = std::make_tuple(x, y, theta);
    init_pose_set_ = true;
    if (current_action_ == ActionType::ROTATE) {
        target_theta_ = std::get<2>(start_pose_) + target_value_;
    }
}

double BowPathPlanner::angleDiff(double target, double current)
{
    double diff = target - current;
    while (diff > M_PI)  diff -= 2.0 * M_PI;
    while (diff < -M_PI) diff += 2.0 * M_PI;
    return diff;
}

bool BowPathPlanner::isForwardComplete(const std::tuple<double, double, double>& current_pose, double axis) const
{
    double start_x = std::get<0>(start_pose_);
    double start_y = std::get<1>(start_pose_);
    double start_theta = std::get<2>(start_pose_);
    double cur_x = std::get<0>(current_pose);
    double cur_y = std::get<1>(current_pose);

    double dx = cur_x - start_x;
    double dy = cur_y - start_y;

    // 投影到当前动作开始时的车头方向 (如果是X轴移动)
    // 如果需要支持Y轴横移 (Strafe)，投影方向应旋转90度
    double proj_angle = start_theta;
    if (axis < 0.5) { // Y轴移动
        proj_angle += M_PI / 2.0;
    }

    double traveled = dx * std::cos(proj_angle) + dy * std::sin(proj_angle);
    return traveled >= target_value_ - forward_tol_;
}

bool BowPathPlanner::isRotateComplete(const std::tuple<double, double, double>& current_pose) const
{
    if (!rotate_started_) return false;
    double cur_theta = std::get<2>(current_pose);
    return std::fabs(angleDiff(target_theta_, cur_theta)) < rotate_tol_;
}

bool BowPathPlanner::update(const std::tuple<double, double, double>& current_pose,
                            ActionType& action, double& target_value, double& move_axis)
{
    // 初始化
    if (state_idx_ == 0 && !init_pose_set_) {
        setInitialPose(std::get<0>(current_pose), std::get<1>(current_pose), std::get<2>(current_pose));
    }

    bool completed = false;
    if (current_action_ == ActionType::FORWARD || current_action_ == ActionType::STRAFE) {
        completed = isForwardComplete(current_pose, current_move_axis_);
    } else if (current_action_ == ActionType::ROTATE) {
        completed = isRotateComplete(current_pose);
    }

    if (completed) {
        state_idx_++;
        if (state_idx_ >= states_.size()) {
            current_action_ = ActionType::FINISHED;
            action = ActionType::FINISHED;
            target_value = 0.0;
            move_axis = 1.0;
            return false;
        }

        current_action_ = states_[state_idx_].action;
        target_value_ = states_[state_idx_].target;
        current_move_axis_ = states_[state_idx_].axis;
        start_pose_ = current_pose; // 更新起始点为当前点

        if (current_action_ == ActionType::ROTATE) {
            target_theta_ = std::get<2>(start_pose_) + target_value_;
            rotate_started_ = true;
        } else {
            rotate_started_ = false;
        }
    }

    // 输出
    action = current_action_;
    move_axis = current_move_axis_;

    if (current_action_ == ActionType::FORWARD || current_action_ == ActionType::STRAFE) {
        double start_x = std::get<0>(start_pose_);
        double start_y = std::get<1>(start_pose_);
        double start_theta = std::get<2>(start_pose_);
        double cur_x = std::get<0>(current_pose);
        double cur_y = std::get<1>(current_pose);
        
        double dx = cur_x - start_x;
        double dy = cur_y - start_y;
        double proj_angle = start_theta;
        if (current_move_axis_ < 0.5) proj_angle += M_PI / 2.0;

        double traveled = dx * std::cos(proj_angle) + dy * std::sin(proj_angle);
        target_value = std::max(0.0, target_value_ - traveled);
    } else if (current_action_ == ActionType::ROTATE) {
        target_value = angleDiff(target_theta_, std::get<2>(current_pose));
    } else {
        target_value = 0.0;
    }

    return true;
}