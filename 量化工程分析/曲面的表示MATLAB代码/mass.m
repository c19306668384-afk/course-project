% 主脚本部分
centroids = [2, 4;    % 质点1坐标
             6, 8;    % 质点2坐标
             1, 3];   % 质点3坐标
masses = [3; 5; 2];   % 质量向量

% 调用函数计算总质心
total_centroid = calculate_multiple_centroids(centroids, masses);
disp(['总质心坐标：(', num2str(total_centroid(1)), ', ', num2str(total_centroid(2)), ')']);


function [total_centroid] = calculate_multiple_centroids(centroids, masses)
% 计算多个质点的总质心坐标
    % 检查维度一致性
    if size(centroids, 1) ~= numel(masses)
        error('质点数与质量数量不一致！');
    end
    
    % 检查质量是否为非负数
    if any(masses < 0)
        error('质量必须为非负数！');
    end
    
    % 计算总质量
    total_mass = sum(masses);
    if total_mass <= 0
        error('总质量必须大于零！');
    end
    
    % 计算总质心
    total_centroid = sum(centroids .* masses, 1) / total_mass;
end