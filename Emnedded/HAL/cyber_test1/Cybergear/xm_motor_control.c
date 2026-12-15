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
		
		set_zeropos_cybergear(&mi_motor[can_id]); 
        HAL_Delay(200);
		start_cybergear(&mi_motor[can_id]);
        HAL_Delay(50);
		
//        motor_targets[can_id].position = 0.0f;
//        motor_targets[can_id].velocity = 0.0f;
//        motor_targets[can_id].kp       = 0.0f; 
//        motor_targets[can_id].kd       = 0.0f; 
//        motor_targets[can_id].torque   = 0.0f;
    }
}

/**
  * @brief  控制循环发送函数
  * @note   请在 main 循环中调用，负责将 target_position_ref 发送给电机
  */
void ctrl_send_loop(void)
{	
	static uint8_t motor_idx = 1;
  
    motor_controlmode(
        &mi_motor[motor_idx], 
        motor_targets[motor_idx].torque,
        motor_targets[motor_idx].position,
        motor_targets[motor_idx].velocity,
        motor_targets[motor_idx].kp,
        motor_targets[motor_idx].kd
    );

    motor_idx++;
    if(motor_idx > 3) motor_idx = 1;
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

