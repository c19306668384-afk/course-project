# -*- coding: utf-8 -*-
"""
Created on Thu Dec 11 12:24:04 2025
@author: Administrator
简化版 Hybrid A* （带朝向状态搜索，修复heuristic传参bug）
说明：本版本为教学简化版，动作模型仍是【转向后直行】，不是真实阿克曼圆弧运动
"""
import heapq
import math
import matplotlib.pyplot as plt
import numpy as np

class SimpleHybridAStar:
    def __init__(self, obstacles):
        self.obstacles = obstacles
        # 离散化的角度：0=东, 1=北, 2=西, 3=南
        self.angle_res = 4
        # 动作：直行、左转、右转
        self.d_theta_map = {
            'Straight': 0,
            'Left': 1,
            'Right': -1
        }
        # 朝向对应的xy增量：0=东(x+), 1=北(y+), 2=西(x-), 3=南(y-)
        self.dir_delta = [
            (1, 0),   # 东
            (0, 1),   # 北
            (-1, 0),  # 西
            (0, -1)   # 南
        ]

    def heuristic(self, a, b):
        # a,b 都是2D点 (x,y)
        return math.sqrt((b[0] - a[0])**2 + (b[1] - a[1])**2)

    def plan(self, start, goal):
        # start: (x, y, theta_idx)
        # goal: (gx, gy)
        start_x, start_y, start_theta = start
        gx, gy = goal

        pq = []
        start_h = self.heuristic((start_x, start_y), (gx, gy))
        heapq.heappush(pq, (start_h, start_x, start_y, start_theta))

        g_cost = dict()
        parents = dict()
        start_state = (start_x, start_y, start_theta)
        g_cost[start_state] = 0.0
        parents[start_state] = None

        while pq:
            _, cx, cy, c_theta = heapq.heappop(pq)
            current = (cx, cy, c_theta)

            # 到达判定：位置足够近
            if math.hypot(cx - gx, cy - gy) < 1.5:
                return self.reconstruct_path(parents, current)

            moves = ['Straight', 'Left', 'Right']
            for move in moves:
                step_size = 1
                d_theta = self.d_theta_map[move]
                n_theta = (c_theta + d_theta) % self.angle_res
                dx_dir, dy_dir = self.dir_delta[n_theta]

                nx = cx + dx_dir * step_size
                ny = cy + dy_dir * step_size
                next_state = (nx, ny, n_theta)

                # 碰撞检测
                cell = (int(nx), int(ny))
                if cell in self.obstacles:
                    continue

                # 代价
                if move == "Straight":
                    add_g = step_size
                else:
                    add_g = step_size + 0.3
                new_g = g_cost[current] + add_g

                if next_state not in g_cost or new_g < g_cost[next_state]:
                    g_cost[next_state] = new_g
                    h = self.heuristic((nx, ny), (gx, gy))
                    f = new_g + h
                    heapq.heappush(pq, (f, nx, ny, n_theta))
                    parents[next_state] = current
        return []

    def reconstruct_path(self, parents, current):
        # 返回完整 (x,y,theta) 轨迹，方便后续使用
        path = []
        while current:
            path.append(current)
            current = parents[current]
        return path[::-1]


# --- 障碍物：一堵竖墙 x=10, y 5~14
obstacles = set()
for i in range(5, 15):
    obstacles.add((10, i))

planner = SimpleHybridAStar(obstacles)
# 起点(0,0)朝向东(theta=0)，目标点(18,10)
path = planner.plan((0, 0, 0), (18, 10))

# 可视化
plt.figure(figsize=(8,8))
plt.grid(True)
ox = [x[0] for x in obstacles]
oy = [x[1] for x in obstacles]
plt.scatter(ox, oy, c='k', marker='s', s=100, label="obstacle")

if path:
    px = [p[0] for p in path]
    py = [p[1] for p in path]
    plt.plot(px, py, 'b.-', label="Hybrid Path")
    print("找到路径，路径点(x,y,theta):")
    for p in path:
        print(p)
else:
    print("未找到可行路径！")

plt.title("Simplified Hybrid A* (Kinematic Constraints Demo)")
plt.legend()
plt.xlim(-2, 22)
plt.ylim(-2, 22)
plt.axis("equal")
plt.show()
