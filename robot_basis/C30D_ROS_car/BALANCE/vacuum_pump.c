/**************************************************************************
* Vacuum pump control
* Hardware: TIM14_CH1 → PA7 (AF9), PWM 25kHz
* Function: On/off control via serial protocol command
**************************************************************************/

#include "vacuum_pump.h"

u8 VacuumPump_State = 0;   // 0 = off, 1 = on

/**************************************************************************
Function: Initialize TIM14_CH1 PWM on PA7 for vacuum pump control
Input   : none
Output  : none
* PWM frequency = 25 kHz (APB1 timer clock 84 MHz / (3359+1))
**************************************************************************/
void VacuumPump_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    TIM_TimeBaseInitTypeDef TIM_TimeBaseStructure;
    TIM_OCInitTypeDef TIM_OCInitStructure;

    // 1. Enable clocks
    RCC_AHB1PeriphClockCmd(VACUUM_PUMP_GPIO_CLK, ENABLE);
    RCC_APB1PeriphClockCmd(VACUUM_PUMP_TIM_CLK, ENABLE);

    // 2. Configure PA7 as alternate function AF9 (TIM14_CH1)
    GPIO_PinAFConfig(VACUUM_PUMP_GPIO_PORT, VACUUM_PUMP_GPIO_PINSRC, VACUUM_PUMP_GPIO_AF);

    GPIO_InitStructure.GPIO_Pin   = VACUUM_PUMP_GPIO_PIN;
    GPIO_InitStructure.GPIO_Mode  = GPIO_Mode_AF;
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_InitStructure.GPIO_PuPd  = GPIO_PuPd_UP;
    GPIO_Init(VACUUM_PUMP_GPIO_PORT, &GPIO_InitStructure);

    // 3. Configure TIM14 base: 25 kHz
    TIM_TimeBaseStructure.TIM_Prescaler     = VACUUM_PUMP_PSC;
    TIM_TimeBaseStructure.TIM_CounterMode   = TIM_CounterMode_Up;
    TIM_TimeBaseStructure.TIM_Period        = VACUUM_PUMP_ARR;
    TIM_TimeBaseStructure.TIM_ClockDivision = TIM_CKD_DIV1;
    TIM_TimeBaseInit(VACUUM_PUMP_TIM, &TIM_TimeBaseStructure);

    // 4. Configure PWM mode 1 on CH1, start with 0% duty (off)
    TIM_OCInitStructure.TIM_OCMode     = TIM_OCMode_PWM1;
    TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable;
    TIM_OCInitStructure.TIM_OCPolarity  = TIM_OCPolarity_High;
    TIM_OCInitStructure.TIM_Pulse       = 0;
    TIM_OC1Init(VACUUM_PUMP_TIM, &TIM_OCInitStructure);
    TIM_OC1PreloadConfig(VACUUM_PUMP_TIM, TIM_OCPreload_Enable);

    // 5. Enable counter
    TIM_Cmd(VACUUM_PUMP_TIM, ENABLE);

    VacuumPump_State = 0;
}

/**************************************************************************
Function: Turn vacuum pump ON (100% duty)
Input   : none
Output  : none
**************************************************************************/
void VacuumPump_On(void)
{
    TIM_SetCompare1(VACUUM_PUMP_TIM, VACUUM_PUMP_DUTY_MAX);
    VacuumPump_State = 1;
}

/**************************************************************************
Function: Turn vacuum pump OFF (0% duty)
Input   : none
Output  : none
**************************************************************************/
void VacuumPump_Off(void)
{
    TIM_SetCompare1(VACUUM_PUMP_TIM, 0);
    VacuumPump_State = 0;
}

/**************************************************************************
Function: Set vacuum pump PWM duty cycle
Input   : percent - duty cycle (0~100)
Output  : none
**************************************************************************/
void VacuumPump_SetDuty(u8 percent)
{
    u16 ccr;

    if (percent > 100) percent = 100;

    ccr = (u16)((u32)VACUUM_PUMP_DUTY_MAX * percent / 100);
    TIM_SetCompare1(VACUUM_PUMP_TIM, ccr);

    VacuumPump_State = (percent > 0) ? 1 : 0;
}
