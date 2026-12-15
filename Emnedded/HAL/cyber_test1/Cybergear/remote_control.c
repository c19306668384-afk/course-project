#include "remote_control.h"
#include "xm_motor_control.h"
#include <string.h>

uint8_t RC_rxBuffer[50];
rc_remote remote;

static uint8_t sbus_rx_buf[2][SBUS_RX_BUF_NUM];
static void sbus_to_rc(volatile const uint8_t *sbus_buf, rc_remote *remote);

rc_remote *get_remote_control_point(void)
{
	return &remote;
}

void remote_init()
{
    HAL_UARTEx_ReceiveToIdle_DMA(&huart3,RC_rxBuffer, 50);
}


void HAL_UARTEx_RxEventCallback(UART_HandleTypeDef *huart, uint16_t Size)
{
    if (huart->Instance == USART3)
    {
        sbus_to_rc(RC_rxBuffer, &remote);
        
        // 必须重启接收！
        HAL_UARTEx_ReceiveToIdle_DMA(&huart3, RC_rxBuffer, 50);
    }
}

// 数值转换函数
int convert_value(int x) {
    if (x < 1024) {
        return x - 1024;
    } else if (x == 1024) {
        return 0;
    } else {
        return x - 1024 + 1;
    }
}

void sbus_to_rc(volatile const uint8_t *sbus_buf, rc_remote *remote)
{
    if (sbus_buf == NULL || remote == NULL)
    {
        return;
    }

    // 定义通道值数组
    uint16_t channels[6] = {
        ((sbus_buf[1] | sbus_buf[2] << 8) & 0x07FF),    // Channel 1
        ((sbus_buf[2] >> 3 | sbus_buf[3] << 5) & 0x07FF), // Channel 2
        ((sbus_buf[3] >> 6 | sbus_buf[4] << 2 | sbus_buf[5] << 10) & 0x07FF), // Channel 3
        ((sbus_buf[5] >> 1 | sbus_buf[6] << 7) & 0x07FF), // Channel 4

        ((sbus_buf[6] >> 4 | sbus_buf[7] << 4) & 0x07FF), // Channel 5 (a)
        ((sbus_buf[7] >> 7 | sbus_buf[8] << 1 | sbus_buf[9] << 9) & 0x07FF) // Channel 6 (c)    
    };
		
		

    //把遥控器数据范围转换到 -784~0~784
        // 应用数值转换
    int converted[10];
    for (int i = 0; i < 6; i++) {
        converted[i] = convert_value(channels[i]);
    }

    // 将转换后的值赋值给遥控器数据结构
    remote->rc.ch[0] = converted[0]; // Channel 1
    remote->rc.ch[1] = converted[1]; // Channel 2
    remote->rc.ch[2] = converted[2]; // Channel 3
    remote->rc.ch[3] = converted[3]; // Channel 4
		
    remote->var.a = converted[4]; // Channel 5 (a)
    remote->var.b = converted[5]; // Channel 6 (b)			
		
	remote->joy.SWA = ((sbus_buf[9] >> 2 | sbus_buf[10] << 6) & 0x07FF); // Channel 7
	remote->joy.SWB = ((sbus_buf[10] >> 5 | sbus_buf[11] << 3) & 0x07FF);  // Channel 8
	remote->joy.SWC = ((sbus_buf[12] | sbus_buf[13] << 8) & 0x07FF);  // Channel 9
	remote->joy.SWD = ((sbus_buf[13] >> 3 | sbus_buf[14] << 5) & 0x07FF);  // Channel 10
		
}


// 自动动作关键帧 (根据实际机械臂调整)
static const float keyframes[][3] = {
    {0.0f,  0.2f,   0.0f},  // 初始位
    {0.0f,  0.5f,   0.8f},  // 抬头
    {0.8f,  0.5f,   0.8f},  // 左转
    {-0.8f, 0.5f,   0.8f}, 

	{0.8f,  0.5f,   0.8f},  // 左转
    {-0.8f, 0.5f,   0.8f},// 右转
    {0.0f,  0.2f,   0.0f},
	{0.0f,  0.0f,   0.0f}// 回正
};

