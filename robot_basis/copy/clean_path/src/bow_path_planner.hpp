#ifndef BOW_PATH_PLANNER_HPP
#define BOW_PATH_PLANNER_HPP

#include <cmath>
#include <vector>
#include <tuple>

enum class ActionType {
    FORWARD,   // 沿当前车头方向前进 (X轴)
    STRAFE,    // 沿车身侧面平移 (Y轴，全向车专用，若不需要可忽略)
    ROTATE,    // 原地旋转
    FINISHED   // 循环结束
};

class BowPathPlanner {
public:
    /**
     * @param step_distance 主行进长度（米），默认1.0
     * @param offset        横向偏移距离（米），默认0.5 (根据实际行距调整)
     */
    BowPathPlanner(double step_distance = 1.0, double offset = 0.5);

    void setInitialPose(double x, double y, double theta);
    
    /**
     * @param current_pose 当前位姿 (x, y, yaw)
     * @param action       输出：动作类型
     * @param target_value 输出：剩余距离或角度
     * @param move_axis    输出：移动轴向 (1.0=X轴, 0.0=Y轴)，用于全向车控制
     * @return true=进行中，false=本轮结束
     */
    bool update(const std::tuple<double, double, double>& current_pose,
                ActionType& action, double& target_value, double& move_axis);

    void reset();

private:
    struct State {
        ActionType action;
        double target;   // 目标距离或相对角度
        double axis;     // 1.0表示X轴前进，0.0表示Y轴横移
    };

    std::vector<State> states_;
    size_t state_idx_;
    ActionType current_action_;
    double target_value_;
    double current_move_axis_; // 当前动作的移动轴向

    std::tuple<double, double, double> start_pose_;
    double target_theta_;      // 旋转目标绝对角度
    bool init_pose_set_;
    bool rotate_started_;
    
    double forward_tol_;
    double rotate_tol_;

    bool isForwardComplete(const std::tuple<double, double, double>& current_pose, double axis) const;
    bool isRotateComplete(const std::tuple<double, double, double>& current_pose) const;
    static double angleDiff(double target, double current);
};

#endif // BOW_PATH_PLANNER_HPP