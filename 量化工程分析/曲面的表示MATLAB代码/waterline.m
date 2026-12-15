clc;
clear;
close all;

% 输入已知数据
% 格式：重量（kg） | 吃水深度（m）
data = [
    1.003, 0.0273;    % 空载
    1.200, 0.0327;
    1.400, 0.0381;
    1.600, 0.0436;
    1.800, 0.0490;
    2.000, 0.0544;
    2.129, 0.0575
];

W = data(:, 1);  % 重量列（g）
T = data(:, 2);  % 吃水列（mm）

%-----------------------------
% 选择拟合方法
%-----------------------------
method = 'poly';  

%-----------------------------
% 拟合与可视化
%-----------------------------
figure;
plot(W, T, 'ro', 'MarkerSize', 8, 'LineWidth', 1.5);  % 绘制原始数据
hold on;

% 生成拟合曲线
W_fit = linspace(min(W), max(W), 100);  % 生成密集的拟合点

switch method
    case 'poly'
        % 多项式拟合
        p_degree = 3;  % 多项式阶数
        p_coeffs = polyfit(W, T, p_degree);
        T_fit = polyval(p_coeffs, W_fit);
        equation_str = sprintf('T = %.2e W^3 + %.2e W^2 + %.2e W + %.2e', p_coeffs);
end

% 绘制拟合曲线
plot(W_fit, T_fit, 'b-', 'LineWidth', 1.5);
xlabel('重量 W (kg)');
ylabel('吃水深度 T (m)');
title('重量-吃水深度拟合曲线');
legend('原始数据', ['拟合方法: ' method], 'Location', 'northwest');
grid on;

% 显示拟合公式（仅多项式有效）
if strcmp(method, 'poly')
    annotation('textbox', [0.15, 0.7, 0.3, 0.1], 'String', equation_str, ...
               'FitBoxToText', 'on', 'BackgroundColor', 'white');
end

%-----------------------------
% 输出函数关系
%-----------------------------
% 定义拟合函数句柄
switch method
    case 'poly'
        T_func = @(W_query) polyval(p_coeffs, W_query);
end

W_query = 2.219;  
T_query = T_func(W_query);
fprintf('重量 %.1f kg 对应的吃水深度为 %.4f m\n', W_query, T_query);