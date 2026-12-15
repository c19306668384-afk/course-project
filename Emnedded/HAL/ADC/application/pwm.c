#include "pwm.h"

int main(void)
{
    // 初始化硬件
    GPIO_Configuration();
    ADC_Configuration();
    TIM_PWM_Configuration();
    
    while(1)
    {
        ADC_Read();          // 实时读取左右光敏电阻值
        Servo_Control();     // 根据光强差异控制舵机
        HAL_Delay(50);        // 延时消抖，避免舵机频繁抖动
    }
}

// GPIO初始化：ADC通道（模拟输入）+ PWM输出（复用功能）
void GPIO_Configuration(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    
    // 1. ADC通道GPIO（PA0、PA1）：模拟输入模式
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_ADC1, ENABLE);
    GPIO_InitStructure.GPIO_Pin = GPIO_Pin_0 | GPIO_Pin_1;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AIN;  // 模拟输入（ADC专用）
    GPIO_Init(GPIOA, &GPIO_InitStructure);
    
    // 2. PWM输出GPIO（PA8：TIM1_CH1）：复用推挽输出
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_TIM1, ENABLE);
    GPIO_InitStructure.GPIO_Pin = GPIO_Pin_8;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF_PP; // 复用推挽输出
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOA, &GPIO_InitStructure);
}

// ADC1双通道配置：连续扫描模式，采集PA0（CH0）和PA1（CH1）
void ADC_Configuration(void)
{
    ADC_InitTypeDef ADC_InitStructure;
    
    // ADC1模式配置
    ADC_InitStructure.ADC_Mode = ADC_Mode_Independent;  // 独立模式
    ADC_InitStructure.ADC_ScanConvMode = ENABLE;        // 扫描模式（多通道）
    ADC_InitStructure.ADC_ContinuousConvMode = ENABLE;  // 连续转换（实时采集）
    ADC_InitStructure.ADC_ExternalTrigConv = ADC_ExternalTrigConv_None; // 无外部触发
    ADC_InitStructure.ADC_DataAlign = ADC_DataAlign_Right; // 数据右对齐
    ADC_InitStructure.ADC_NbrOfChannel = 2;             // 2个通道（CH0、CH1）
    ADC_Init(ADC1, &ADC_InitStructure);
    
    // 配置ADC通道采样顺序和时间（CH0→CH1，采样时间55.5周期，保证精度）
    ADC_RegularChannelConfig(ADC1, ADC_CHANNEL_LEFT, 1, ADC_SampleTime_55Cycles5);
    ADC_RegularChannelConfig(ADC1, ADC_CHANNEL_RIGHT, 2, ADC_SampleTime_55Cycles5);
    
    // 启用ADC1并校准
    ADC_Cmd(ADC1, ENABLE);
    ADC_ResetCalibration(ADC1);
    while(ADC_GetResetCalibrationStatus(ADC1)); // 等待校准复位完成
    ADC_StartCalibration(ADC1);
    while(ADC_GetCalibrationStatus(ADC1));       // 等待校准完成
    
    // 启动ADC连续转换
    ADC_SoftwareStartConvCmd(ADC1, ENABLE);
}

// TIM1 PWM配置：50Hz频率（舵机专用），100MHz系统时钟
void TIM_PWM_Configuration(void)
{
    TIM_TimeBaseInitTypeDef TIM_TimeBaseStructure;
    TIM_OCInitTypeDef TIM_OCInitStructure;
    
    // 1. 定时器时基配置（PSC=99，ARR=19999 → 50Hz）
    TIM_TimeBaseStructure.TIM_Period = 19999;          // ARR值
    TIM_TimeBaseStructure.TIM_Prescaler = 99;          // PSC值
    TIM_TimeBaseStructure.TIM_ClockDivision = 0;       // 时钟分频
    TIM_TimeBaseStructure.TIM_CounterMode = TIM_CounterMode_Up; // 向上计数
    TIM_TimeBaseInit(PWM_TIMER, &TIM_TimeBaseStructure);
    
    // 2. PWM通道配置（模式1：高电平有效）
    TIM_OCInitStructure.TIM_OCMode = TIM_OCMode_PWM1;  // PWM模式1
    TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable; // 输出使能
    TIM_OCInitStructure.TIM_OutputNState = TIM_OutputNState_Disable; // 互补输出禁用
    TIM_OCInitStructure.TIM_Pulse = PWM_VALUE_MID;     // 初始脉宽（中间位置）
    TIM_OCInitStructure.TIM_OCPolarity = TIM_OCPolarity_High; // 输出极性高
    TIM_OC1Init(PWM_TIMER, &TIM_OCInitStructure);
    
    // 启用PWM通道预装载
    TIM_OC1PreloadConfig(PWM_TIMER, TIM_OCPreload_Enable);
    // 启用定时器预装载
    TIM_ARRPreloadConfig(PWM_TIMER, ENABLE);
    // 启动定时器
    TIM_Cmd(PWM_TIMER, ENABLE);
    // 启用TIM1主输出（必须！否则PA8无PWM信号）
    TIM_CtrlPWMOutputs(PWM_TIMER, ENABLE);
}

// 读取ADC双通道数值（左CH0→ADC_Value[0]，右CH1→ADC_Value[1]）
void ADC_Read(void)
{
    // 等待ADC转换完成（连续模式下可省略，但加判断更稳定）
    while(!ADC_GetFlagStatus(ADC1, ADC_FLAG_EOC));
    // 读取双通道转换结果（扫描模式下，DR寄存器存储顺序为通道1→通道2）
    ADC_Value[0] = ADC_GetConversionValue(ADC1) & 0xFFFF; // 左光敏（CH0）
    ADC_Value[1] = ADC_GetConversionValue(ADC1) & 0xFFFF; // 右光敏（CH1）
}

// 核心逻辑：比较光强，控制舵机转向
void Servo_Control(void)
{
    int32_t light_diff = ADC_Value[0] - ADC_Value[1]; // 左-右光强差异（数值越大，左光越强）
    
    // 根据差异阈值判断转向（避免微小波动导致抖动）
    if(light_diff > LIGHT_THRESHOLD)
    {
        // 左光更强 → 舵机左转（PWM_VALUE_LEFT=1000 → 1ms脉宽）
        TIM_SetCompare1(PWM_TIMER, PWM_VALUE_LEFT);
    }
    else if(light_diff < -LIGHT_THRESHOLD)
    {
        // 右光更强 → 舵机右转（PWM_VALUE_RIGHT=2000 → 2ms脉宽）
        TIM_SetCompare1(PWM_TIMER, PWM_VALUE_RIGHT);
    }
    else
    {
        // 光强差异小 → 舵机保持中间位置
        TIM_SetCompare1(PWM_TIMER, PWM_VALUE_MID);
    }
}

// 简单延时函数（消抖用）
void delay_ms(uint32_t ms)
{
    uint32_t i, j;
    for(i = 0; i < ms; i++)
        for(j = 0; j < 100000; j++);
}