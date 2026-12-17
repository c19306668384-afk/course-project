# -*- coding: utf-8 -*-
"""
Created on Thu Dec 11 12:02:22 2025

@author: Administrator
"""

import heapq
import matplotlib.pyplot as plt
import numpy as np

class SimpleDijkstra:
    def __init__(self, grid):
        self.grid = grid
        self.rows = len(grid)
        self.cols = len(grid[0])
        # 上下左右四个移动方向
        self.directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]

    def plan(self, start, goal):
        # 优先队列：存 (当前总代价, (x, y))
        pq = []
        heapq.heappush(pq, (0, start))

        # 记录到达每个点的最小代价，初始化为无穷大
        INF = float('inf')
        costs = np.full((self.rows, self.cols), INF)
        costs[start[0], start[1]] = 0

        # 记录父节点用于回溯路径
        parents = dict()
        parents[start] = None

        while pq:
            current_cost, current_node = heapq.heappop(pq)
            cy, cx = current_node

            if current_node == goal:
                # 找到终点，回溯返回路径
                return self.reconstruct_path(parents, goal)

            # 如果当前路径比已记录的更贵，直接跳过
            if current_cost > costs[cy, cx]:
                continue

            for dx, dy in self.directions:
                ny = cy + dy
                nx = cx + dx
                neighbor = (ny, nx)
                # 检查边界和障碍物 (1 表示墙)
                if 0 <= ny < self.rows and 0 <= nx < self.cols:
                    if self.grid[ny, nx] == 1:
                        continue  # 障碍物，跳过
                    new_cost = current_cost + 1  # 网格每步代价固定为1
                    if new_cost < costs[ny, nx]:
                        costs[ny, nx] = new_cost
                        parents[neighbor] = current_node
                        heapq.heappush(pq, (new_cost, neighbor))

        return None  # 没找到路径

    def reconstruct_path(self, parents, goal):
        path = []
        current = goal
        while current:
            path.append(current)
            current = parents[current]
        return path[::-1] # 反转路径

# --- 模拟测试 ---
# 0是路，1是墙
grid_map = np.array([
    [0, 0, 0, 0, 1],
    [1, 1, 0, 1, 0],
    [0, 0, 0, 0, 0],
    [0, 1, 1, 1, 0],
    [0, 0, 0, 1, 0]
])

planner = SimpleDijkstra(grid_map)
path = planner.plan((0, 0), (4, 4))

print(f"计算出的路径坐标: {path}")

# 简单的可视化
if path:
    x_coords = [p[1] for p in path]
    y_coords = [p[0] for p in path]
    plt.imshow(grid_map, cmap='Greys')
    plt.plot(x_coords, y_coords, 'r-', linewidth=3)
    plt.title("Project 1: Basic Maze Solver")
    plt.show()
    
    
    
# =============================================================================
# 
# 
# 目标：理解 Dijkstra 的核心逻辑（广度优先 + 贪心策略），并在简单的二值化（0和1）地图中找到最短路径。
# 
# 这个项目是“以此类推”的基础。 在 ROS2 中，地图本质上就是一张巨大的网格图片，这个项目模拟了最底层的处理过程。
# 
# 核心逻辑：
# 
# Open List (优先队列)：存放待探索的格子，每次弹出代价最小的那个。
# 
# Closed List：存放已经探索过的格子，防止走回头路。
# 
# 回溯：到达终点后，通过记录的“父节点”一步步反推回起点。
# 
# =============================================================================

# =============================================================================
# 
# 
# 从代码中学什么：

# 我们会发现 Dijkstra 其实就是一种 “甚至有点笨”的地毯式搜索。它保证最优，但效率不高（因为它是一个圆圈向外扩）。
# 
# 这为后续学习 A*算法埋下伏笔——A* 算法只是给 Dijkstra 加了一个指南针（启发函数）。
# 
# =============================================================================
