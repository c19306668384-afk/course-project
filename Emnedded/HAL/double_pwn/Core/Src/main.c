/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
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
/* Includes ------------------------------------------------------------------*/
#include "main.h"
#include "tim.h"
#include "usart.h"
#include "gpio.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include <string.h>
#include <stdio.h>
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
#define PWM_FREQUENCY  100    // PWM输出频率（单位：Hz）
#define PWM_DUTY_CYCLE  50     // PWM输出占空比（单位：%），默认50%
/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/

/* USER CODE BEGIN PV */

/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
/* USER CODE BEGIN PFP */

/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */
int fputc(int ch,FILE *f)
{		
		HAL_UART_Transmit(&huart2,(uint8_t *)&ch,1,1000);
 
		return ch;
}


volatile uint8_t  capture_flag = 0;    
volatile uint32_t capture_cnt = 0;     
volatile uint32_t cap_val1 = 0;        
volatile uint32_t cap_val2 = 0;        
volatile uint32_t cap_val3 = 0;        
volatile uint32_t period_cnt = 0;      
volatile uint32_t high_cnt = 0;        
volatile float    frequency = 0.0f;    
volatile float    duty_cycle = 0.0f;   


#define TIMER_MAX_VALUE 0xFFFF  // 16位定时器


void Calculate_Freq_Duty(void)
{
    // 处理周期计数溢出
    if (cap_val3 >= cap_val1) 
	{
        period_cnt = cap_val3 - cap_val1;
    } 
	else 
	{
        period_cnt = (TIMER_MAX_VALUE - cap_val1) + cap_val3 + 1;
    }
    
    // 处理高电平计数溢出
    if (cap_val2 >= cap_val1) 
	{
        high_cnt = cap_val2 - cap_val1;
    } 
	else 
	{
        high_cnt = (TIMER_MAX_VALUE - cap_val1) + cap_val2 + 1;
    }
    
    // 频率 = 计数时钟频率 / 周期计数值（根据实际时钟频率调整）
    if (period_cnt > 0 && period_cnt < TIMER_MAX_VALUE) 
	{
        frequency = 1000000.0f / period_cnt;  
        
        // 占空比 = 高电平计数值 / 周期计数值 × 100%
        if (high_cnt <= period_cnt) 
		{
            duty_cycle = (float)high_cnt / period_cnt * 100.0f;
        } 
		else 
		{
            duty_cycle = 0.0f;
        }
        
        // 限制占空比在合理范围内
        if (duty_cycle < 0.0f) duty_cycle = 0.0f;
        if (duty_cycle > 100.0f) duty_cycle = 100.0f;
    } 
	else 
	{
        frequency = 0.0f;
        duty_cycle = 0.0f;
    }
}


/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{

  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_TIM1_Init();
  MX_USART2_UART_Init();
  MX_TIM3_Init();
  /* USER CODE BEGIN 2 */
	HAL_TIM_IC_Start_IT(&htim1, TIM_CHANNEL_1);
	HAL_TIM_PWM_Start(&htim3, TIM_CHANNEL_1);
  
	// 计算PWM参数
	uint32_t arr = __HAL_TIM_GET_AUTORELOAD(&htim3);  // 获取自动重装载值
	uint32_t pulse = (PWM_DUTY_CYCLE * arr) / 100;    // 计算比较值
	__HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_1, pulse);
	
	printf("频率和占空比测量系统启动...\r\n");
	printf("PWM输出: %d Hz, %.1f%% 占空比\r\n", PWM_FREQUENCY, (float)PWM_DUTY_CYCLE);
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    if (capture_flag)
    {
        if (frequency > 10.0f && frequency < 10000000.0f && duty_cycle >= 0.0f && duty_cycle <= 100.0f) 
		{
            printf("频率：%.2f Hz | 占空比：%.1f%%\r\n", frequency, duty_cycle);
        } 
		else 
		{
            printf("测量值超出范围，重新测量...\r\n");
        }
        capture_flag = 0;
    }
    HAL_Delay(200);
	

    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
  }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Configure the main internal regulator output voltage
  */
  __HAL_RCC_PWR_CLK_ENABLE();
  __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE1);

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
  RCC_OscInitStruct.HSEState = RCC_HSE_ON;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
  RCC_OscInitStruct.PLL.PLLM = 12;
  RCC_OscInitStruct.PLL.PLLN = 96;
  RCC_OscInitStruct.PLL.PLLP = RCC_PLLP_DIV2;
  RCC_OscInitStruct.PLL.PLLQ = 4;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV2;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_3) != HAL_OK)
  {
    Error_Handler();
  }
}

/* USER CODE BEGIN 4 */
void HAL_TIM_IC_CaptureCallback(TIM_HandleTypeDef *htim)
{
    if (htim->Instance == TIM1 && htim->Channel == HAL_TIM_ACTIVE_CHANNEL_1)
    {
        switch(capture_cnt)
        {
            case 0:  // 第一次上升沿
                cap_val1 = HAL_TIM_ReadCapturedValue(htim, TIM_CHANNEL_1);
                capture_cnt = 1;
                __HAL_TIM_SET_CAPTUREPOLARITY(htim, TIM_CHANNEL_1, TIM_INPUTCHANNELPOLARITY_FALLING);
                __HAL_TIM_CLEAR_IT(htim, TIM_IT_CC1);
                break;
                
            case 1:  // 下降沿
                cap_val2 = HAL_TIM_ReadCapturedValue(htim, TIM_CHANNEL_1);
                capture_cnt = 2;
                __HAL_TIM_SET_CAPTUREPOLARITY(htim, TIM_CHANNEL_1, TIM_INPUTCHANNELPOLARITY_RISING);
                __HAL_TIM_CLEAR_IT(htim, TIM_IT_CC1);
                break;
                
            case 2:  // 第二次上升沿
                cap_val3 = HAL_TIM_ReadCapturedValue(htim, TIM_CHANNEL_1);
                // 计算频率和占空比
                Calculate_Freq_Duty();
                capture_flag = 1;
                capture_cnt = 0;
                __HAL_TIM_SET_CAPTUREPOLARITY(htim, TIM_CHANNEL_1, TIM_INPUTCHANNELPOLARITY_RISING);
                __HAL_TIM_CLEAR_IT(htim, TIM_IT_CC1);
                break;
        }
    }
}
/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}

#ifdef  USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
