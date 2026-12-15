/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.h
  * @brief          : Header for main.c file.
  *                   This file contains the common defines of the application.
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2025 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */

/* Define to prevent recursive inclusion -------------------------------------*/
#ifndef __MAIN_H
#define __MAIN_H

#ifdef __cplusplus
extern "C" {
#endif

/* Includes ------------------------------------------------------------------*/
#include "stm32f4xx_hal.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */

/* USER CODE END Includes */

/* Exported types ------------------------------------------------------------*/
/* USER CODE BEGIN ET */

/* USER CODE END ET */

/* Exported constants --------------------------------------------------------*/
/* USER CODE BEGIN EC */

/* USER CODE END EC */

/* Exported macro ------------------------------------------------------------*/
/* USER CODE BEGIN EM */

/* USER CODE END EM */

/* Exported functions prototypes ---------------------------------------------*/
void Error_Handler(void);

/* USER CODE BEGIN EFP */
void ADC_Read_Data(void);                     // 读取ADC双通道数据
void Servo_Control_By_Light(void);            // 光强对比→舵机控制
/* USER CODE END EFP */

/* Private defines -----------------------------------------------------------*/

/* USER CODE BEGIN Private defines */
#define ADC_CHANNEL_LEFT    ADC_CHANNEL_0    // 左光敏 → PA0（ADC1_CH0）
#define ADC_CHANNEL_RIGHT   ADC_CHANNEL_1    // 右光敏 → PA1（ADC1_CH1）
#define PWM_TIMER           TIM1             // 舵机PWM定时器（高级定时器）
#define PWM_CHANNEL         TIM_CHANNEL_1    // 舵机PWM通道（TIM1_CH1）
#define PWM_VALUE_LEFT      500             // 舵机左转（1ms脉宽，0°）
#define PWM_VALUE_MID       1500             // 舵机中间（1.5ms脉宽，90°）
#define PWM_VALUE_RIGHT     2500             // 舵机右转（2ms脉宽，180°）
#define LIGHT_THRESHOLD     50               // 光强差异阈值（防抖动）
#define ADC_BUFFER_SIZE     2                // ADC双通道缓冲区大小
/* USER CODE END Private defines */

#ifdef __cplusplus
}
#endif

#endif /* __MAIN_H */
