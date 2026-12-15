#ifndef __XM_MOTOR_CONTROL_H
#define __XM_MOTOR_CONTROL_H

#include "main.h"
#include "cybergear.h" 
#include "can.h" 
#include <string.h> // 用于 memcpy


/* ================== 寄存器地址定义 (CyberGear手册) ================== */
#define REG_RUN_MODE   0x7005  // 运行模式
#define REG_LOC_REF    0x7016  // 目标位置
#define REG_LIMIT_SPD  0x7017  // 最大速度限制
#define REG_LIMIT_CUR  0x7018  // 最大电流限制
#define REG_LOC_KP     0x701E  // 位置模式刚度

// 定义运控模式的目标参数结构体
typedef struct {
    float position;  // 目标位置 (rad)
    float velocity;  // 目标速度 (rad/s)
    float kp;        // 刚度系数 (0~500)
    float kd;        // 阻尼系数 (0~5)
    float torque;    // 前馈力矩 (N.m)
} MIT_Target_t;


extern float target_position_ref[4]; 

/* ================== 外部变量引用 ================== */
extern MI_Motor mi_motor[4];          // 定义在 cybergear.c
extern CAN_TxHeaderTypeDef txMsg;     // 定义在 cybergear.c
extern uint32_t send_mail_box;        // 定义在 cybergear.c
extern CAN_HandleTypeDef hcan1;       // 定义在 can.c

void xm_motor_init(void);
void ctrl_enable_all(void);
void ctrl_disable_all(void);
void ctrl_send_loop(void);

void set_motor_pos(uint8_t id, float pos);
void set_motor_mit(uint8_t id, float pos, float vel, float kp, float kd, float torq);

#endif /* __XM_MOTOR_CONTROL_H */
