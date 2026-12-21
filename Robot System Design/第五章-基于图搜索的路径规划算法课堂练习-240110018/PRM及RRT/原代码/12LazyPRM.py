# -*- coding: utf-8 -*-
"""
Created on Mon Dec 22 16:55:11 2025

@author: danie
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import random
import math
import time
import heapq

# 解决中文显示为方块的问题：优先使用Windows自带中文字体
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'SimSun', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False  # 负号也能正常显示

class Node:
    """PRM图节点类"""
    def __init__(self, x, y, node_id=None):
        self.x = x  # x坐标
        self.y = y  # y坐标
        self.node_id = node_id  # 节点ID
        self.neighbors = []  # 邻居节点列表
        self.neighbor_weights = {}  # 邻居节点对应的权重（距离）
        
    def distance_to(self, other_node):
        """计算到另一个节点的欧氏距离"""
        return np.sqrt((self.x - other_node.x)**2 + (self.y - other_node.y)**2)
    
    def __eq__(self, other):
        return abs(self.x - other.x) < 1e-6 and abs(self.y - other.y) < 1e-6
    
    def __hash__(self):
        return hash((round(self.x, 5), round(self.y, 5)))
    
    def __repr__(self):
        return f"Node({self.x:.2f}, {self.y:.2f}, id={self.node_id})"

class LazyPRMPlanner:
    """Lazy PRM路径规划器"""
    
    def __init__(self, grid_size=20, start_pos=(0, 0), goal_pos=(19, 19)):
        """
        初始化LazyPRM规划器
        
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
        
        # LazyPRM参数
        self.num_nodes = 300  # 采样节点数
        self.k_nearest = 8    # 每个节点连接的最近邻数量
        self.connection_distance = 10.0  # 最大连接距离
        
        # 图结构
        self.start_node = Node(start_pos[0], start_pos[1], 0)
        self.goal_node = Node(goal_pos[0], goal_pos[1], 1)
        self.nodes = [self.start_node, self.goal_node]  # 所有节点列表
        self.edges = []  # 所有边列表 (存储为元组: (node1_id, node2_id))
        self.valid_edges = set()  # 已验证无碰撞的边
        self.invalid_edges = set()  # 已验证有碰撞的边
        
        # 路径相关
        self.path = []  # 最终路径
        self.found_path = False
        
        # 可视化相关
        self.fig = None
        self.ax = None
        
    def create_maze(self):
        """创建20x20迷宫（与RRT相同）"""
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
    
    def check_collision(self, x1, y1, x2, y2):
        """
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
    
    # ==================== LazyPRM核心函数 ====================
    
    def sample_random_nodes(self):
        """在自由空间中随机采样节点"""
        print(f"采样 {self.num_nodes} 个随机节点...")
        
        sampled_count = 0
        attempts = 0
        max_attempts = self.num_nodes * 10
        
        while sampled_count < self.num_nodes and attempts < max_attempts:
            # 随机采样一个点
            x = random.uniform(0, self.grid_size - 1)
            y = random.uniform(0, self.grid_size - 1)
            
            # 确保采样点不在障碍物上
            if not self.is_point_in_obstacle(x, y):
                # 创建新节点
                node_id = len(self.nodes)
                new_node = Node(x, y, node_id)
                self.nodes.append(new_node)
                sampled_count += 1
            
            attempts += 1
        
        print(f"成功采样 {sampled_count} 个节点 (尝试次数: {attempts})")
        
    def build_roadmap(self):
        """构建路线图（连接节点，但不检查碰撞）"""
        print(f"构建路线图，每个节点连接 {self.k_nearest} 个最近邻...")
        
        total_nodes = len(self.nodes)
        
        # 为每个节点找到k个最近邻
        for i in range(total_nodes):
            node_i = self.nodes[i]
            
            # 计算该节点到所有其他节点的距离
            distances = []
            for j in range(total_nodes):
                if i != j:  # 不连接自己
                    node_j = self.nodes[j]
                    dist = node_i.distance_to(node_j)
                    
                    # 如果距离小于最大连接距离，则考虑连接
                    if dist <= self.connection_distance:
                        distances.append((dist, j))
            
            # 按距离排序，取最近的k个
            distances.sort()
            k_neighbors = distances[:min(self.k_nearest, len(distances))]
            
            # 建立连接（暂时不检查碰撞）
            for dist, j in k_neighbors:
                node_j = self.nodes[j]
                
                # 添加邻居关系（双向）
                if j not in [n[0] for n in node_i.neighbors]:
                    node_i.neighbors.append((j, dist))
                    node_i.neighbor_weights[j] = dist
                
                if i not in [n[0] for n in node_j.neighbors]:
                    node_j.neighbors.append((i, dist))
                    node_j.neighbor_weights[i] = dist
                
                # 记录边（确保只记录一次）
                edge = (min(i, j), max(i, j))
                if edge not in self.edges:
                    self.edges.append(edge)
        
        print(f"路线图构建完成，共有 {len(self.nodes)} 个节点，{len(self.edges)} 条边")
    
    def dijkstra_search(self, start_id, goal_id):
        """使用Dijkstra算法在图中搜索路径"""
        # 初始化距离字典
        distances = {node_id: float('inf') for node_id in range(len(self.nodes))}
        distances[start_id] = 0
        predecessors = {node_id: None for node_id in range(len(self.nodes))}
        
        # 优先队列
        pq = [(0, start_id)]  # (距离, 节点ID)
        
        while pq:
            current_dist, current_id = heapq.heappop(pq)
            
            # 如果已经到达目标节点
            if current_id == goal_id:
                break
            
            # 如果当前距离大于已知最短距离，跳过
            if current_dist > distances[current_id]:
                continue
            
            # 遍历邻居
            current_node = self.nodes[current_id]
            for neighbor_id, weight in current_node.neighbors:
                # 检查边是否有效（如果在invalid_edges中则跳过）
                edge = (min(current_id, neighbor_id), max(current_id, neighbor_id))
                if edge in self.invalid_edges:
                    continue
                
                # 计算新距离
                new_dist = current_dist + weight
                
                # 如果找到更短路径
                if new_dist < distances[neighbor_id]:
                    distances[neighbor_id] = new_dist
                    predecessors[neighbor_id] = current_id
                    heapq.heappush(pq, (new_dist, neighbor_id))
        
        # 如果未找到路径
        if distances[goal_id] == float('inf'):
            return None, float('inf')
        
        # 重构路径
        path = []
        current_id = goal_id
        while current_id is not None:
            path.append(current_id)
            current_id = predecessors[current_id]
        
        path.reverse()
        
        return path, distances[goal_id]
    
    def validate_path(self, path):
        """
        验证路径上的所有边是否无碰撞
        
        懒惰PRM的关键：验证时一次性把路径上所有碰撞边都标记为无效，
        而不是遇到第一条就返回，这样每轮迭代可以删除多条坏边，收敛更快。
        """
        if not path or len(path) < 2:
            return False
        
        all_valid = True
        
        # 检查路径上的每条边
        for i in range(len(path) - 1):
            node1_id = path[i]
            node2_id = path[i + 1]
            
            node1 = self.nodes[node1_id]
            node2 = self.nodes[node2_id]
            
            edge = (min(node1_id, node2_id), max(node1_id, node2_id))
            
            # 已知的无效边
            if edge in self.invalid_edges:
                all_valid = False
                continue
            
            # 如果这条边还没有被验证过，检查碰撞
            if edge not in self.valid_edges:
                if not self.check_collision(node1.x, node1.y, node2.x, node2.y):
                    # 边有碰撞，标记为无效
                    self.invalid_edges.add(edge)
                    all_valid = False
                else:
                    # 边无碰撞，标记为有效
                    self.valid_edges.add(edge)
        
        return all_valid
    
    def find_colliding_edge(self, path):
        """
        找到路径中第一个有碰撞的边，并将其标记为无效边
        
        注意：已经记录在invalid_edges中的边也算“有碰撞的边”，
        这样每次调用都能返回一条需要从图中移除的边，保证懒惰验证能不断推进。
        """
        if not path or len(path) < 2:
            return None
        
        for i in range(len(path) - 1):
            node1_id = path[i]
            node2_id = path[i + 1]
            
            node1 = self.nodes[node1_id]
            node2 = self.nodes[node2_id]
            
            edge = (min(node1_id, node2_id), max(node1_id, node2_id))
            
            # 已知的无效边：直接返回
            if edge in self.invalid_edges:
                return edge
            
            # 尚未验证过的边：检查碰撞，若有碰撞则立刻标记为无效
            if edge not in self.valid_edges:
                if not self.check_collision(node1.x, node1.y, node2.x, node2.y):
                    self.invalid_edges.add(edge)
                    return edge
        
        return None
    
    def plan(self):
        """执行LazyPRM路径规划"""
        print("开始LazyPRM路径规划...")
        print(f"起点: {self.start_pos}, 终点: {self.goal_pos}")
        print(f"采样节点数: {self.num_nodes}, 最近邻数量: {self.k_nearest}")
        
        start_time = time.time()
        
        # 阶段1: 采样节点
        self.sample_random_nodes()
        
        # 阶段2: 构建路线图（懒惰连接，不检查碰撞）
        self.build_roadmap()
        
        # 阶段3: 重复搜索和验证直到找到有效路径
        max_attempts = 50
        attempt = 0
        
        while attempt < max_attempts:
            attempt += 1
            print(f"\n尝试 {attempt}/{max_attempts}")
            
            # 搜索路径
            path, path_length = self.dijkstra_search(0, 1)  # 0是起点ID，1是终点ID
            
            if path is None:
                print("  未找到路径")
                break
            
            print(f"  找到路径，长度: {path_length:.2f}, 节点数: {len(path)}")
            
            # 验证路径
            if self.validate_path(path):
                print("  路径验证通过!")
                self.path = [self.nodes[node_id] for node_id in path]
                self.found_path = True
                break
            else:
                print("  路径验证失败，移除无效边并重新搜索")
                
                # 找到有碰撞的边
                colliding_edge = self.find_colliding_edge(path)
                if colliding_edge:
                    print(f"  移除有碰撞的边: {colliding_edge}")
                    # 把这条边加入无效边集合，Dijkstra下次搜索时会跳过它
                    self.invalid_edges.add(colliding_edge)
                else:
                    print("  没有可移除的碰撞边，停止搜索")
                    break
        
        elapsed_time = time.time() - start_time
        print(f"\n规划完成，耗时: {elapsed_time:.2f}秒")
        print(f"总尝试次数: {attempt}")
        print(f"节点总数: {len(self.nodes)}")
        print(f"有效边数: {len(self.valid_edges)}, 无效边数: {len(self.invalid_edges)}")
        
        if self.found_path:
            print(f"找到路径! 路径节点数: {len(self.path)}")
        else:
            print("未找到路径!")
            
        return self.path
    
    def extract_path(self):
        """提取路径"""
        if not self.found_path or len(self.nodes) == 0:
            return []
        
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
    
    def plot_prm_graph(self, show_path=True):
        """绘制PRM图和路径"""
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
        
        # 绘制所有边
        for edge in self.edges:
            node1 = self.nodes[edge[0]]
            node2 = self.nodes[edge[1]]
            
            # 根据边是否有效选择颜色
            edge_tuple = (min(edge[0], edge[1]), max(edge[0], edge[1]))
            if edge_tuple in self.valid_edges:
                edge_color = 'green'
                edge_alpha = 0.3
                edge_width = 0.5
            elif edge_tuple in self.invalid_edges:
                edge_color = 'red'
                edge_alpha = 0.3
                edge_width = 0.5
            else:
                edge_color = 'gray'
                edge_alpha = 0.2
                edge_width = 0.3
            
            # 绘制边
            self.ax.plot([node1.y + 0.5, node2.y + 0.5], 
                        [node1.x + 0.5, node2.x + 0.5], 
                        color=edge_color, alpha=edge_alpha, linewidth=edge_width)
        
        # 绘制所有节点
        node_x = [node.x + 0.5 for node in self.nodes]
        node_y = [node.y + 0.5 for node in self.nodes]
        self.ax.scatter(node_y, node_x, color='blue', s=10, alpha=0.6, label='PRM节点')
        
        # 绘制最终路径
        if show_path and self.path:
            path_x = [node.x + 0.5 for node in self.path]
            path_y = [node.y + 0.5 for node in self.path]
            self.ax.plot(path_y, path_x, 'r-', linewidth=4, label='最终路径')
            
            # 在路径节点上标记点
            self.ax.plot(path_y, path_x, 'ro', markersize=8, alpha=0.7, label='路径节点')
        
        # 标记起点和终点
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
        
        self.ax.set_title(f'LazyPRM路径规划结果 (节点数: {len(self.nodes)}, 边数: {len(self.edges)})', 
                         fontsize=14, fontweight='bold')
        self.ax.set_xlabel('列', fontsize=12)
        self.ax.set_ylabel('行', fontsize=12)
        
        # 添加网格线
        self.ax.grid(True, which='both', color='lightgray', linestyle='-', linewidth=0.5, alpha=0.5)
        
        # 添加图例
        self.ax.legend(loc='upper right', fontsize=10)
        
        # 添加信息文本框
        path_valid = self.verify_path() if self.path else False
        info_text = f'节点数: {len(self.nodes)}\n边数: {len(self.edges)}'
        info_text += f'\n有效边: {len(self.valid_edges)}\n无效边: {len(self.invalid_edges)}'
        if self.path:
            info_text += f'\n路径长度: {path_length:.2f}\n路径节点数: {len(self.path)}'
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
        
        self.ax.set_title(f'LazyPRM路径规划 - 最终路径 (长度: {path_length:.2f}, 验证: {"通过" if path_valid else "失败"})', 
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
        print(f"  采样节点数: {self.num_nodes}")
        print(f"  总节点数: {len(self.nodes)}")
        print(f"  边总数: {len(self.edges)}")
        print(f"  有效边数: {len(self.valid_edges)}")
        print(f"  无效边数: {len(self.invalid_edges)}")
        print(f"  规划成功率: {'是' if self.found_path else '否'}")
        
        # 整体验证
        if self.verify_path():
            print("\n路径验证: 通过")
        else:
            print("\n路径验证: 失败")

def main():
    """主函数"""
    print("=" * 60)
    print("LazyPRM路径规划演示 - 20x20栅格迷宫")
    print("=" * 60)
    
    # 设置随机种子以获得可重复的结果
    random.seed(42)
    
    # 创建LazyPRM规划器
    planner = LazyPRMPlanner(
        grid_size=20,
        start_pos=(0, 0),      # 左上角
        goal_pos=(19, 19)      # 右下角
    )
    
    # 执行路径规划
    print("\n执行LazyPRM路径规划...")
    path = planner.plan()
    
    # 显示可视化结果
    print("\n1. 显示完整PRM图和路径...")
    planner.plot_prm_graph(show_path=True)
    
    print("\n2. 显示仅路径视图...")
    planner.plot_path_only()
    
    # 在控制台打印迷宫和路径
    planner.print_maze_with_path()
    
    # 打印详细路径信息
    planner.print_path_details()
    
    # 提供交互选项
    print("\n" + "=" * 60)
    print("交互选项:")
    print("1. 重新运行规划 (相同迷宫)")
    print("2. 重新运行规划 (新迷宫)")
    print("3. 测试LazyPRM核心函数")
    print("4. 退出")
    
    while True:
        choice = input("\n请选择 (1-4): ").strip()
        
        if choice == '1':
            # 重新运行规划（相同迷宫）
            planner = LazyPRMPlanner(
                grid_size=20,
                start_pos=(0, 0),
                goal_pos=(19, 19)
            )
            # 使用相同的随机种子
            random.seed(42)
            planner.grid = np.copy(planner.grid)
            path = planner.plan()
            planner.plot_prm_graph(show_path=True)
            planner.print_maze_with_path()
            
        elif choice == '2':
            # 重新运行规划（新迷宫）
            planner = LazyPRMPlanner(
                grid_size=20,
                start_pos=(0, 0),
                goal_pos=(19, 19)
            )
            path = planner.plan()
            planner.plot_prm_graph(show_path=True)
            planner.print_maze_with_path()
            
        elif choice == '3':
            # 测试LazyPRM核心函数
            print("\n测试LazyPRM核心函数...")
            
            # 测试采样节点
            print("1. 测试sample_random_nodes:")
            test_planner = LazyPRMPlanner(grid_size=20, start_pos=(0, 0), goal_pos=(19, 19))
            test_planner.num_nodes = 10  # 测试用少量节点
            test_planner.sample_random_nodes()
            print(f"   节点数: {len(test_planner.nodes)}")
            
            # 测试构建路线图
            print("\n2. 测试build_roadmap:")
            test_planner.build_roadmap()
            print(f"   边数: {len(test_planner.edges)}")
            
            # 测试碰撞检查
            print("\n3. 测试check_collision:")
            # 选择一个自由点和一个障碍点测试
            free_point = (2.0, 2.0)
            obstacle_point = (8.5, 8.5)  # 在墙壁上
            collision_free = test_planner.check_collision(free_point[0], free_point[1], obstacle_point[0], obstacle_point[1])
            print(f"   从{free_point}到{obstacle_point}是否无碰撞: {collision_free}")
            
            # 测试Dijkstra搜索
            print("\n4. 测试dijkstra_search:")
            # 添加一个中间节点以便测试
            test_planner.nodes.append(Node(5.0, 5.0, 2))
            test_planner.nodes[0].neighbors.append((2, 5.0))
            test_planner.nodes[2].neighbors.append((0, 5.0))
            test_planner.nodes[2].neighbors.append((1, 15.0))
            test_planner.nodes[1].neighbors.append((2, 15.0))
            
            path, length = test_planner.dijkstra_search(0, 1)
            print(f"   找到路径: {path}, 长度: {length}")
            
            print("\nLazyPRM核心函数测试完成!")
            
        elif choice == '4':
            print("退出程序。")
            break
        else:
            print("无效选择，请重新输入。")

if __name__ == "__main__":
    main()