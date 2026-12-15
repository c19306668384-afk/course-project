#ifndef __KEY_H
#define __KEY_H

#include "main.h"

typedef enum{
	key_up,
	key_down,
}Keystate;

typedef struct{
	uint8_t count;
	int press_cnt;
	int debounce_cnt;
	Keystate key;	
	
}Key;

extern Key key_control;

void Key_Init(void);
void Key_run(void);
#endif
