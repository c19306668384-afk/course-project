#ifndef __REMOTEZ_CONTROL_H
#define __REMOTEZ_CONTROL_H

#include "main.h"
#include "usart.h"
#include <math.h> // 【必须包含】用于 cos 函数
#include <string.h>

#define PI 3.1415926f

#define SBUS_RX_BUF_NUM 50u
#define RC_FRAME_LENGTH 25u
#define RC_CH_VALUE_OFFSET      ((uint16_t)1024)//遥控器通道值偏移量

// === 电机映射范围定义 ===
#define MOTOR1_POS_MIN (-3.14f)
#define MOTOR1_POS_MAX (3.14f)

#define MOTOR2_POS_MIN (0.0f)
#define MOTOR2_POS_MAX (3.14f)

#define MOTOR3_POS_MIN (-1.05f)
#define MOTOR3_POS_MAX (1.05f)

// 遥控器输入范围 (根据 sbus_to_rc 函数的转换结果)
#define RC_INPUT_MIN (-784.0f)
#define RC_INPUT_MAX (784.0f)

#define WORK_MAX_CURRENT  10.0f  // 正常工作电流
#define WORK_MAX_SPEED    5.0f  // 正常工作速度
#define WORK_KP           2.0f   // 正常刚度

// 定义运控模式下的参数
#define MIT_KP_ACTIVE   10.0f   // 激活时的刚度
#define MIT_KD_ACTIVE   1.0f   // 激活时的阻尼 (防止震荡)
#define MIT_KP_SAFE     5.0f   // 安全时的刚度 (软)
#define MIT_KD_SAFE     1.0f   // 安全时的阻尼

#define ACTION_SPEED_FACTOR 0.002f // 动作速度系数 (越小越慢，越流畅)
#define PI 3.1415926f
#define TOTAL_STEPS (sizeof(keyframes) / sizeof(keyframes[0]))
	
typedef struct{
	struct
	{
		int16_t ch[4];
	} rc;

	struct
	{
		/* STICK VALUE */
		int16_t SWA;
		int16_t SWB;
		int16_t SWC;
		int16_t SWD;
	} joy;

	struct
	{
		/* VAR VALUE */
		int16_t a;
		int16_t b;
	} var;

	struct
	{
		/* KEY VALUE */
		uint16_t a;
		uint16_t b;
	} key;
}rc_remote;
	
extern UART_HandleTypeDef huart3;
extern DMA_HandleTypeDef hdma_usart3_rx;	
void state_machine_update(void);
void remote_init();
void sbus_to_rc(volatile const uint8_t *sbus_buf, rc_remote *remote);
#endif