// 内部状态变量
static uint8_t is_initialized = 0;
static float offset[4] = {0};
static int auto_step = 0;
static float auto_progress = 0.0f;
static float auto_start_angles[3] = {0};

// S型平滑插值
static float smooth_interp(float start, float end, float t) {
    float factor = (1.0f - cosf(t * PI)) / 2.0f;
    return start + (end - start) * factor;
}

// 线性映射
static float map_value(float input, float in_min, float in_max, float out_min, float out_max) {
    return out_min + (input - in_min) * (out_max - out_min) / (in_max - in_min);
}

void state_machine_update(void) 
{
    // 1. 如果 SWA 不是 1807，强制进入安全模式（电机变软）
    if (remote.joy.SWA != SW_DOWN) 
    {
        for(int id=1; id<=3; id++) {
            set_motor_mit(id, 0, 0, MIT_KP_SAFE, MIT_KD_SAFE, 0);
        }
        is_initialized = 0; // 重置初始化标志，以便下次进入模式时重新计算偏移量
        auto_step = 0;
        auto_progress = 0;
        HAL_GPIO_WritePin(GPIOC, GPIO_PIN_0, GPIO_PIN_SET); // 灯灭
        return;
    }

    // 2. 如果 SWA == 1807，根据 SWB 判断模式
    HAL_GPIO_WritePin(GPIOC, GPIO_PIN_0, GPIO_PIN_RESET); // 灯亮

    // --- A. 手动模式 (SWB == 240) ---
    if (remote.joy.SWB == SW_UP) 
    {
        float raw_pos[4];
        raw_pos[1] = map_value(remote.rc.ch[0], RC_INPUT_MIN, RC_INPUT_MAX, MOTOR1_POS_MIN, MOTOR1_POS_MAX);
        raw_pos[3] = map_value(remote.rc.ch[2], RC_INPUT_MIN, RC_INPUT_MAX, MOTOR3_POS_MIN, MOTOR3_POS_MAX);
		
		if (remote.rc.ch[1] <= 0) {
            raw_pos[2] = 0.0f; 
        } else {
            raw_pos[2] = map_value((float)remote.rc.ch[1], 0.0f, RC_INPUT_MAX, 0.0f, MOTOR2_POS_MAX);
        }
		
		// 发送控制指令
        for(int i=1; i<=3; i++) {
            set_motor_mit(i, raw_pos[i], 0, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0);
        }
    }

    // --- B. 自动模式 (SWB == 1024) ---
    else if (remote.joy.SWB == SW_MID) 
    {
        // 自动模式初始化：记录当前位置作为动作起点
        if (!is_initialized) {
            auto_start_angles[0] = 0;
            auto_start_angles[1] = 0;
            auto_start_angles[2] = 0;
            auto_step = 0;
            auto_progress = 0;
            is_initialized = 1;
        }

        if (auto_step < TOTAL_STEPS) {
            float t1 = smooth_interp(auto_start_angles[0], keyframes[auto_step][0], auto_progress);
            float t2 = smooth_interp(auto_start_angles[1], keyframes[auto_step][1], auto_progress);
            float t3 = smooth_interp(auto_start_angles[2], keyframes[auto_step][2], auto_progress);

            set_motor_mit(0x01, t1, 0, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0);
            set_motor_mit(0x02, t2, 0, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0);
            set_motor_mit(0x03, t3, 0, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0);

            auto_progress += ACTION_SPEED_FACTOR;
            if (auto_progress >= 1.0f) {
                auto_progress = 0;
                auto_start_angles[0] = keyframes[auto_step][0];
                auto_start_angles[1] = keyframes[auto_step][1];
                auto_start_angles[2] = keyframes[auto_step][2];
                auto_step++;
            }
        } else {
            // 动作做完，保持在最后一帧
            set_motor_mit(0x01, keyframes[TOTAL_STEPS-1][0], 0, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0);
            set_motor_mit(0x02, keyframes[TOTAL_STEPS-1][1], 0, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0);
            set_motor_mit(0x03, keyframes[TOTAL_STEPS-1][2], 0, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0);
        }
    }
}