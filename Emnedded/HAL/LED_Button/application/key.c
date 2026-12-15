#include "key.h"

Key key_control;

void Key_Init(void)
{
	key_control.press_cnt = 0;
	key_control.key = key_down;
	
	HAL_GPIO_WritePin(GPIOA, GPIO_PIN_3, GPIO_PIN_SET);
    HAL_GPIO_WritePin(GPIOA, GPIO_PIN_4, GPIO_PIN_SET);
    HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, GPIO_PIN_SET);
}

void Key_interput(void)
{
    uint8_t current_level = HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_9);  
    static uint8_t debounce_cnt = 0; 

    switch(key_control.key)
    {
        case key_down:  
            if(current_level == 1) 
            {
                debounce_cnt++;
                if(debounce_cnt >= 5)
                {
                    key_control.key = key_up; 
                    debounce_cnt = 0; 
                }
            }
            else
            {
                debounce_cnt = 0;  
            }
            break;
        
        case key_up: 
            if(current_level == 0)  
            {
                debounce_cnt++;
                if(debounce_cnt >= 5)
                {
                    key_control.key = key_down;  
                    debounce_cnt = 0;  
					key_control.press_cnt += 1;                      
                }
            }
            else
            {
                debounce_cnt = 0;  
            }
            break;
    }
}

void Key_run(void)
{
    if(key_control.press_cnt == 1)
    {
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_3, GPIO_PIN_RESET);  
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_4, GPIO_PIN_SET);    
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, GPIO_PIN_SET);   
    }
    else if(key_control.press_cnt == 2)
    {
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_3, GPIO_PIN_SET);
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_4, GPIO_PIN_RESET); 
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, GPIO_PIN_SET);
    }
    else if(key_control.press_cnt == 3)
    {
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_3, GPIO_PIN_SET);
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_4, GPIO_PIN_SET);
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, GPIO_PIN_RESET); 
    }
    else if(key_control.press_cnt >= 4)
    {
        key_control.press_cnt = 0;                  // 计数超过3时重置，实现循环
        
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_3, GPIO_PIN_SET);
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_4, GPIO_PIN_SET);
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, GPIO_PIN_SET);
    }
}
