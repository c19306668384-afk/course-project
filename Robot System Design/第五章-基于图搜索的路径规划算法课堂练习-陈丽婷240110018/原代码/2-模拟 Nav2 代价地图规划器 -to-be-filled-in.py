# -*- coding: utf-8 -*-
"""
Created on Thu Dec 11 12:03:03 2025

@author: Administrator
"""

import heapq
import numpy as np
import matplotlib.pyplot as plt

class CostAwareNav2Planner:
    def __init__(self, costmap):
        """
        costmap: 二维数组，模拟 ROS2 Costmap。
        值域 0-255。254=障碍，值越大代表离障碍越近（膨胀层）。
        """
        self.costmap = costmap
        self.rows, self.cols = costmap.shape
        # 允许八方向移动 (ROS2 中常用)
        self.motions = [
            (-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), # 上下左右，代价1.0
            (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414) # 斜向，代价根号2
        ]

    def make_plan(self, start_pose, goal_pose):
        """
        模拟 nav_msgs/GetPlan 服务接口
        """
        pq = []
        heapq.heappush(pq, (0, start_pose))

        INF = float('inf')
        costs = np.full((self.rows, self.cols), INF)
        costs[start_pose[0], start_pose[1]] = 0

        parents = dict()
        parents[start_pose] = None
        visited = set()  # Closed List

        while pq:
            current_cost, current = heapq.heappop(pq)
            
            if current == goal_pose:
                return self._get_path(parents, goal_pose)
            
            if current in visited:
                continue
            visited.add(current)

            for dx, dy, move_cost in self.motions:
                nx, ny = current[0] + dx, current[1] + dy
                neighbor = (nx, ny)

                # 越界检查
                if not (0 <= nx < self.rows and 0 <= ny < self.cols):
                    continue
                
                cell_cost = self.costmap[nx, ny]
                
                # ROS2 逻辑：253以上通常视为致命障碍，不可通行
                if cell_cost >= 253:
                    continue
                
                # --- 关键点：代价感知 ---
                # 移动代价 = 距离代价 + 地图环境代价(权重)
                # 这样机器人会倾向于走 cell_cost 低（即远离障碍物）的区域
                weighted_cost = current_cost + move_cost + (cell_cost * 0.5)

                if weighted_cost < costs[nx, ny]:
                    costs[nx, ny] = weighted_cost
                    parents[neighbor] = current
                    heapq.heappush(pq, (weighted_cost, neighbor))
                
                    
        return []

    def _get_path(self, parents, goal):
        path = []
        curr = goal
        while curr:
            path.append(curr)
            curr = parents[curr]
        return path[::-1]

# --- 模拟 ROS2 Costmap 环境 ---
# 创建一个 20x20 的地图
costmap = np.zeros((20, 20), dtype=int)

# 添加障碍物 (值 254)
costmap[5:15, 10] = 254 

# 添加膨胀层 (模拟障碍物周围的危险区，值 100)
# 在 ROS2 中，这是由 Inflation Layer 自动处理的
costmap[5:15, 9] = 100
costmap[5:15, 11] = 100

planner = CostAwareNav2Planner(costmap)
# 起点(10, 2) -> 终点(10, 18)，中间有一堵墙，但墙周围有高代价区
path = planner.make_plan((10, 2), (10, 18))

# 可视化结果
plt.figure(figsize=(10, 5))
plt.imshow(costmap, cmap='jet', origin='upper') # jet 色图能看清代价高低
if path:
    py = [p[0] for p in path]
    px = [p[1] for p in path]
    plt.plot(px, py, 'w.-', label='Global Path')
    plt.legend()
plt.title("Project 2: Cost-Aware Planner (ROS2 Logic)")
plt.colorbar(label='Cost (0-254)')
plt.show()


# =============================================================================

# 目标：模拟 ROS2 Nav2 中的 Costmap2D（代价地图）概念。
# 
# 在真实的机器人导航中，世界不是非黑即白的。障碍物周围有膨胀层（Inflation Layer），离墙越近越危险。
# 
# 这个项目要求机器人不仅要“通”，还要“顺”。我们引入权重的概念，让 Dijkstra 算法倾向于走在路中间，而不是贴着墙走。
# 
# 与 ROS2 的互补性：
# 
# 接口设计：将代码封装成了类似 ROS2 NavFn 或 SmacPlanner 的类结构。
# 
# 代价地图：代码引入了 0-255 的灰度值概念（254=致命障碍，200=危险区，0=安全区），这是 Nav2 规划器决策的核心依据
# 
# =============================================================================


# =============================================================================
# 
# 从代码中学什么：
# 
# 这是从“写代码”到“做机器人”的质变。我们会发现代码里那句 weighted_cost = ... + (cell_cost * 0.5) 是灵魂。
# 
# 在 ROS2 Nav2 中，这就是我们常说的Cost Scaling Factor。
# 
# 如果不加这一项，机器人会贴着墙走（因为那是几何最短路径）；加上这一项，机器人会绕一点远路走在路中间（因为那样代价更低，更安全）。
# 
# =============================================================================

