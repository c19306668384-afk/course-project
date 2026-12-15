//#include "key.h"
//#include "tim.h"

//Key key_control;
//uint32_t previous_tick = 0;
//uint8_t led_state = 0;
//int test = 0;

//void Key_Init(void)
//{
//	key_control.press_cnt = 0;
//	key_control.key = key_up;
//	key_control.debounce_cnt = 0; 
//	
//	HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_RESET);	
//	HAL_Delay(500);
//	HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_SET);	
//	HAL_Delay(500);
//	
//	previous_tick = HAL_GetTick();
//}

//void HAL_TIM_PeriodElapsedCallback(TIM_HandleTypeDef *htim) {
//	test = 1;
//    if (htim->Instance == TIM1) {  
//		test = 2;
//        uint8_t current_level = HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_9);  // 读取按键电平

//        switch (key_control.key) {
//            case key_up:  // 当前状态为"未按下"
//                if (current_level == GPIO_PIN_RESET) {  // 检测到按下（假设低电平有效）
//                    key_control.debounce_cnt++;         // 去抖计数+1（每10ms一次）
//                    if (key_control.debounce_cnt >= 5) {  // 连续5次（50ms）检测到按下
//                        key_control.key = key_down;       // 确认按键按下
//                        key_control.debounce_cnt = 0;     // 重置计数器
//                    }
//                } else {
//                    key_control.debounce_cnt = 0;  // 电平不稳定，重置计数
//                }
//                break;

//            case key_down:  // 当前状态为"按下"
//                if (current_level == GPIO_PIN_SET) {  // 检测到释放（高电平）
//                    key_control.debounce_cnt++;
//                    if (key_control.debounce_cnt >= 5) {  // 连续5次（50ms）检测到释放
//                        key_control.key = key_up;         // 确认按键释放
//                        key_control.debounce_cnt = 0;
//                        key_control.press_cnt++;          // 释放后累加按下次数
//                        if (key_control.press_cnt >= 3) {  // 超过3次重置（循环）
//                            key_control.press_cnt = 0;
//                        }
//                    }
//                } else {
//                    key_control.debounce_cnt = 0;  // 电平不稳定，重置计数
//                }
//                break;
//        }
//    }
//}

//void Key_run(void) 
//{
//    uint32_t current_tick = HAL_GetTick();
//    uint32_t interval = 0;
//    
//    // 根据按键次数设置不同的闪烁间隔
//    switch(key_control.press_cnt) {
//        case 0: 
//			HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_RESET);	
//			HAL_Delay(500);
//			HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_SET);	
//			HAL_Delay(500);
//	    break;  // 慢速
//        case 1: 
//			HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_RESET);	
//			HAL_Delay(200);
//			HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_SET);	
//			HAL_Delay(200);
//	    break;			// 中速
//        case 2: 
//			HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_RESET);	
//			HAL_Delay(50);
//			HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_SET);	
//			HAL_Delay(50);
//	    break;   // 快速
//        default: 
//			HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_RESET);	
//			HAL_Delay(500);
//			HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_SET);	
//			HAL_Delay(500);
//	    break;
//    }
//    
//    // 非阻塞的LED闪烁
//    if (current_tick - previous_tick >= interval) {
//        previous_tick = current_tick;
//        led_state = !led_state;
//        HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, led_state ? GPIO_PIN_SET : GPIO_PIN_RESET);
//    }
//}