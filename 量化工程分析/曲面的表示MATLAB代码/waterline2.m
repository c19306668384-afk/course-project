% 计算船舶吃水深度 T 随配重变化的函数关系
% 假设船体横截面为抛物线形：A(x, T) = B * (T - (x/L)^2 * T) ，x ∈ [0, L]

clc;
clear;
close all;

%-----------------------------
% 输入参数
%-----------------------------
L = 0.55;         % 船长 (m)
B = 0.2;          % 船宽 (m)
W_empty = 1.003; % 空船重量 (kg)
rho = 1000;     % 水密度 (kg/m³)
g = 9.81;       % 重力加速度 (m/s²)

% 配重范围 (kg)
W_add = linspace(0, 2.000, 50); % 0到5000 kg，分50个点

% 船体横截面积函数 (自定义此处以匹配实际船型)
% 抛物线形船体：A(x, T) = B * (T - (x/L)^2 * T) ，积分后排水体积为 (2/3)*B*L*T
A_section = @(x, T) B * (T - (x/L).^2 .* T); 

%-----------------------------
% 计算每个配重对应的吃水 T
%-----------------------------
T_results = zeros(size(W_add));

for i = 1:length(W_add)
    W_total = W_empty + W_add(i); % 总重量 (kg)
    target_volume = W_total / rho; % 目标排水体积 (m³)
    
    % 定义方程：当前吃水 T 对应的排水体积 = target_volume
    equation = @(T) calculate_displaced_volume(T, L, A_section) - target_volume;
    
    % 初始猜测范围 [T_min, T_max]
    T_min = 0;
    T_max = 0.2; % 假设最大可能吃水为2 m
    
    % 使用二分法求解非线性方程
    tolerance = 1e-6;
    max_iter = 100;
    [T_solution, flag] = bisection_method(equation, T_min, T_max, tolerance, max_iter);
    
    if flag
        T_results(i) = T_solution;
    else
        error('未找到解，请扩大 T_max 范围或检查船体模型。');
    end
end

%-----------------------------
% 绘制结果
%-----------------------------
figure;
plot(W_add, T_results, 'b-o', 'LineWidth', 1.5);
xlabel('配重 W_{add} (kg)');
ylabel('吃水深度 T (m)');
title('吃水深度随配重变化曲线');
grid on;

%-----------------------------
% 函数定义
%-----------------------------
% 计算排水体积 V(T) = ∫ A(x, T) dx 从 0 到 L
function V = calculate_displaced_volume(T, L, A_section)
    if T <= 0
        V = 0;
        return;
    end
    % 数值积分（梯形法）
    x = linspace(0, L, 100); % 将船长分为100段
    A = A_section(x, T);
    V = trapz(x, A);
end

% 二分法求解方程 f(T) = 0
function [root, flag] = bisection_method(f, a, b, tol, max_iter)
    flag = false;
    if f(a) * f(b) >= 0
        error('区间端点函数值同号，无法使用二分法。');
    end
    for iter = 1:max_iter
        c = (a + b) / 2;
        if abs(f(c)) < tol
            root = c;
            flag = true;
            return;
        end
        if f(a) * f(c) < 0
            b = c;
        else
            a = c;
        end
    end
    root = (a + b) / 2;
end