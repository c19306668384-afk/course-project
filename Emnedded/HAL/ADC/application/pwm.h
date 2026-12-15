#ifndef __PWM_H
#define __PWM_H

# include "main.h"

// 宏定义（可根据实际硬件调整）
#define ADC_CHANNEL_LEFT  ADC_Channel_0   // 左光敏电阻 → PA0（ADC1_CH0）
#define ADC_CHANNEL_RIGHT ADC_Channel_1   // 右光敏电阻 → PA1（ADC1_CH1）
#define PWM_TIMER         TIM1            // 舵机PWM定时器
#define PWM_CHANNEL       TIM_Channel_1   // 舵机PWM通道（PA8）
#define PWM_VALUE_LEFT    1000            // 舵机左转（1ms脉宽，0°）
#define PWM_VALUE_MID     1500            // 舵机中间（1.5ms脉宽，90°）
#define PWM_VALUE_RIGHT   2000            // 舵机右转（2ms脉宽，180°）
#define LIGHT_THRESHOLD   50              // 光强差异阈值（避免微小波动导致抖动）

// 全局变量：存储ADC双通道采集值
uint16_t ADC_Value[2] = {0};  // ADC_Value[0] = 左光敏，ADC_Value[1] = 右光敏

// 函数声明
void GPIO_Configuration(void);    // GPIO初始化（ADC通道+PWM输出）
void ADC_Configuration(void);     // ADC双通道采集配置
void TIM_PWM_Configuration(void); // 舵机PWM定时器配置
void ADC_Read(void);              // 读取ADC双通道数值
void Servo_Control(void);         // 根据光强控制舵机转向

#endif