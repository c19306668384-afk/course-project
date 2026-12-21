# -*- coding: utf-8 -*-
"""
Created on Mon Dec 22 16:53:53 2025

@author: danie
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import random
import math
import time
import heapq
from collections import defaultdict

# 解决中文显示为方块的问题：优先使用Windows自带中文字体
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'SimSun', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False  # 负号也能正常显示

class Node:
    """PRM节点类"""
    def __init__(self, x, y, id=None):
        self.x = x  # x坐标
        self.y = y  # y坐标
        self.id = id  # 节点ID
        self.neighbors = []  # 邻居节点列表
        self.cost = float('inf')  # 从起点到该节点的代价
        self.parent = None  # 父节点（用于路径回溯）
        
    def distance_to(self, other_node):
        """计算到另一个节点的欧氏距离"""
        return np.sqrt((self.x - other_node.x)**2 + (self.y - other_node.y)**2)
    
    def __eq__(self, other):
        return abs(self.x - other.x) < 1e-6 and abs(self.y - other.y) < 1e-6
    
    def __hash__(self):
        return hash((round(self.x, 5), round(self.y, 5)))
    
    def __repr__(self):
        return f"Node({self.x:.2f}, {self.y:.2f}, id={self.id})"

class PRMPlanner:
    """PRM路径规划器"""
    
    def __init__(self, grid_size=20, start_pos=(0, 0), goal_pos=(19, 19)):
        """
        初始化PRM规划器
        
        参数:
            grid_size: 栅格大小
            start_pos: 起点坐标 (行, 列)
            goal_pos: 终点坐标 (行, 列)
        """
        self.grid_size = grid_size
        self.start_pos = start_pos
        self.goal_pos = goal_pos
        
        # 创建迷宫栅格 (0=自由, 1=障碍)
        self.grid = self.create_maze()
        
        # PRM参数
        self.num_samples = 300  # 采样点数量
        self.k_nearest = 10  # 每个节点的最近邻居数量
        self.connection_radius = 5.0  # 连接半径
        self.use_radius = False  # 是否使用半径连接（否则使用K最近邻）
        
        # PRM图结构
        self.start_node = Node(start_pos[0], start_pos[1], id=0)
        self.goal_node = Node(goal_pos[0], goal_pos[1], id=1)
        self.nodes = []  # 所有节点列表（不包括起点和终点）
        self.roadmap_nodes = []  # 路线图节点列表（包括起点和终点）
        self.edges = []  # 边列表
        self.path = []  # 最终路径
        
        # 可视化相关
        self.fig = None
        self.ax = None
        self.found_path = False
        
    def create_maze(self):
        """创建20x20迷宫"""
        grid = np.zeros((self.grid_size, self.grid_size))
        
        # 添加一些障碍物（黑色格子）
        # 1. 创建一些随机障碍物
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                # 随机生成障碍物，但避开起点和终点
                if (i, j) != self.start_pos and (i, j) != self.goal_pos:
                    if random.random() < 0.2:  # 20%概率生成障碍物
                        grid[i, j] = 1
        
        # 2. 确保起点和终点周围没有障碍物
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if 0 <= self.start_pos[0] + dx < self.grid_size and 0 <= self.start_pos[1] + dy < self.grid_size:
                    grid[self.start_pos[0] + dx, self.start_pos[1] + dy] = 0
                if 0 <= self.goal_pos[0] + dx < self.grid_size and 0 <= self.goal_pos[1] + dy < self.grid_size:
                    grid[self.goal_pos[0] + dx, self.goal_pos[1] + dy] = 0
        
        # 3. 添加一些固定的迷宫墙壁
        # 垂直墙壁
        for i in range(5, 15):
            grid[i, 8] = 1
            grid[i, 12] = 1
        
        # 水平墙壁
        for j in range(5, 15):
            grid[8, j] = 1
            grid[12, j] = 1
            
        # 创建一条弯曲的通道
        for i in range(2, 8):
            grid[i, 15] = 1
            
        for j in range(10, 16):
            grid[15, j] = 1
            
        return grid
    
    def is_point_in_obstacle(self, x, y):
        """检查点是否在障碍物内"""
        # 坐标约定：算法中的坐标是“格心坐标”，绘图时统一 +0.5，
        # 所以这里也要四舍五入到最近的格子，保证画出来的点和碰撞判断一致
        row = int(math.floor(x + 0.5))
        col = int(math.floor(y + 0.5))
        
        # 检查坐标是否在网格范围内
        if row < 0 or row >= self.grid_size or col < 0 or col >= self.grid_size:
            return True
        
        # 检查是否为障碍物
        return self.grid[row, col] == 1
    
    # ==================== PRM核心函数 ====================
    
    def sample_random_node(self):
        """
        PRM核心函数1: 随机采样节点
        
        在自由空间中随机采样一个节点
        
        返回:
            Node: 随机采样的节点
        """
        attempts = 0
        max_attempts = 100
        
        while attempts < max_attempts:
            x = random.uniform(0, self.grid_size - 1)
            y = random.uniform(0, self.grid_size - 1)
            
            # 确保采样点不在障碍物上
            if not self.is_point_in_obstacle(x, y):
                return Node(x, y, id=len(self.nodes) + 2)  # +2是因为已经有起点(0)和终点(1)
            
            attempts += 1
        
        # 如果多次尝试都找不到自由点，返回一个默认点
        print("警告：多次尝试未找到自由空间点，返回中点")
        return Node(self.grid_size / 2, self.grid_size / 2, id=len(self.nodes) + 2)
    
    def build_roadmap(self):
        """
        PRM核心函数2: 构建路线图
        
        1. 采样自由空间中的节点
        2. 为每个节点连接其K个最近邻居（或半径内的邻居）
        3. 检查连接是否无碰撞
        4. 将起点和终点连接到路线图中
        """
        print("开始构建PRM路线图...")
        print(f"采样点数量: {self.num_samples}")
        
        # 1. 采样阶段
        print("阶段1: 采样自由空间节点...")
        for i in range(self.num_samples):
            if i % 50 == 0:
                print(f"  已采样 {i}/{self.num_samples} 个节点")
            
            node = self.sample_random_node()
            self.nodes.append(node)
        
        print(f"采样完成，共获得 {len(self.nodes)} 个采样节点")
        
        # 将起点和终点添加到路线图节点列表
        self.roadmap_nodes.append(self.start_node)
        self.roadmap_nodes.append(self.goal_node)
        self.roadmap_nodes.extend(self.nodes)
        
        # 2. 连接阶段
        print("阶段2: 连接节点构建路线图...")
        connections_made = 0
        
        if self.use_radius:
            # 使用半径连接
            for i, node in enumerate(self.roadmap_nodes):
                if i % 50 == 0:
                    print(f"  已处理 {i}/{len(self.roadmap_nodes)} 个节点")
                
                for j, other_node in enumerate(self.roadmap_nodes):
                    if i != j:
                        # 检查距离是否在连接半径内
                        dist = node.distance_to(other_node)
                        if dist <= self.connection_radius:
                            # 检查连接是否无碰撞
                            if self.check_collision(node.x, node.y, other_node.x, other_node.y):
                                # 添加双向连接
                                if other_node not in node.neighbors:
                                    node.neighbors.append(other_node)
                                if node not in other_node.neighbors:
                                    other_node.neighbors.append(node)
                                self.edges.append((node, other_node))
                                connections_made += 1
        else:
            # 使用K最近邻连接
            for i, node in enumerate(self.roadmap_nodes):
                if i % 50 == 0:
                    print(f"  已处理 {i}/{len(self.roadmap_nodes)} 个节点")
                
                # 找到K个最近邻居
                neighbors_with_dist = []
                for j, other_node in enumerate(self.roadmap_nodes):
                    if i != j:
                        dist = node.distance_to(other_node)
                        neighbors_with_dist.append((dist, other_node))
                
                # 按距离排序并取前K个
                neighbors_with_dist.sort(key=lambda x: x[0])
                k_neighbors = neighbors_with_dist[:self.k_nearest]
                
                # 连接无碰撞的邻居
                for dist, neighbor in k_neighbors:
                    if self.check_collision(node.x, node.y, neighbor.x, neighbor.y):
                        # 添加双向连接
                        if neighbor not in node.neighbors:
                            node.neighbors.append(neighbor)
                        if node not in neighbor.neighbors:
                            neighbor.neighbors.append(node)
                        self.edges.append((node, neighbor))
                        connections_made += 1
        
        print(f"连接完成，共建立 {connections_made} 条边")
        print(f"路线图包含 {len(self.roadmap_nodes)} 个节点和 {len(self.edges)} 条边")
        
        # 3. 确保起点和终点有连接
        self.ensure_start_goal_connections()
        
        return True
    
    def ensure_start_goal_connections(self):
        """确保起点和终点有连接（如果没有，则连接到最近的节点）"""
        print("阶段3: 确保起点和终点连接...")
        
        # 为起点寻找最近的可连接节点
        start_connected = len(self.start_node.neighbors) > 0
        if not start_connected:
            print("  起点未连接，寻找最近的可连接节点...")
            closest_node = None
            min_dist = float('inf')
            
            for node in self.roadmap_nodes:
                if node != self.start_node:
                    dist = self.start_node.distance_to(node)
                    if dist < min_dist and self.check_collision(self.start_node.x, self.start_node.y, node.x, node.y):
                        min_dist = dist
                        closest_node = node
            
            if closest_node:
                self.start_node.neighbors.append(closest_node)
                closest_node.neighbors.append(self.start_node)
                self.edges.append((self.start_node, closest_node))
                print(f"  起点已连接到节点 {closest_node}")
        
        # 为终点寻找最近的可连接节点
        goal_connected = len(self.goal_node.neighbors) > 0
        if not goal_connected:
            print("  终点未连接，寻找最近的可连接节点...")
            closest_node = None
            min_dist = float('inf')
            
            for node in self.roadmap_nodes:
                if node != self.goal_node:
                    dist = self.goal_node.distance_to(node)
                    if dist < min_dist and self.check_collision(self.goal_node.x, self.goal_node.y, node.x, node.y):
                        min_dist = dist
                        closest_node = node
            
            if closest_node:
                self.goal_node.neighbors.append(closest_node)
                closest_node.neighbors.append(self.goal_node)
                self.edges.append((self.goal_node, closest_node))
                print(f"  终点已连接到节点 {closest_node}")
    
    def check_collision(self, x1, y1, x2, y2):
        """
        PRM核心函数3: 检查碰撞
        
        检查从(x1,y1)到(x2,y2)的线段是否与障碍物碰撞
        
        参数:
            x1, y1: 起点坐标
            x2, y2: 终点坐标
            
        返回:
            bool: 如果路径无碰撞返回True，否则返回False
        """
        # 检查端点是否在障碍物内
        if self.is_point_in_obstacle(x1, y1) or self.is_point_in_obstacle(x2, y2):
            return False
        
        # 用“逐格穿越”(Amanatides-Woo) 精确检查线段经过的每个格子。
        # 原实现按 int(距离)*2+1 采样，短线段步长可能接近 1 个格子，
        # 会直接“跳过”中间的单格障碍，导致画出来的路径穿过黑格。
        # 坐标约定：格心坐标 +0.5 后，格子索引 = floor(坐标)
        r1, c1 = int(math.floor(x1 + 0.5)), int(math.floor(y1 + 0.5))
        r2, c2 = int(math.floor(x2 + 0.5)), int(math.floor(y2 + 0.5))
        
        dx, dy = x2 - x1, y2 - y1
        
        step_r = 1 if dx > 0 else -1
        step_c = 1 if dy > 0 else -1
        
        if abs(dx) > 1e-12:
            t_max_r = ((r1 + 1 - (x1 + 0.5)) if dx > 0 else ((x1 + 0.5) - r1)) / abs(dx)
            t_delta_r = 1.0 / abs(dx)
        else:
            t_max_r = float('inf')
            t_delta_r = float('inf')
        
        if abs(dy) > 1e-12:
            t_max_c = ((c1 + 1 - (y1 + 0.5)) if dy > 0 else ((y1 + 0.5) - c1)) / abs(dy)
            t_delta_c = 1.0 / abs(dy)
        else:
            t_max_c = float('inf')
            t_delta_c = float('inf')
        
        # 最多穿过 |Δ行| + |Δ列| 个格子
        max_steps = abs(r2 - r1) + abs(c2 - c1) + 2
        row, col = r1, c1
        for _ in range(max_steps):
            if row == r2 and col == c2:
                break
            
            if t_max_r < t_max_c:
                row += step_r
                t_max_r += t_delta_r
            elif t_max_c < t_max_r:
                col += step_c
                t_max_c += t_delta_c
            else:
                # 正好穿过格点，两个方向同时前进
                row += step_r
                col += step_c
                t_max_r += t_delta_r
                t_max_c += t_delta_c
            
            if row < 0 or row >= self.grid_size or col < 0 or col >= self.grid_size:
                return False
            if self.grid[row, col] == 1:
                return False
        
        return True
    
    def dijkstra_search(self):
        """
        PRM核心函数4: Dijkstra搜索
        
        在PRM路线图上使用Dijkstra算法搜索从起点到终点的最短路径
        
        返回:
            list: 从起点到终点的路径节点列表，如果没有找到路径返回空列表
        """
        print("阶段4: 在路线图上执行Dijkstra搜索...")
        
        # 初始化所有节点的代价为无穷大
        for node in self.roadmap_nodes:
            node.cost = float('inf')
            node.parent = None
        
        # 设置起点代价为0
        self.start_node.cost = 0
        
        # 优先队列（代价, 节点）
        pq = [(0, self.start_node)]
        
        visited = set()
        nodes_expanded = 0
        
        while pq:
            current_cost, current_node = heapq.heappop(pq)
            
            # 如果已经访问过，跳过
            if current_node in visited:
                continue
            
            visited.add(current_node)
            nodes_expanded += 1
            
            # 如果到达终点
            if current_node == self.goal_node:
                print(f"找到路径! 扩展了 {nodes_expanded} 个节点")
                break
            
            # 遍历邻居
            for neighbor in current_node.neighbors:
                if neighbor in visited:
                    continue
                
                # 计算新的代价
                new_cost = current_cost + current_node.distance_to(neighbor)
                
                # 如果找到更短的路径
                if new_cost < neighbor.cost:
                    neighbor.cost = new_cost
                    neighbor.parent = current_node
                    heapq.heappush(pq, (new_cost, neighbor))
        
        # 检查是否找到路径
        if self.goal_node.parent is None:
            print("未找到从起点到终点的路径")
            return []
        
        # 回溯路径
        self.path = []
        current_node = self.goal_node
        
        while current_node is not None:
            self.path.append(current_node)
            current_node = current_node.parent
        
        # 反转路径，从起点到终点
        self.path = self.path[::-1]
        self.found_path = True
        
        print(f"路径回溯完成，路径包含 {len(self.path)} 个节点")
        
        return self.path
    
    def a_star_search(self):
        """
        PRM核心函数5: A*搜索
        
        在PRM路线图上使用A*算法搜索从起点到终点的最短路径
        
        返回:
            list: 从起点到终点的路径节点列表，如果没有找到路径返回空列表
        """
        print("阶段4: 在路线图上执行A*搜索...")
        
        # 初始化所有节点的代价为无穷大
        for node in self.roadmap_nodes:
            node.cost = float('inf')
            node.parent = None
        
        # 设置起点代价为0
        self.start_node.cost = 0
        
        # 启发函数（到终点的欧氏距离）
        def heuristic(node):
            return node.distance_to(self.goal_node)
        
        # 优先队列（f值=代价+启发值, 代价, 节点）
        pq = [(heuristic(self.start_node), 0, self.start_node)]
        
        visited = set()
        nodes_expanded = 0
        
        while pq:
            f_value, current_cost, current_node = heapq.heappop(pq)
            
            # 如果已经访问过，跳过
            if current_node in visited:
                continue
            
            visited.add(current_node)
            nodes_expanded += 1
            
            # 如果到达终点
            if current_node == self.goal_node:
                print(f"找到路径! 扩展了 {nodes_expanded} 个节点")
                break
            
            # 遍历邻居
            for neighbor in current_node.neighbors:
                if neighbor in visited:
                    continue
                
                # 计算新的代价
                new_cost = current_cost + current_node.distance_to(neighbor)
                
                # 如果找到更短的路径
                if new_cost < neighbor.cost:
                    neighbor.cost = new_cost
                    neighbor.parent = current_node
                    f_value = new_cost + heuristic(neighbor)
                    heapq.heappush(pq, (f_value, new_cost, neighbor))
        
        # 检查是否找到路径
        if self.goal_node.parent is None:
            print("未找到从起点到终点的路径")
            return []
        
        # 回溯路径
        self.path = []
        current_node = self.goal_node
        
        while current_node is not None:
            self.path.append(current_node)
            current_node = current_node.parent
        
        # 反转路径，从起点到终点
        self.path = self.path[::-1]
        self.found_path = True
        
        print(f"路径回溯完成，路径包含 {len(self.path)} 个节点")
        
        return self.path
    
    # ==================== 辅助函数 ====================
    
    def plan(self, use_a_star=True, display_progress=True):
        """
        执行PRM路径规划
        
        参数:
            use_a_star: 是否使用A*搜索（否则使用Dijkstra）
            display_progress: 是否显示规划进度
            
        返回:
            list: 路径节点列表，如果没有找到路径返回空列表
        """
        print("=" * 60)
        print("开始PRM路径规划...")
        print(f"起点: {self.start_pos}, 终点: {self.goal_pos}")
        print(f"采样点数量: {self.num_samples}")
        print(f"连接方法: {'半径连接' if self.use_radius else 'K最近邻连接'}")
        if self.use_radius:
            print(f"连接半径: {self.connection_radius}")
        else:
            print(f"最近邻数量: {self.k_nearest}")
        print(f"搜索算法: {'A*' if use_a_star else 'Dijkstra'}")
        
        start_time = time.time()
        
        # 1. 构建路线图
        self.build_roadmap()
        
        # 2. 搜索路径
        if use_a_star:
            self.path = self.a_star_search()
        else:
            self.path = self.dijkstra_search()
        
        elapsed_time = time.time() - start_time
        print(f"规划完成，耗时: {elapsed_time:.2f}秒")
        
        if self.found_path:
            # 计算路径长度
            path_length = sum(self.path[i].distance_to(self.path[i+1]) 
                            for i in range(len(self.path)-1))
            print(f"找到路径! 路径节点数: {len(self.path)}")
            print(f"路径长度: {path_length:.2f}")
        else:
            print("未找到路径!")
            
        return self.path
    
    def verify_path(self):
        """验证路径是否完全在自由空间中"""
        if not self.path:
            print("没有路径可验证")
            return False
        
        print("验证路径中...")
        all_valid = True
        
        # 检查所有路径节点
        for i, node in enumerate(self.path):
            if self.is_point_in_obstacle(node.x, node.y):
                print(f"  错误：路径节点 {i} ({node.x:.1f}, {node.y:.1f}) 在障碍物内")
                all_valid = False
        
        # 检查所有路径段
        for i in range(len(self.path) - 1):
            node1 = self.path[i]
            node2 = self.path[i + 1]
            
            if not self.check_collision(node1.x, node1.y, node2.x, node2.y):
                print(f"  错误：路径段 {i} 到 {i+1} 与障碍物碰撞")
                all_valid = False
        
        if all_valid:
            print("  路径验证通过：所有节点和路径段都在自由空间中")
        else:
            print("  路径验证失败：发现路径在障碍物内")
        
        return all_valid
    
    # ==================== 可视化函数 ====================
    
    def plot_prm_roadmap(self, show_path=True):
        """绘制PRM路线图和路径"""
        self.fig, self.ax = plt.subplots(figsize=(12, 12))
        
        # 绘制栅格迷宫
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if self.grid[i, j] == 1:  # 障碍物
                    self.ax.add_patch(patches.Rectangle((j, i), 1, 1, 
                                                       facecolor='black', 
                                                       edgecolor='gray'))
                else:  # 自由空间
                    self.ax.add_patch(patches.Rectangle((j, i), 1, 1, 
                                                       facecolor='white', 
                                                       edgecolor='gray'))
        
        # 绘制PRM路线图（边）
        for edge in self.edges:
            node1, node2 = edge
            self.ax.plot([node1.y + 0.5, node2.y + 0.5], 
                        [node1.x + 0.5, node2.x + 0.5], 
                        'gray', alpha=0.3, linewidth=0.5)
        
        # 绘制PRM节点
        node_x = [node.x + 0.5 for node in self.nodes]
        node_y = [node.y + 0.5 for node in self.nodes]
        self.ax.plot(node_y, node_x, 'b.', markersize=4, alpha=0.5, label='PRM采样节点')
        
        # 绘制最终路径
        if show_path and self.path:
            path_x = [node.x + 0.5 for node in self.path]
            path_y = [node.y + 0.5 for node in self.path]
            self.ax.plot(path_y, path_x, 'r-', linewidth=3, label='最终路径')
            
            # 在路径节点上标记点
            self.ax.plot(path_y, path_x, 'ro', markersize=6, alpha=0.8, label='路径节点')
            
            # 标记起点和终点
            self.ax.plot([self.start_node.y + 0.5], [self.start_node.x + 0.5], 
                        'go', markersize=8, label='起点')
            self.ax.plot([self.goal_node.y + 0.5], [self.goal_node.x + 0.5], 
                        'ro', markersize=8, label='终点')
        
        # 标记起点和终点（带圆形标记）
        self.ax.add_patch(patches.Circle((self.start_pos[1] + 0.5, self.start_pos[0] + 0.5), 
                                        0.4, facecolor='green', edgecolor='darkgreen', 
                                        linewidth=3, label='起点'))
        self.ax.add_patch(patches.Circle((self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5), 
                                        0.4, facecolor='red', edgecolor='darkred', 
                                        linewidth=3, label='终点'))
        
        # 添加起点和终点的文本标签
        self.ax.text(self.start_pos[1] + 0.5, self.start_pos[0] + 0.5, '起点',
                    ha='center', va='center', fontsize=10, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="green", alpha=0.8))
        
        self.ax.text(self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5, '终点',
                    ha='center', va='center', fontsize=10, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="red", alpha=0.8))
        
        self.ax.set_xlim(0, self.grid_size)
        self.ax.set_ylim(0, self.grid_size)
        self.ax.set_aspect('equal')
        self.ax.invert_yaxis()
        
        # 计算路径长度
        path_length = 0
        if self.path:
            for i in range(len(self.path) - 1):
                path_length += self.path[i].distance_to(self.path[i + 1])
        
        title = f'PRM路径规划结果 (节点: {len(self.roadmap_nodes)}, 边: {len(self.edges)})'
        if self.path:
            title += f'\n路径长度: {path_length:.2f}, 路径节点数: {len(self.path)}'
        
        self.ax.set_title(title, fontsize=14, fontweight='bold')
        self.ax.set_xlabel('列', fontsize=12)
        self.ax.set_ylabel('行', fontsize=12)
        
        # 添加网格线
        self.ax.grid(True, which='both', color='lightgray', linestyle='-', linewidth=0.5, alpha=0.5)
        
        # 添加图例
        self.ax.legend(loc='upper right', fontsize=10)
        
        # 添加信息文本框
        path_valid = self.verify_path() if self.path else False
        info_text = f'PRM参数:\n采样点数: {self.num_samples}\n'
        if self.use_radius:
            info_text += f'连接半径: {self.connection_radius}'
        else:
            info_text += f'最近邻数: {self.k_nearest}'
        info_text += f'\n路线图节点数: {len(self.roadmap_nodes)}\n路线图边数: {len(self.edges)}'
        if self.path:
            info_text += f'\n路径验证: {"通过" if path_valid else "失败"}'
        info_text += f'\n规划状态: {"成功" if self.found_path else "失败"}'
        
        self.ax.text(0.02, 0.98, info_text, transform=self.ax.transAxes,
                    verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8),
                    fontsize=10)
        
        plt.tight_layout()
        plt.show()
    
    def plot_path_only(self):
        """仅绘制路径（更简洁的视图）"""
        self.fig, self.ax = plt.subplots(figsize=(10, 10))
        
        # 绘制栅格迷宫
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if self.grid[i, j] == 1:  # 障碍物
                    self.ax.add_patch(patches.Rectangle((j, i), 1, 1, 
                                                       facecolor='black', 
                                                       edgecolor='gray'))
                else:  # 自由空间
                    self.ax.add_patch(patches.Rectangle((j, i), 1, 1, 
                                                       facecolor='white', 
                                                       edgecolor='gray'))
        
        # 绘制最终路径
        if self.path:
            path_x = [node.x + 0.5 for node in self.path]
            path_y = [node.y + 0.5 for node in self.path]
            
            # 绘制路径线
            self.ax.plot(path_y, path_x, 'r-', linewidth=4, label='规划路径')
            
            # 在路径节点上标记点
            self.ax.plot(path_y, path_x, 'ro', markersize=8, alpha=0.7, label='路径节点')
            
            # 检查并标记问题节点
            for i, node in enumerate(self.path):
                if self.is_point_in_obstacle(node.x, node.y):
                    # 问题节点用黄色X标记
                    self.ax.plot(node.y + 0.5, node.x + 0.5, 'yx', 
                               markersize=12, linewidth=3, label='问题节点' if i == 0 else "")
            
            # 在关键节点上添加序号
            for i, node in enumerate(self.path):
                if i % max(1, len(self.path) // 10) == 0 or i == len(self.path) - 1:
                    node_color = 'red' if self.is_point_in_obstacle(node.x, node.y) else 'blue'
                    self.ax.text(node.y + 0.5, node.x + 0.5, str(i),
                                ha='center', va='center', fontsize=9, fontweight='bold',
                                color='white', 
                                bbox=dict(boxstyle="circle,pad=0.2", facecolor=node_color, alpha=0.7))
        
        # 标记起点和终点
        self.ax.add_patch(patches.Circle((self.start_pos[1] + 0.5, self.start_pos[0] + 0.5), 
                                        0.4, facecolor='green', edgecolor='darkgreen', 
                                        linewidth=3, label='起点'))
        self.ax.add_patch(patches.Circle((self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5), 
                                        0.4, facecolor='red', edgecolor='darkred', 
                                        linewidth=3, label='终点'))
        
        # 添加起点和终点的文本标签
        self.ax.text(self.start_pos[1] + 0.5, self.start_pos[0] + 0.5, '起点',
                    ha='center', va='center', fontsize=12, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="green", alpha=0.9))
        
        self.ax.text(self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5, '终点',
                    ha='center', va='center', fontsize=12, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="red", alpha=0.9))
        
        self.ax.set_xlim(0, self.grid_size)
        self.ax.set_ylim(0, self.grid_size)
        self.ax.set_aspect('equal')
        self.ax.invert_yaxis()
        
        # 计算路径长度
        path_length = 0
        if self.path:
            for i in range(len(self.path) - 1):
                path_length += self.path[i].distance_to(self.path[i + 1])
        
        # 验证路径
        path_valid = self.verify_path() if self.path else False
        
        self.ax.set_title(f'PRM路径规划 - 最终路径 (长度: {path_length:.2f}, 验证: {"通过" if path_valid else "失败"})', 
                         fontsize=14, fontweight='bold')
        self.ax.set_xlabel('列', fontsize=12)
        self.ax.set_ylabel('行', fontsize=12)
        
        # 添加图例
        self.ax.legend(loc='upper right', fontsize=10)
        
        plt.tight_layout()
        plt.show()
    
    def print_maze_with_path(self):
        """在控制台打印带路径的迷宫"""
        # 创建带路径的迷宫表示
        maze_with_path = np.zeros((self.grid_size, self.grid_size), dtype=str)
        
        # 设置障碍物
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if self.grid[i, j] == 1:
                    maze_with_path[i, j] = '█'  # 障碍物
                else:
                    maze_with_path[i, j] = '·'  # 自由空间
        
        # 设置起点和终点
        maze_with_path[self.start_pos] = 'S'
        maze_with_path[self.goal_pos] = 'G'
        
        # 设置路径
        for node in self.path[1:-1]:  # 排除起点和终点
            x, y = int(node.x + 0.5), int(node.y + 0.5)
            if 0 <= x < self.grid_size and 0 <= y < self.grid_size:
                if maze_with_path[x, y] == '·':
                    maze_with_path[x, y] = '*'
                elif maze_with_path[x, y] == '█':
                    maze_with_path[x, y] = 'X'  # 路径在障碍物上
        
        # 打印迷宫
        print("\n迷宫地图 (S=起点, G=终点, █=障碍物, *=路径, X=路径在障碍物上, ·=自由空间):")
        print("=" * (self.grid_size * 2 + 3))
        for i in range(self.grid_size):
            print("│", end=" ")
            for j in range(self.grid_size):
                print(maze_with_path[i, j], end=" ")
            print("│")
        print("=" * (self.grid_size * 2 + 3))
    
    def print_path_details(self):
        """打印路径详细信息"""
        if not self.path:
            print("没有找到路径!")
            return
        
        print("\n路径详细信息:")
        print("-" * 40)
        print(f"路径节点数: {len(self.path)}")
        
        # 计算路径长度
        path_length = 0
        for i in range(len(self.path) - 1):
            segment_length = self.path[i].distance_to(self.path[i + 1])
            path_length += segment_length
        
        print(f"路径总长度: {path_length:.2f}")
        
        # 检查每个节点是否在障碍物内
        print("\n节点检查:")
        problem_nodes = []
        for i, node in enumerate(self.path):
            in_obstacle = self.is_point_in_obstacle(node.x, node.y)
            status = "障碍物内" if in_obstacle else "自由空间"
            print(f"  节点 {i:2d}: ({node.x:.1f}, {node.y:.1f}) - {status}")
            if in_obstacle:
                problem_nodes.append(i)
        
        if problem_nodes:
            print(f"\n警告：发现 {len(problem_nodes)} 个节点在障碍物内: {problem_nodes}")
        
        # 统计信息
        print("\n规划统计:")
        print(f"  PRM采样节点数: {len(self.nodes)}")
        print(f"  路线图总节点数: {len(self.roadmap_nodes)}")
        print(f"  路线图边数: {len(self.edges)}")
        print(f"  规划成功率: {'是' if self.found_path else '否'}")
        
        # 整体验证
        if self.verify_path():
            print("\n路径验证: 通过")
        else:
            print("\n路径验证: 失败")
    
    def test_prm_functions(self):
        """测试PRM核心函数"""
        print("\n测试PRM核心函数...")
        
        # 测试sample_random_node
        print("1. 测试sample_random_node:")
        random_node = self.sample_random_node()
        print(f"   随机节点: ({random_node.x:.2f}, {random_node.y:.2f})")
        
        # 测试check_collision
        print("\n2. 测试check_collision:")
        test_node1 = Node(0, 0)
        test_node2 = Node(5, 5)
        collision_free = self.check_collision(test_node1.x, test_node1.y, test_node2.x, test_node2.y)
        print(f"   从({test_node1.x:.2f}, {test_node1.y:.2f})到({test_node2.x:.2f}, {test_node2.y:.2f})")
        print(f"   是否无碰撞: {collision_free}")
        
        # 测试节点距离计算
        print("\n3. 测试节点距离计算:")
        dist = test_node1.distance_to(test_node2)
        print(f"   节点距离: {dist:.2f}")
        
        print("\nPRM核心函数测试完成!")

def main():
    """主函数"""
    print("=" * 60)
    print("PRM路径规划演示 - 20x20栅格迷宫")
    print("=" * 60)
    
    # 设置随机种子以获得可重复的结果
    random.seed(42)
    
    # 创建PRM规划器
    planner = PRMPlanner(
        grid_size=20,
        start_pos=(0, 0),      # 左上角
        goal_pos=(19, 19)      # 右下角
    )
    
    # 设置PRM参数
    planner.num_samples = 300  # 采样点数量
    planner.k_nearest = 10     # 最近邻居数量
    planner.use_radius = False # 使用K最近邻连接
    
    # 执行路径规划
    print("\n执行PRM路径规划...")
    path = planner.plan(use_a_star=True, display_progress=True)
    
    # 显示可视化结果
    print("\n1. 显示完整PRM路线图和路径...")
    planner.plot_prm_roadmap(show_path=True)
    
    print("\n2. 显示仅路径视图...")
    planner.plot_path_only()
    
    # 在控制台打印迷宫和路径
    planner.print_maze_with_path()
    
    # 打印详细路径信息
    planner.print_path_details()
    
    # 提供交互选项
    print("\n" + "=" * 60)
    print("交互选项:")
    print("1. 重新运行规划 (相同参数)")
    print("2. 使用不同参数重新运行")
    print("3. 使用半径连接重新运行")
    print("4. 测试PRM核心函数")
    print("5. 退出")
    
    while True:
        choice = input("\n请选择 (1-5): ").strip()
        
        if choice == '1':
            # 重新运行规划（相同参数）
            planner = PRMPlanner(
                grid_size=20,
                start_pos=(0, 0),
                goal_pos=(19, 19)
            )
            planner.num_samples = 300
            planner.k_nearest = 10
            planner.use_radius = False
            
            random.seed(42)  # 使用相同的随机种子
            path = planner.plan(use_a_star=True, display_progress=True)
            planner.plot_prm_roadmap(show_path=True)
            planner.print_maze_with_path()
            
        elif choice == '2':
            # 使用不同参数重新运行
            print("\n设置PRM参数:")
            num_samples = int(input("采样点数量 (默认300): ") or "300")
            k_nearest = int(input("最近邻居数量 (默认10): ") or "10")
            
            planner = PRMPlanner(
                grid_size=20,
                start_pos=(0, 0),
                goal_pos=(19, 19)
            )
            planner.num_samples = num_samples
            planner.k_nearest = k_nearest
            planner.use_radius = False
            
            path = planner.plan(use_a_star=True, display_progress=True)
            planner.plot_prm_roadmap(show_path=True)
            planner.print_maze_with_path()
            
        elif choice == '3':
            # 使用半径连接重新运行
            print("\n设置PRM半径连接参数:")
            num_samples = int(input("采样点数量 (默认300): ") or "300")
            radius = float(input("连接半径 (默认5.0): ") or "5.0")
            
            planner = PRMPlanner(
                grid_size=20,
                start_pos=(0, 0),
                goal_pos=(19, 19)
            )
            planner.num_samples = num_samples
            planner.connection_radius = radius
            planner.use_radius = True
            
            path = planner.plan(use_a_star=True, display_progress=True)
            planner.plot_prm_roadmap(show_path=True)
            planner.print_maze_with_path()
            
        elif choice == '4':
            # 测试PRM核心函数
            planner.test_prm_functions()
            
        elif choice == '5':
            print("退出程序。")
            break
        else:
            print("无效选择，请重新输入。")

if __name__ == "__main__":
    main()