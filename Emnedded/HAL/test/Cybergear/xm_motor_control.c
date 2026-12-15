#include "xm_motor_control.h"

/* 引用外部变量 */
extern MI_Motor mi_motor[4];          
extern CAN_TxHeaderTypeDef txMsg;     
extern uint32_t send_mail_box;        
extern CAN_HandleTypeDef hcan1;       

// 定义全局目标数组
MIT_Target_t motor_targets[4];
float target_position_ref[4] = {0.0f};

/* ================== 核心控制函数 ================== */

/**
  * @brief  电机系统初始化 (解决上电乱转的核心逻辑)
  * @note   必须在 main 函数初始化部分调用
  */
void xm_motor_init(void)
{ 
    uint8_t motor_ids[3] = {0x01, 0x02, 0x03};

    for(int i = 0; i < 3; i++)
    {
        uint8_t can_id = motor_ids[i];

        init_cybergear(&mi_motor[can_id], can_id, Motion_mode);
        HAL_Delay(50);
		
		motor_targets[can_id].position = 0.0f;
        motor_targets[can_id].velocity = 0.0f;
        motor_targets[can_id].kp       = 0.0f; // 关键：刚度为0
        motor_targets[can_id].kd       = 0.0f; // 关键：阻尼为0
        motor_targets[can_id].torque   = 0.0f;
    }
}

/**
  * @brief  控制循环发送函数
  * @note   请在 main 循环中调用，负责将 target_position_ref 发送给电机
  */
void ctrl_send_loop(void)
{
    for(int id = 1; id <= 3; id++)
    {
        // 调用库里的 motor_controlmode 函数发送 5 个参数
        motor_controlmode(
            &mi_motor[id], 
            motor_targets[id].torque,
            motor_targets[id].position,
            motor_targets[id].velocity,
            motor_targets[id].kp,
            motor_targets[id].kd
        );
        
        // 必须有微小延时，防止CAN邮箱塞满导致丢包
        // 运控模式数据量大，延时不能太长，也不能太短
        for(int k=0; k<1500; k++) { __NOP(); } 
    }
}

void set_motor_mit(uint8_t id, float pos, float vel, float kp, float kd, float torq)
{
    if(id >= 1 && id <= 3) {
        motor_targets[id].position = pos;
        motor_targets[id].velocity = vel;
        motor_targets[id].kp       = kp;
        motor_targets[id].kd       = kd;
        motor_targets[id].torque   = torq;
    }
}

void set_motor_pos(uint8_t id, float pos)
{
    if(id >= 1 && id <= 3) {
        target_position_ref[id] = pos;
    }
}

void ctrl_enable_all(void) {
    for(int id=1; id<=3; id++) { start_cybergear(&mi_motor[id]); HAL_Delay(2); }
}

void ctrl_disable_all(void) {
    for(int id=1; id<=3; id++) { stop_cybergear(&mi_motor[id], 1); HAL_Delay(2); }
}

