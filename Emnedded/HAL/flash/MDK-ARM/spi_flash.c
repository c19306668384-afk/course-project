#include "spi_flash.h"
#include <string.h>

/* 初始化Flash */
void FLASH_Init(void)
{
    /* 确保CS为高电平 */
    FLASH_CS_HIGH();
    /* 延迟一段时间让Flash稳定 */
    HAL_Delay(1);
}

/* 读取Flash ID */
uint32_t FLASH_ReadID(void)
{
    uint8_t id[3];
    uint32_t temp = 0;
    
    /* 使能传输 */
    FLASH_CS_LOW();
    
    /* 发送读ID命令 - 修正：使用临时变量 */
    uint8_t cmd = CMD_JEDEC_ID;
    HAL_SPI_Transmit(&hspi1, &cmd, 1, 100);
    
    /* 读取3字节ID */
    HAL_SPI_Receive(&hspi1, id, 3, 100);
    
    /* 禁用传输 */
    FLASH_CS_HIGH();
    
    /* 组合ID */
    temp = (id[0] << 16) | (id[1] << 8) | id[2];
    return temp;
}

/* 使能写操作 */
void FLASH_WriteEnable(void)
{
    FLASH_CS_LOW();
    
    /* 修正：使用临时变量 */
    uint8_t cmd = CMD_WRITE_ENABLE;
    HAL_SPI_Transmit(&hspi1, &cmd, 1, 100);
    
    FLASH_CS_HIGH();
}

/* 等待写操作结束 */
void FLASH_WaitForWriteEnd(void)
{
    uint8_t status;
    
    FLASH_CS_LOW();
    
    /* 修正：使用临时变量 */
    uint8_t cmd = CMD_READ_STATUS_REG1;
    HAL_SPI_Transmit(&hspi1, &cmd, 1, 100);
    
    /* 读取状态寄存器，直到BUSY位为0 */
    do {
        HAL_SPI_Receive(&hspi1, &status, 1, 100);
    } while ((status & 0x01) == SET); /* 检查BUSY位 */
    
    FLASH_CS_HIGH();
}

/* 扇区擦除 (4KB) */
void FLASH_SectorErase(uint32_t SectorAddr)
{
    /* 确保地址对齐到扇区边界 */
    SectorAddr = SectorAddr & 0xFFFFF000;
    
    FLASH_WriteEnable();
    FLASH_WaitForWriteEnd();
    
    FLASH_CS_LOW();
    
    /* 发送扇区擦除命令 - 修正：使用临时变量 */
    uint8_t cmd = CMD_SECTOR_ERASE;
    HAL_SPI_Transmit(&hspi1, &cmd, 1, 100);
    
    /* 发送24位地址 */
    uint8_t addr[3];
    addr[0] = (SectorAddr >> 16) & 0xFF;
    addr[1] = (SectorAddr >> 8) & 0xFF;
    addr[2] = SectorAddr & 0xFF;
    HAL_SPI_Transmit(&hspi1, addr, 3, 100);
    
    FLASH_CS_HIGH();
    
    /* 等待擦除完成 */
    FLASH_WaitForWriteEnd();
}

/* 单页写入 (不超过一页256字节) */
void FLASH_PageWrite(uint8_t* pBuffer, uint32_t WriteAddr, uint16_t NumByteToWrite)
{
    FLASH_WriteEnable();
    
    FLASH_CS_LOW();
    
    /* 发送写数据命令 - 修正：使用临时变量 */
    uint8_t cmd = CMD_PAGE_PROGRAM;
    HAL_SPI_Transmit(&hspi1, &cmd, 1, 100);
    
    /* 发送24位地址 */
    uint8_t addr[3];
    addr[0] = (WriteAddr >> 16) & 0xFF;
    addr[1] = (WriteAddr >> 8) & 0xFF;
    addr[2] = WriteAddr & 0xFF;
    HAL_SPI_Transmit(&hspi1, addr, 3, 100);
    
    /* 写入数据 */
    HAL_SPI_Transmit(&hspi1, pBuffer, NumByteToWrite, 100);
    
    FLASH_CS_HIGH();
    
    /* 等待写入完成 */
    FLASH_WaitForWriteEnd();
}

/* 多页写入（自动处理跨页问题） */
void FLASH_BufferWrite(uint8_t* pBuffer, uint32_t WriteAddr, uint16_t NumByteToWrite)
{
    uint8_t num;
    uint16_t offset;
    uint16_t size;
    
    /* 确保地址在Flash范围内 */
    if ((WriteAddr + NumByteToWrite) > FLASH_TOTAL_SIZE) {
        NumByteToWrite = FLASH_TOTAL_SIZE - WriteAddr;
    }
    
    /* 擦除目标扇区（实际应用中可能需要更精细的管理） */
    FLASH_SectorErase(WriteAddr);
    
    /* 计算第一个页面的偏移和大小 */
    offset = WriteAddr % FLASH_PAGE_SIZE;
    size = FLASH_PAGE_SIZE - offset;
    if (NumByteToWrite < size) {
        size = NumByteToWrite;
    }
    
    /* 写入第一个页面 */
    FLASH_PageWrite(pBuffer, WriteAddr, size);
    
    /* 处理剩余数据 */
    pBuffer += size;
    WriteAddr += size;
    NumByteToWrite -= size;
    
    /* 循环写入剩余页面 */
    while (NumByteToWrite > 0) {
        /* 确定要写入的字节数（不超过一页） */
        size = (NumByteToWrite > FLASH_PAGE_SIZE) ? FLASH_PAGE_SIZE : NumByteToWrite;
        
        /* 写入一页 */
        FLASH_PageWrite(pBuffer, WriteAddr, size);
        
        /* 更新指针和计数器 */
        pBuffer += size;
        WriteAddr += size;
        NumByteToWrite -= size;
    }
}

/* 读取数据 */
void FLASH_BufferRead(uint8_t* pBuffer, uint32_t ReadAddr, uint16_t NumByteToRead)
{
    /* 确保地址在Flash范围内 */
    if ((ReadAddr + NumByteToRead) > FLASH_TOTAL_SIZE) {
        NumByteToRead = FLASH_TOTAL_SIZE - ReadAddr;
    }
    
    FLASH_CS_LOW();
    
    /* 发送读数据命令 - 修正：使用临时变量 */
    uint8_t cmd = CMD_READ_DATA;
    HAL_SPI_Transmit(&hspi1, &cmd, 1, 100);
    
    /* 发送24位地址 */
    uint8_t addr[3];
    addr[0] = (ReadAddr >> 16) & 0xFF;
    addr[1] = (ReadAddr >> 8) & 0xFF;
    addr[2] = ReadAddr & 0xFF;
    HAL_SPI_Transmit(&hspi1, addr, 3, 100);
    
    /* 读取数据 */
    HAL_SPI_Receive(&hspi1, pBuffer, NumByteToRead, 1000);
    
    FLASH_CS_HIGH();
}