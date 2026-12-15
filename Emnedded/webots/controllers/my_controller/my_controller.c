#include <webots/robot.h>
#include <webots/motor.h>
#include <webots/position_sensor.h>
#include <stdio.h>
#include <math.h>
#include <stdint.h>

// --- 常量定义 (保持与 STM32 一致) ---
#define TIME_STEP 32
#define PI 3.1415926535f
#define MOTOR_COUNT 3

// 遥控器开关模拟值
#define SW_UP    240
#define SW_MID   1024
#define SW_DOWN  1807

// 运控参数 (仿真中 Kp 可以适当调高)
#define MIT_KP_ACTIVE 20.0f
#define MIT_KD_ACTIVE 1.0f
#define MIT_KP_SAFE   0.0f
#define MIT_KD_SAFE   0.5f

// 速度系数
#define ACTION_SPEED_FACTOR 0.02f  // 对应 STM32 的进度增量
#define HOMING_SPEED_FACTOR 0.002f

// 电机限位 (根据你的 PROTO 定义)
const float MOTOR_MIN[] = {-3.14f, 0.00f, -1.04f};
const float MOTOR_MAX[] = { 3.14f, 3.14f,  1.04f};

// --- 自动动作关键帧 (Keyframes) ---
static const float keyframes[][3] = {
    {0.0f,  0.2f,   0.0f},  // 初始位
    {0.0f,  0.5f,   0.8f},  // 抬头
    {0.8f,  0.5f,   0.8f},  // 左转
    {-0.8f, 0.5f,   0.8f}, 
    {0.8f,  0.5f,   0.8f},  // 左转
    {-0.8f, 0.5f,   0.8f},// 右转
    {0.0f,  0.2f,   0.0f},
    {0.0f,  0.0f,   0.0f}   // 回正
};
#define TOTAL_STEPS (sizeof(keyframes) / sizeof(keyframes[0]))

// --- 全局变量 ---
WbDeviceTag motors[MOTOR_COUNT + 1];
WbDeviceTag sensors[MOTOR_COUNT + 1];

typedef enum { SYS_HOMING = 0, SYS_READY } SysStatus_t;
SysStatus_t sys_status = SYS_HOMING;

uint8_t is_initialized = 0;
float auto_progress = 0.0f;
int auto_step = 0;
float auto_start_angles[3] = {0};
float homing_start_angles[3] = {0};

// 模拟遥控器状态 (你可以手动修改此处的值进行调试)
struct {
    int16_t SWA; // 默认 SW_DOWN (激活)
    int16_t SWB; // 默认 SW_MID (自动模式)
} joy = {SW_DOWN, SW_MID}; 

// --- 核心算法 ---

// S型平滑插值
float smooth_interp(float start, float end, float t) {
    if (t <= 0) return start;
    if (t >= 1) return end;
    float factor = (1.0f - cosf(t * PI)) / 2.0f;
    return start + (end - start) * factor;
}

// 模拟发送 MIT 指令
void set_motor_mit(int id, float pos, float kp, float kd) {
    // Webots 的物理引擎由 Position 控制模拟 MIT 轨迹跟随
    // 如果没有 Physics 模块，直接设置位置即可
    if (id >= 1 && id <= MOTOR_COUNT) {
        wb_motor_set_position(motors[id], pos);
    }
}

// --- 状态机主逻辑 ---

void state_machine_update(void) {
    // 获取当前电机反馈 (模拟 mi_motor[i].Angle)
    float current_angles[3];
    for (int i = 0; i < 3; i++) {
        current_angles[i] = (float)wb_position_sensor_get_value(sensors[i + 1]);
    }

    // 1. 自动归位逻辑 (上电强制执行一次)
    if (sys_status == SYS_HOMING) {
        if (!is_initialized) {
            for (int i = 0; i < 3; i++) homing_start_angles[i] = current_angles[i];
            auto_progress = 0.0f;
            is_initialized = 1;
            printf("System Homing Started...\n");
        }

        auto_progress += HOMING_SPEED_FACTOR;
        if (auto_progress <= 1.0f) {
            for (int i = 1; i <= 3; i++) {
                float target = smooth_interp(homing_start_angles[i-1], 0.0f, auto_progress);
                set_motor_mit(i, target, MIT_KP_ACTIVE, MIT_KD_ACTIVE);
            }
        } else {
            sys_status = SYS_READY;
            is_initialized = 0;
            printf("Homing Complete. System Ready.\n");
        }
        return;
    }

    // 2. 安全模式 (SWA 控制)
    if (joy.SWA != SW_DOWN) {
        for (int i = 1; i <= 3; i++) {
            set_motor_mit(i, current_angles[i-1], MIT_KP_SAFE, MIT_KD_SAFE);
        }
        is_initialized = 0;
        auto_step = 0;
        auto_progress = 0;
        return;
    }

    // 3. 自动模式 (SWB == SW_MID)
    if (joy.SWB == SW_MID) {
        if (!is_initialized) {
            for (int i = 0; i < 3; i++) auto_start_angles[i] = current_angles[i];
            auto_step = 0;
            auto_progress = 0;
            is_initialized = 1;
            printf("Auto Sequence Started...\n");
        }

        if (auto_step < TOTAL_STEPS) {
            for (int i = 1; i <= 3; i++) {
                float target = smooth_interp(auto_start_angles[i-1], keyframes[auto_step][i-1], auto_progress);
                set_motor_mit(i, target, MIT_KP_ACTIVE, MIT_KD_ACTIVE);
            }

            auto_progress += ACTION_SPEED_FACTOR;
            if (auto_progress >= 1.0f) {
                auto_progress = 0;
                for (int i = 0; i < 3; i++) auto_start_angles[i] = keyframes[auto_step][i];
                auto_step++;
                printf("Moving to Step %d\n", auto_step);
            }
        } else {
            // 保持在最后一帧
            for (int i = 1; i <= 3; i++) {
                set_motor_mit(i, keyframes[TOTAL_STEPS - 1][i-1], MIT_KP_ACTIVE, MIT_KD_ACTIVE);
            }
        }
    }
}

int main(int argc, char **argv) {
    wb_robot_init();

    // 初始化电机和传感器
    char m_name[] = "motor1";
    char s_name[] = "motor1_sensor";
    for (int i = 1; i <= MOTOR_COUNT; i++) {
        m_name[5] = '0' + i;
        s_name[5] = '0' + i;
        motors[i] = wb_robot_get_device(m_name);
        sensors[i] = wb_robot_get_device(s_name);
        wb_position_sensor_enable(sensors[i], TIME_STEP);
    }

    // 主循环
    while (wb_robot_step(TIME_STEP) != -1) {
        state_machine_update();
    }

    wb_robot_cleanup();
    return 0;
}