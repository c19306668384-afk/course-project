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
    HAL_UARTEx_ReceiveToIdle_DMA(&huart1,RC_rxBuffer, 50);
}


void HAL_UARTEx_RxEventCallback(UART_HandleTypeDef *huart, uint16_t Size)
{
    if (huart->Instance == USART1)
    {
        sbus_to_rc(RC_rxBuffer, &remote);
        
        // 必须重启接收！
        HAL_UARTEx_ReceiveToIdle_DMA(&huart1, RC_rxBuffer, 50);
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


static float map_value(float input, float in_min, float in_max, float out_min, float out_max)
{
    // 避免除以零
    if (in_max - in_min == 0) {
        return out_min;
    }
    // 线性映射公式
    return out_min + (input - in_min) * (out_max - out_min) / (in_max - in_min);
}

/**
 * @brief 余弦插值函数 (实现S型平滑曲线)
 * @param start 起始角度
 * @param end 结束角度
 * @param t 当前进度 (0.0 ~ 1.0)
 * @return 当前时刻的目标角度
 */
static float smooth_interp(float start, float end, float t)
{
    if(t <= 0.0f) return start;
    if(t >= 1.0f) return end;
    
    // (1 - cos(t*PI)) / 2  ->  从0变化到1，两头斜率为0
    float factor = (1.0f - cosf(t * PI)) / 2.0f;
    return start + (end - start) * factor;
}

float pos_1, pos_2, pos_3;
float offset_1 = 0.0f, offset_2 = 0.0f, offset_3 = 0.0f;
static uint8_t is_manual_active = 0; // 手动模式激活标志

// 自动控制变量
static int auto_step = 0;
static float auto_progress = 0.0f;
static float start_angles[3] = {0};
static uint8_t is_auto_initialized = 0;

/* ================== 自动动作关键帧定义 ================== */
// 目标角度: [电机1, 电机2, 电机3] (单位: rad)
// 基于您的机械臂结构设计的展示动作
float keyframes[][3] = {
    {0.0f,  0.5f,   0.0f},  // Step 0: 归中 (Home)
    {0.0f,  0.0f,   1.0f},  // Step 1: 抬头准备
    {0.8f,  0.0f,   1.0f},  // Step 2: 向左转
    {-0.8f, 0.0f,  1.0f},  // Step 3: 向右转
    {0.0f,  0.0f,   1.0f},  // Step 4: 回中
    {0.0f,  1.0f,   0.0f},  // Step 5: 伸展 (电机2抬高)
    {0.0f,  0.5f,   0.0f}   // Step 6: 结束归位
};

void state_machine_update(void) 
{
    const rc_remote *rc = get_remote_control_point();

    if (rc->joy.SWA == 240 && rc->joy.SWB == 1024)
    {
        is_manual_active = 0; 
        HAL_GPIO_WritePin(GPIOC, GPIO_PIN_0, GPIO_PIN_RESET); 

        // 1. 初始化 (切入模式时执行一次)
        if (is_auto_initialized == 0)
        {
            start_angles[0] = mi_motor[1].Angle;
            start_angles[1] = mi_motor[2].Angle;
            start_angles[2] = mi_motor[3].Angle;
            
            auto_step = 0;
            auto_progress = 0.0f;
            is_auto_initialized = 1;
        }

        float target_1, target_2, target_3;

        // 2. 判断动作状态
        if (auto_step < TOTAL_STEPS) 
        {
            // === 状态 A：动作正在进行中 ===
            
            // 进度累加
            if (auto_progress >= 1.0f)
            {
                auto_progress = 0.0f;
                auto_step++; // 进入下一步
                
                // 如果还有下一步，记录新的起点
                if (auto_step < TOTAL_STEPS)
                {
                    // 上一步的终点 = 这一步的起点
                    start_angles[0] = keyframes[auto_step - 1][0]; 
                    start_angles[1] = keyframes[auto_step - 1][1]; 
                    start_angles[2] = keyframes[auto_step - 1][2];
                }
            }

            // 如果步数增加后依然在范围内，计算插值
            if (auto_step < TOTAL_STEPS)
            {
                target_1 = smooth_interp(start_angles[0], keyframes[auto_step][0], auto_progress);
                target_2 = smooth_interp(start_angles[1], keyframes[auto_step][1], auto_progress);
                target_3 = smooth_interp(start_angles[2], keyframes[auto_step][2], auto_progress);
                
                // 只有在动作进行时才增加时间进度
                auto_progress += ACTION_SPEED_FACTOR;
            }
        }
        
        // 3. 动作完成后的保持逻辑
        if (auto_step >= TOTAL_STEPS)
        {
            // === 状态 B：动作已做完，保持在最后一步 ===
            int last_idx = TOTAL_STEPS - 1;
            target_1 = keyframes[last_idx][0];
            target_2 = keyframes[last_idx][1];
            target_3 = keyframes[last_idx][2];
            
            // 这里不再增加 auto_progress，也不再改变 auto_step
            // 机械臂将死死锁在这个位置
        }

        // 4. 发送指令
        set_motor_mit(0x01, target_1, 0.0f, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0.0f);
        set_motor_mit(0x02, target_2, 0.0f, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0.0f);
        set_motor_mit(0x03, target_3, 0.0f, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0.0f);
    }

    else if (rc->joy.SWA == 240) 
    {
        HAL_GPIO_WritePin(GPIOC, GPIO_PIN_0, GPIO_PIN_SET); // 灯灭
        
        // 重置所有标志位
        is_manual_active = 0;
        is_auto_initialized = 0;

        // 电机变软 (Kp=0)，允许手推示教
        for(int id=1; id<=3; id++) {
            set_motor_mit(id, 0.0f, 0.0f, MIT_KP_SAFE, MIT_KD_SAFE, 0.0f);
        }
    } 

    else if(rc->joy.SWA == 1807)
    {
        HAL_GPIO_WritePin(GPIOC, GPIO_PIN_0, GPIO_PIN_RESET); // 灯亮
        is_auto_initialized = 0; // 重置自动模式标志

        // 1. 计算原始摇杆目标 (Raw Target)
        float raw_1 = map_value((float)rc->rc.ch[0], RC_INPUT_MIN, RC_INPUT_MAX, MOTOR1_POS_MIN, MOTOR1_POS_MAX);
        
        // 电机2: 死区逻辑 (小于0为0，大于0线性映射)
        float raw_2;
        if (rc->rc.ch[1] <= 0) {
            raw_2 = 0.0f;
        } else {
            raw_2 = map_value((float)rc->rc.ch[1], 0.0f, RC_INPUT_MAX, 0.0f, MOTOR2_POS_MAX);
        }

        float raw_3 = map_value((float)rc->rc.ch[2], RC_INPUT_MIN, RC_INPUT_MAX, MOTOR3_POS_MIN, MOTOR3_POS_MAX);

        // 2. 无扰切换逻辑 (首次进入时计算补偿)
        if (is_manual_active == 0)
        {
            // 偏移量 = 原始目标 - 当前实际位置
            // 这样 Target = Raw - Offset = Raw - (Raw - Actual) = Actual
            offset_1 = raw_1 - mi_motor[1].Angle;
            offset_2 = raw_2 - mi_motor[2].Angle;
            offset_3 = raw_3 - mi_motor[3].Angle;
            
            is_manual_active = 1; // 标记已激活
        }

        // 3. 计算最终目标
        pos_1 = raw_1 - offset_1;
        pos_2 = raw_2 - offset_2;
        pos_3 = raw_3 - offset_3;

        // 4. 发送指令
        set_motor_mit(0x01, pos_1, 0.0f, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0.0f);
        set_motor_mit(0x02, pos_2, 0.0f, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0.0f);
        set_motor_mit(0x03, pos_3, 0.0f, MIT_KP_ACTIVE, MIT_KD_ACTIVE, 0.0f);
    }
}


