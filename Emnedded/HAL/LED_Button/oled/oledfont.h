#ifndef __OLEDFONT_H__
#define __OLEDFONT_H__

#include "stm32f4xx_hal.h"

// 字体数组的声明（用extern，不分配内存，仅告诉编译器符号存在）
extern const unsigned char F6x8[][6];    // 8*6 ASCII点阵
extern const unsigned char F8X16[];      // 16*8 ASCII点阵
extern const unsigned char Hzk[][32];    // 16*16 汉字点阵

#endif

