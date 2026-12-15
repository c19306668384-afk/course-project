#ifndef __KEY_H
#define __KEY_H

#include "main.h"

typedef enum{
	key_up,
	key_down,
}Keystate;

//typedef enum{
//	Button_gpio,
//	Button_gpio_pin,
//}Buttonstate;

//typedef enum{
//	last_num,
//	current_num,
//}Press_cnt;

typedef struct{
	uint8_t gpio;
	int press_cnt;
	Keystate key;
}Key;

extern Key key_control;

void Key_Init(void);
void Key_interput(void);
void Key_run(void);
#endif
