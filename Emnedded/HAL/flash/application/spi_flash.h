#ifndef __SPI_FLASH_H
#define __SPI_FLASH_H

#include "main.h"

/* Flash芯片相关定义（以W25Q16为例） */
#define FLASH_PAGE_SIZE       256
#define FLASH_SECTOR_SIZE     4096
#define FLASH_BLOCK_SIZE      65536
#define FLASH_TOTAL_SIZE      (2*1024*1024) /* 16Mbit = 2MB */

/* 常用命令 */
#define CMD_WRITE_ENABLE      0x06
#define CMD_WRITE_DISABLE     0x04
#define CMD_READ_STATUS_REG1  0x05
#define CMD_READ_STATUS_REG2  0x35
#define CMD_WRITE_STATUS_REG  0x01
#define CMD_PAGE_PROGRAM      0x02
#define CMD_SECTOR_ERASE      0x20
#define CMD_BLOCK_ERASE_32K   0x52
#define CMD_BLOCK_ERASE_64K   0xD8
#define CMD_CHIP_ERASE        0xC7
#define CMD_READ_DATA         0x03
#define CMD_FAST_READ         0x0B
#define CMD_POWER_DOWN        0xB9
#define CMD_RELEASE_POWERDOWN 0xAB
#define CMD_MANUFACTURER_DEVICE_ID 0x90
#define CMD_JEDEC_ID          0x9F

/* 片选控制宏 */
#define FLASH_CS_LOW()        HAL_GPIO_WritePin(FLASH_CS_GPIO_Port, FLASH_CS_Pin, GPIO_PIN_RESET)
#define FLASH_CS_HIGH()       HAL_GPIO_WritePin(FLASH_CS_GPIO_Port, FLASH_CS_Pin, GPIO_PIN_SET)

/* 函数声明 */
void FLASH_Init(void);
uint32_t FLASH_ReadID(void);
void FLASH_WriteEnable(void);
void FLASH_WaitForWriteEnd(void);
void FLASH_SectorErase(uint32_t SectorAddr);
void FLASH_PageWrite(uint8_t* pBuffer, uint32_t WriteAddr, uint16_t NumByteToWrite);
void FLASH_BufferWrite(uint8_t* pBuffer, uint32_t WriteAddr, uint16_t NumByteToWrite);
void FLASH_BufferRead(uint8_t* pBuffer, uint32_t ReadAddr, uint16_t NumByteToRead);

#endif /* __SPI_FLASH_H */