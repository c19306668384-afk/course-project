#ifndef __VACUUM_PUMP_H
#define __VACUUM_PUMP_H

#include "sys.h"

/**************************************************************************
* Vacuum pump control via TIM14_CH1 (PA7, AF9) PWM at 25 kHz
* Protocol: host sends 0xA1 (on) / 0x00 (off) via serial buffer[2]
**************************************************************************/

// Timer and Pin definitions
#define VACUUM_PUMP_TIM           TIM14
#define VACUUM_PUMP_TIM_CLK       RCC_APB1Periph_TIM14
#define VACUUM_PUMP_GPIO_PORT     GPIOA
#define VACUUM_PUMP_GPIO_PIN      GPIO_Pin_7
#define VACUUM_PUMP_GPIO_PINSRC   GPIO_PinSource7
#define VACUUM_PUMP_GPIO_AF       GPIO_AF_TIM14
#define VACUUM_PUMP_GPIO_CLK      RCC_AHB1Periph_GPIOA

// 25kHz PWM: 84MHz / (3359 + 1) = 25000 Hz
#define VACUUM_PUMP_PSC           0
#define VACUUM_PUMP_ARR           3359
#define VACUUM_PUMP_DUTY_MAX      (VACUUM_PUMP_ARR)   // 100% duty

// Protocol commands sent by host via USART3 buffer[2]
#define VACUUM_PUMP_CMD_ON        0xA1    // Start pump
#define VACUUM_PUMP_CMD_OFF       0xA2    // Stop pump (DO NOT use 0x00, it's the default padding in speed packets!)

// Function prototypes
void VacuumPump_Init(void);
void VacuumPump_On(void);
void VacuumPump_Off(void);
void VacuumPump_SetDuty(u8 percent);

// Pump state: 0 = off, 1 = on
extern u8 VacuumPump_State;

#endif
