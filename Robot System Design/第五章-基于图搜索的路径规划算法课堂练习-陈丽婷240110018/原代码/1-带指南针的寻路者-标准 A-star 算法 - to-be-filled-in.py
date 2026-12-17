# -*- coding: utf-8 -*-
"""
Created on Thu Dec 11 12:14:59 2025

@author: Administrator
"""

import heapq
import numpy as np
import matplotlib.pyplot as plt
from sympy.series.limits import heuristics


class AStarPlanner:
    def __init__(self, grid):
        self.grid = grid
        self.rows = len(grid)
        self.cols = len(grid[0])
        # 允许八方向移动
        self.motions = [
            (-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
            (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)
        ]

    # --- 核心：启发函数 H(n) ---
    def heuristic(self, a, b):
        # 欧几里得距离 (直线距离) - 适合允许任意角度移动的场景
        return np.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
        # 如果只能走直角弯，通常用曼哈顿距离：abs(b[0]-a[0]) + abs(b[1]-a[1])

    def plan(self, start, goal):
        # 优先队列存 (F值, 坐标)
        pq = []
        heapq.heappush(pq, (self.heuristic(start, goal), start))
        
        # 记录 G 值 (真实代价)
        INF = float('inf')
        g_cost = np.full((self.rows, self.cols), INF)
        g_cost[start[0], start[1]] = 0
        
        # 记录父节点
        parents = dict()
        parents[start] = None
        visited = set()

        while pq:
            _, current = heapq.heappop(pq)

            if current == goal:
                return self.reconstruct_path(parents, goal)

            if current in visited:
                continue
            visited.add(current)

            for dx, dy, move_cost in self.motions:
                neighbor = (current[0] + dx, current[1] + dy)
                ny, nx = neighbor
                # 检查边界和障碍 (1是墙)
                if not (0 <= ny < self.rows and 0 <= nx < self.cols):
                    continue
                if self.grid[ny, nx] == 1:
                    continue

                # 如果找到了更短的 G 路径，更新它
                new_g = g_cost[current[0], current[1]] + move_cost
                if new_g < g_cost[ny, nx]:
                    g_cost[ny, nx] = new_g
                    # 计算未来预估代价
                    h_cost = self.heuristic(neighbor, goal)
                    f_cost = new_g + h_cost  # F = G + H
                    heapq.heappush(pq, (f_cost, neighbor))
                    parents[neighbor] = current
        return []

    def reconstruct_path(self, parents, current):
        path = []
        while current:
            path.append(current)
            current = parents[current]
        return path[::-1]

# --- 测试 ---
grid_map = np.zeros((20, 20))
grid_map[5:15, 10] = 1 # 设置一堵墙

planner = AStarPlanner(grid_map)
path = planner.plan((10, 2), (10, 18))

# 可视化
plt.imshow(grid_map, cmap='Greys')
if path:
    py = [p[0] for p in path]
    px = [p[1] for p in path]
    plt.plot(px, py, 'r-', linewidth=2, label='A* Path')
    plt.scatter([2, 18], [10, 10], c='b') # 起点终点
    plt.legend()
plt.title("Project 1: A* Algorithm (F=G+H)")
plt.show()



# =============================================================================
# 
# 在上一轮的 Dijkstra 项目中，我们学到了“地毯式搜索”的威力，但你也可能发现它太“老实”了——哪怕终点明明在东方，它也会往西方探索一圈。
# 
# A* 算法是 Dijkstra 的进化版。它给机器人装上了一个“指南针”（启发函数 Heuristic），告诉机器人：“别瞎逛，终点大概在这个方向，往这边走优先！”。
# 
# 在 ROS2 Nav2 中，A* 及其变种（如 Hybrid A*）是目前应用最广泛的全局规划器（SmacPlanner）。
 
# =============================================================================


# =============================================================================
# 
# 目标：理解 F = G + H 核心公式，学会编写“启发函数”，让搜索速度倍增。
# 
# G(n)：从起点走过来的真实代价（和 Dijkstra 一样）。
# 
# H(n)：预估到终点的距离（启发函数，这就是“指南针”）。
# 
# F(n)：总优先级。A* 总是优先探索 F 最小的格子。
# =============================================================================
# =============================================================================
# 
# 
# 代码核心：在于那行 f_cost = new_g + h_cost。
# 
# ROS2 对应：Nav2 的 SmacPlanner2D 就是这种逻辑的高性能 C++ 实现 。​
# 
# 在 ROS2 参数配置中，经常会看到 w_heuristic（启发权重）。通过修改我们 python 代码中的 heuristic 返回值（比如乘以 2.0），
# 
# 你可以直观体验到“贪心”带来的速度提升和路径质量下降。
# 
# =============================================================================

