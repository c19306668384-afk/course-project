# -*- coding: utf-8 -*-
"""
Created on Mon Dec 22 14:35:38 2025

@author: danie
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import random
import math
import time
from collections import deque

# 解决中文显示为方块的问题：优先使用Windows自带中文字体
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'SimSun', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False  # 负号也能正常显示

class Node:
    """RRT树节点类"""
    def __init__(self, x, y):
        self.x = x  # x坐标
        self.y = y  # y坐标
        self.parent = None  # 父节点
        self.cost = 0.0  # 从起点到该节点的代价
        self.tree_id = 0  # 所属树的标识：0=起点树，1=终点树
        
    def distance_to(self, other_node):
        """计算到另一个节点的欧氏距离"""
        return np.sqrt((self.x - other_node.x)**2 + (self.y - other_node.y)**2)
    
    def __eq__(self, other):
        return abs(self.x - other.x) < 1e-6 and abs(self.y - other.y) < 1e-6
    
    def __hash__(self):
        return hash((round(self.x, 5), round(self.y, 5)))
    
    def __repr__(self):
        return f"Node({self.x:.2f}, {self.y:.2f})"

class RRTConnectPlanner:
    """RRT-Connect路径规划器"""
    
    def __init__(self, grid_size=20, start_pos=(0, 0), goal_pos=(19, 19)):
        """
        初始化RRT-Connect规划器
        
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
        
        # RRT-Connect参数
        self.max_iterations = 1000  # 最大迭代次数（比RRT少，因为双向搜索更快）
        self.step_size = 2.0  # 扩展步长
        self.goal_sample_rate = 0.1  # 目标采样率
        self.connection_threshold = 1.0  # 连接阈值
        
        # 两棵RRT树
        self.start_node = Node(start_pos[0], start_pos[1])
        self.start_node.tree_id = 0  # 起点树
        self.goal_node = Node(goal_pos[0], goal_pos[1])
        self.goal_node.tree_id = 1  # 终点树
        
        self.tree_a = [self.start_node]  # 起点树（从起点生长）
        self.tree_b = [self.goal_node]   # 终点树（从终点生长）
        
        # 连接信息
        self.connection_node_a = None  # 连接点（树A）
        self.connection_node_b = None  # 连接点（树B）
        
        # 路径
        self.path = []  # 最终路径
        self.path_a = []  # 从起点到连接点的路径
        self.path_b = []  # 从终点到连接点的路径
        
        # 可视化相关
        self.fig = None
        self.ax = None
        self.iteration_count = 0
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
    
    # ==================== RRT核心函数 ====================
    
    def get_random_node(self):
        """
        RRT核心函数1: 获取随机节点
        
        在自由空间中随机采样一个节点，有一定概率采样目标点
        
        返回:
            Node: 随机采样的节点
        """
        # 以一定概率采样目标点（目标偏置采样）
        if random.random() < self.goal_sample_rate:
            # 交替采样两棵树的目标点
            if self.iteration_count % 2 == 0:
                return Node(self.goal_node.x, self.goal_node.y)
            else:
                return Node(self.start_node.x, self.start_node.y)
        
        # 否则在自由空间中随机采样
        attempts = 0
        max_attempts = 100
        
        while attempts < max_attempts:
            x = random.uniform(0, self.grid_size - 1)
            y = random.uniform(0, self.grid_size - 1)
            
            # 确保采样点不在障碍物上
            if not self.is_point_in_obstacle(x, y):
                return Node(x, y)
            
            attempts += 1
        
        # 如果多次尝试都找不到自由点，返回一个默认点
        return Node(self.grid_size / 2, self.grid_size / 2)
    
    def get_nearest_node_index(self, tree, target_node):
        """
        RRT核心函数2: 获取最近节点索引
        
        在指定树中找到离目标节点最近的节点的索引
        
        参数:
            tree: 要搜索的树
            target_node: 目标节点
            
        返回:
            int: 最近节点在树中的索引
        """
        min_dist = float('inf')
        nearest_index = -1
        
        for i, node in enumerate(tree):
            dist = node.distance_to(target_node)
            if dist < min_dist:
                min_dist = dist
                nearest_index = i
                
        return nearest_index
    
    def steer(self, from_node, to_node):
        """
        RRT核心函数3: 扩展节点
        
        从from_node向to_node方向扩展一步，步长由self.step_size控制
        
        参数:
            from_node: 起始节点
            to_node: 目标节点
            
        返回:
            Node: 扩展后的新节点
        """
        # 计算方向向量
        dx = to_node.x - from_node.x
        dy = to_node.y - from_node.y
        dist = np.sqrt(dx**2 + dy**2)
        
        # 如果距离小于步长，直接返回目标节点
        if dist <= self.step_size:
            new_node = Node(to_node.x, to_node.y)
        else:
            # 否则按步长扩展
            new_node = Node(
                from_node.x + dx / dist * self.step_size,
                from_node.y + dy / dist * self.step_size
            )
            
        # 继承树标识
        new_node.tree_id = from_node.tree_id
        return new_node
    
    def check_collision(self, x1, y1, x2, y2):
        """
        RRT核心函数4: 检查碰撞
        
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
    
    def generate_final_course(self, node_a, node_b):
        """
        RRT核心函数5: 生成最终路径
        
        从连接点回溯生成最终路径
        
        参数:
            node_a: 树A的连接节点
            node_b: 树B的连接节点
            
        返回:
            list: 从起点到终点的路径节点列表
        """
        # 从node_a回溯到起点
        path_from_start = []
        current = node_a
        while current is not None:
            path_from_start.append(current)
            current = current.parent
        path_from_start.reverse()  # 从起点到连接点
        
        # 从node_b回溯到终点
        path_to_goal = []
        current = node_b
        while current is not None:
            path_to_goal.append(current)
            current = current.parent
        
        # 合并路径
        full_path = path_from_start + path_to_goal
        return full_path
    
    def calc_dist_to_goal(self, node, goal_node):
        """
        RRT核心函数6: 计算到目标的距离
        
        计算给定节点到目标节点的欧氏距离
        
        参数:
            node: 当前节点
            goal_node: 目标节点
            
        返回:
            float: 到目标节点的距离
        """
        return node.distance_to(goal_node)
    
    # ==================== RRT-Connect特有函数 ====================
    
    def extend(self, tree, target_node):
        """
        RRT-Connect扩展函数
        
        尝试从树向目标节点扩展
        
        参数:
            tree: 要扩展的树
            target_node: 目标节点
            
        返回:
            tuple: (新节点, 扩展状态)
                  扩展状态: "trapped"=无法扩展, "advanced"=扩展成功, "reached"=到达目标
        """
        # 找到最近节点
        nearest_index = self.get_nearest_node_index(tree, target_node)
        if nearest_index < 0:
            return None, "trapped"
        
        nearest_node = tree[nearest_index]
        
        # 扩展新节点
        new_node = self.steer(nearest_node, target_node)
        
        # 检查碰撞
        if self.check_collision(nearest_node.x, nearest_node.y, new_node.x, new_node.y):
            # 设置父节点
            new_node.parent = nearest_node
            new_node.cost = nearest_node.cost + nearest_node.distance_to(new_node)
            
            # 添加到树中
            tree.append(new_node)
            
            # 检查是否到达目标（距离小于步长）
            if new_node.distance_to(target_node) < self.step_size:
                return new_node, "reached"
            else:
                return new_node, "advanced"
        else:
            return None, "trapped"
    
    def connect(self, tree, target_node):
        """
        RRT-Connect连接函数
        
        尝试从树向目标节点连续扩展，直到无法扩展或到达目标
        
        参数:
            tree: 要扩展的树
            target_node: 目标节点
            
        返回:
            tuple: (新节点, 连接状态)
                  连接状态: "trapped"=无法连接, "advanced"=部分扩展, "reached"=到达目标
        """
        status = "advanced"
        
        while status == "advanced":
            new_node, status = self.extend(tree, target_node)
            if status == "reached":
                return new_node, "reached"
        
        if status == "trapped":
            return None, "trapped"
        
        return new_node, status
    
    def try_connect_trees(self, tree_a, tree_b):
        """
        尝试连接两棵树
        
        参数:
            tree_a: 树A
            tree_b: 树B
            
        返回:
            bool: 如果连接成功返回True，否则返回False
        """
        # 从树B中随机选择一个节点作为目标
        if not tree_b:
            return False
        
        random_target = random.choice(tree_b)
        
        # 尝试从树A向这个目标连接
        new_node, status = self.connect(tree_a, random_target)
        
        if status == "reached":
            # 找到树B中离新节点最近的节点
            nearest_index = self.get_nearest_node_index(tree_b, new_node)
            if nearest_index >= 0:
                nearest_node_b = tree_b[nearest_index]
                
                # 检查最后一段是否无碰撞
                if self.check_collision(new_node.x, new_node.y, nearest_node_b.x, nearest_node_b.y):
                    # 统一记录为：connection_node_a属于起点树，connection_node_b属于终点树。
                    # 否则按奇偶迭代交替扩展时，路径会被拼成“终点→起点”的反向顺序。
                    if tree_a is self.tree_a:
                        self.connection_node_a = new_node
                        self.connection_node_b = nearest_node_b
                    else:
                        self.connection_node_a = nearest_node_b
                        self.connection_node_b = new_node
                    return True
        
        return False
    
    # ==================== 辅助函数 ====================
    
    def is_collision_free(self, x1, y1, x2, y2):
        """
        检查从(x1,y1)到(x2,y2)的线段是否与障碍物碰撞
        (check_collision的别名，保持向后兼容)
        """
        return self.check_collision(x1, y1, x2, y2)
    
    def get_all_nodes(self):
        """获取所有节点（两棵树合并）"""
        return self.tree_a + self.tree_b
    
    def plan(self, display_progress=False):
        """
        执行RRT-Connect路径规划
        
        参数:
            display_progress: 是否显示规划进度
            
        返回:
            list: 路径节点列表，如果没有找到路径返回空列表
        """
        print("开始RRT-Connect路径规划...")
        print(f"起点: {self.start_pos}, 终点: {self.goal_pos}")
        print(f"最大迭代次数: {self.max_iterations}")
        print(f"双向搜索：树A({len(self.tree_a)}节点) 和 树B({len(self.tree_b)}节点)")
        
        start_time = time.time()
        
        for i in range(self.max_iterations):
            self.iteration_count += 1
            
            # 每100次迭代显示一次进度
            if display_progress and i % 100 == 0:
                print(f"  迭代进度: {i}/{self.max_iterations}, 树A节点: {len(self.tree_a)}, 树B节点: {len(self.tree_b)}")
            
            # ========== RRT-Connect算法核心步骤 ==========
            
            # 1. 获取随机节点
            random_node = self.get_random_node()
            
            # 2. 交替扩展两棵树
            if i % 2 == 0:
                # 从树A向随机节点扩展
                new_node_a, status_a = self.extend(self.tree_a, random_node)
                
                if status_a != "trapped" and new_node_a is not None:
                    # 尝试从树B向新节点连接
                    if self.try_connect_trees(self.tree_b, self.tree_a):
                        self.found_path = True
                        print(f"找到路径! 迭代次数: {self.iteration_count}")
                        break
            else:
                # 从树B向随机节点扩展
                new_node_b, status_b = self.extend(self.tree_b, random_node)
                
                if status_b != "trapped" and new_node_b is not None:
                    # 尝试从树A向新节点连接
                    if self.try_connect_trees(self.tree_a, self.tree_b):
                        self.found_path = True
                        print(f"找到路径! 迭代次数: {self.iteration_count}")
                        break
        
        # 如果达到最大迭代次数但未找到路径
        if not self.found_path:
            print(f"达到最大迭代次数({self.max_iterations})，但未找到路径")
        
        # 提取路径
        if self.found_path:
            self.extract_path()
            
        elapsed_time = time.time() - start_time
        print(f"规划完成，耗时: {elapsed_time:.2f}秒")
        print(f"总迭代次数: {self.iteration_count}")
        print(f"树A节点数: {len(self.tree_a)}")
        print(f"树B节点数: {len(self.tree_b)}")
        print(f"总节点数: {len(self.tree_a) + len(self.tree_b)}")
        
        if self.found_path:
            print(f"找到路径! 路径节点数: {len(self.path)}")
            print(f"连接点A: ({self.connection_node_a.x:.2f}, {self.connection_node_a.y:.2f})")
            print(f"连接点B: ({self.connection_node_b.x:.2f}, {self.connection_node_b.y:.2f})")
        else:
            print("未找到路径!")
            
        return self.path
    
    def extract_path(self):
        """
        提取路径
        """
        if not self.found_path or self.connection_node_a is None or self.connection_node_b is None:
            return []
        
        # 生成完整路径
        self.path = self.generate_final_course(self.connection_node_a, self.connection_node_b)
        
        # 分离两棵树的路径（用于可视化）
        self.path_a = []
        current = self.connection_node_a
        while current is not None:
            self.path_a.append(current)
            current = current.parent
        self.path_a.reverse()
        
        self.path_b = []
        current = self.connection_node_b
        while current is not None:
            self.path_b.append(current)
            current = current.parent
        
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
    
    def plot_rrt_trees(self, show_path=True):
        """绘制RRT-Connect两棵树和路径"""
        self.fig, self.ax = plt.subplots(figsize=(14, 14))
        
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
        
        # 绘制树A（起点树）- 用蓝色
        for node in self.tree_a:
            if node.parent:
                line, = self.ax.plot([node.parent.y + 0.5, node.y + 0.5], 
                                    [node.parent.x + 0.5, node.x + 0.5], 
                                    'b-', alpha=0.5, linewidth=0.8, label='起点树' if node == self.tree_a[1] else "")
        
        # 绘制树B（终点树）- 用绿色
        for node in self.tree_b:
            if node.parent:
                line, = self.ax.plot([node.parent.y + 0.5, node.y + 0.5], 
                                    [node.parent.x + 0.5, node.x + 0.5], 
                                    'g-', alpha=0.5, linewidth=0.8, label='终点树' if node == self.tree_b[1] else "")
        
        # 绘制最终路径
        if show_path and self.path:
            path_x = [node.x + 0.5 for node in self.path]
            path_y = [node.y + 0.5 for node in self.path]
            self.ax.plot(path_y, path_x, 'r-', linewidth=4, label='最终路径')
            
            # 在路径节点上标记点
            self.ax.plot(path_y, path_x, 'ro', markersize=6, alpha=0.7, label='路径节点')
        
        # 标记连接点
        if self.connection_node_a and self.connection_node_b:
            # 连接点A
            self.ax.plot(self.connection_node_a.y + 0.5, self.connection_node_a.x + 0.5, 
                        'yo', markersize=10, markeredgecolor='black', linewidth=2, label='连接点A')
            # 连接点B
            self.ax.plot(self.connection_node_b.y + 0.5, self.connection_node_b.x + 0.5, 
                        'mo', markersize=10, markeredgecolor='black', linewidth=2, label='连接点B')
            # 连接线
            self.ax.plot([self.connection_node_a.y + 0.5, self.connection_node_b.y + 0.5],
                        [self.connection_node_a.x + 0.5, self.connection_node_b.x + 0.5],
                        'y--', linewidth=2, alpha=0.8, label='连接线')
        
        # 标记起点和终点
        self.ax.add_patch(patches.Circle((self.start_pos[1] + 0.5, self.start_pos[0] + 0.5), 
                                        0.4, facecolor='blue', edgecolor='darkblue', 
                                        linewidth=3, label='起点'))
        self.ax.add_patch(patches.Circle((self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5), 
                                        0.4, facecolor='green', edgecolor='darkgreen', 
                                        linewidth=3, label='终点'))
        
        # 添加起点和终点的文本标签
        self.ax.text(self.start_pos[1] + 0.5, self.start_pos[0] + 0.5, '起点',
                    ha='center', va='center', fontsize=10, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="blue", alpha=0.8))
        
        self.ax.text(self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5, '终点',
                    ha='center', va='center', fontsize=10, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="green", alpha=0.8))
        
        self.ax.set_xlim(0, self.grid_size)
        self.ax.set_ylim(0, self.grid_size)
        self.ax.set_aspect('equal')
        self.ax.invert_yaxis()
        self.ax.set_title(f'RRT-Connect路径规划结果 (迭代次数: {self.iteration_count})', 
                         fontsize=16, fontweight='bold')
        self.ax.set_xlabel('列', fontsize=12)
        self.ax.set_ylabel('行', fontsize=12)
        
        # 添加网格线
        self.ax.grid(True, which='both', color='lightgray', linestyle='-', linewidth=0.5, alpha=0.5)
        
        # 添加图例
        self.ax.legend(loc='upper right', fontsize=10, ncol=2)
        
        # 添加信息文本框
        path_valid = self.verify_path() if self.path else False
        info_text = f'迭代次数: {self.iteration_count}\n树A节点: {len(self.tree_a)}\n树B节点: {len(self.tree_b)}'
        if self.path:
            path_length = sum(self.path[i].distance_to(self.path[i+1]) for i in range(len(self.path)-1))
            info_text += f'\n路径长度: {path_length:.2f}\n路径节点: {len(self.path)}'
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
            
            # 标记连接点
            if self.connection_node_a and self.connection_node_b:
                # 连接点
                self.ax.plot(self.connection_node_a.y + 0.5, self.connection_node_a.x + 0.5, 
                            'yo', markersize=12, markeredgecolor='black', linewidth=2, label='连接点A')
                self.ax.plot(self.connection_node_b.y + 0.5, self.connection_node_b.x + 0.5, 
                            'mo', markersize=12, markeredgecolor='black', linewidth=2, label='连接点B')
            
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
                                        0.4, facecolor='blue', edgecolor='darkblue', 
                                        linewidth=3, label='起点'))
        self.ax.add_patch(patches.Circle((self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5), 
                                        0.4, facecolor='green', edgecolor='darkgreen', 
                                        linewidth=3, label='终点'))
        
        # 添加起点和终点的文本标签
        self.ax.text(self.start_pos[1] + 0.5, self.start_pos[0] + 0.5, '起点',
                    ha='center', va='center', fontsize=12, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="blue", alpha=0.9))
        
        self.ax.text(self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5, '终点',
                    ha='center', va='center', fontsize=12, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="green", alpha=0.9))
        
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
        
        self.ax.set_title(f'RRT-Connect最终路径 (长度: {path_length:.2f}, 验证: {"通过" if path_valid else "失败"})', 
                         fontsize=14, fontweight='bold')
        self.ax.set_xlabel('列', fontsize=12)
        self.ax.set_ylabel('行', fontsize=12)
        
        # 添加图例
        self.ax.legend(loc='upper right', fontsize=10)
        
        plt.tight_layout()
        plt.show()
    
    def plot_comparison(self):
        """绘制对比图：两棵树 vs 最终路径"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(20, 10))
        
        # 左侧：两棵RRT树
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if self.grid[i, j] == 1:  # 障碍物
                    ax1.add_patch(patches.Rectangle((j, i), 1, 1, 
                                                    facecolor='black', 
                                                    edgecolor='gray'))
                else:  # 自由空间
                    ax1.add_patch(patches.Rectangle((j, i), 1, 1, 
                                                    facecolor='white', 
                                                    edgecolor='gray'))
        
        # 绘制树A（蓝色）
        for node in self.tree_a:
            if node.parent:
                ax1.plot([node.parent.y + 0.5, node.y + 0.5], 
                        [node.parent.x + 0.5, node.x + 0.5], 
                        'b-', alpha=0.3, linewidth=0.5)
        
        # 绘制树B（绿色）
        for node in self.tree_b:
            if node.parent:
                ax1.plot([node.parent.y + 0.5, node.y + 0.5], 
                        [node.parent.x + 0.5, node.x + 0.5], 
                        'g-', alpha=0.3, linewidth=0.5)
        
        # 标记起点和终点
        ax1.add_patch(patches.Circle((self.start_pos[1] + 0.5, self.start_pos[0] + 0.5), 
                                     0.4, facecolor='blue', edgecolor='darkblue', linewidth=2))
        ax1.add_patch(patches.Circle((self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5), 
                                     0.4, facecolor='green', edgecolor='darkgreen', linewidth=2))
        
        ax1.set_xlim(0, self.grid_size)
        ax1.set_ylim(0, self.grid_size)
        ax1.set_aspect('equal')
        ax1.invert_yaxis()
        ax1.set_title(f'RRT-Connect双树搜索 (树A: {len(self.tree_a)}节点, 树B: {len(self.tree_b)}节点)', 
                     fontsize=14, fontweight='bold')
        ax1.set_xlabel('列', fontsize=12)
        ax1.set_ylabel('行', fontsize=12)
        
        # 右侧：最终路径
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if self.grid[i, j] == 1:  # 障碍物
                    ax2.add_patch(patches.Rectangle((j, i), 1, 1, 
                                                    facecolor='black', 
                                                    edgecolor='gray'))
                else:  # 自由空间
                    ax2.add_patch(patches.Rectangle((j, i), 1, 1, 
                                                    facecolor='white', 
                                                    edgecolor='gray'))
        
        # 绘制最终路径
        if self.path:
            path_x = [node.x + 0.5 for node in self.path]
            path_y = [node.y + 0.5 for node in self.path]
            ax2.plot(path_y, path_x, 'r-', linewidth=4)
            ax2.plot(path_y, path_x, 'ro', markersize=6, alpha=0.7)
            
            # 标记连接点
            if self.connection_node_a and self.connection_node_b:
                ax2.plot(self.connection_node_a.y + 0.5, self.connection_node_a.x + 0.5, 
                        'yo', markersize=10, markeredgecolor='black', linewidth=2)
                ax2.plot(self.connection_node_b.y + 0.5, self.connection_node_b.x + 0.5, 
                        'mo', markersize=10, markeredgecolor='black', linewidth=2)
        
        # 标记起点和终点
        ax2.add_patch(patches.Circle((self.start_pos[1] + 0.5, self.start_pos[0] + 0.5), 
                                     0.4, facecolor='blue', edgecolor='darkblue', linewidth=2))
        ax2.add_patch(patches.Circle((self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5), 
                                     0.4, facecolor='green', edgecolor='darkgreen', linewidth=2))
        
        ax2.set_xlim(0, self.grid_size)
        ax2.set_ylim(0, self.grid_size)
        ax2.set_aspect('equal')
        ax2.invert_yaxis()
        
        # 计算路径长度
        path_length = 0
        if self.path:
            for i in range(len(self.path) - 1):
                path_length += self.path[i].distance_to(self.path[i + 1])
        
        ax2.set_title(f'最终路径 (长度: {path_length:.2f}, 节点数: {len(self.path)})', 
                     fontsize=14, fontweight='bold')
        ax2.set_xlabel('列', fontsize=12)
        ax2.set_ylabel('行', fontsize=12)
        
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
        print(f"  总迭代次数: {self.iteration_count}")
        print(f"  树A节点数: {len(self.tree_a)}")
        print(f"  树B节点数: {len(self.tree_b)}")
        print(f"  总节点数: {len(self.tree_a) + len(self.tree_b)}")
        print(f"  规划成功率: {'是' if self.found_path else '否'}")
        
        if self.connection_node_a and self.connection_node_b:
            print(f"  连接点A: ({self.connection_node_a.x:.2f}, {self.connection_node_a.y:.2f})")
            print(f"  连接点B: ({self.connection_node_b.x:.2f}, {self.connection_node_b.y:.2f})")
        
        # 整体验证
        if self.verify_path():
            print("\n路径验证: 通过")
        else:
            print("\n路径验证: 失败")

def main():
    """主函数"""
    print("=" * 60)
    print("RRT-Connect路径规划演示 - 20x20栅格迷宫")
    print("=" * 60)
    
    # 设置随机种子以获得可重复的结果
    random.seed(42)
    
    # 创建RRT-Connect规划器
    planner = RRTConnectPlanner(
        grid_size=20,
        start_pos=(0, 0),      # 左上角
        goal_pos=(19, 19)      # 右下角
    )
    
    # 执行路径规划
    print("\n执行RRT-Connect路径规划...")
    path = planner.plan(display_progress=True)
    
    # 显示多种可视化结果
    print("\n1. 显示完整RRT-Connect树和路径...")
    planner.plot_rrt_trees(show_path=True)
    
    print("\n2. 显示仅路径视图...")
    planner.plot_path_only()
    
    print("\n3. 显示对比视图 (双树 vs 最终路径)...")
    planner.plot_comparison()
    
    # 在控制台打印迷宫和路径
    planner.print_maze_with_path()
    
    # 打印详细路径信息
    planner.print_path_details()
    
    # 提供交互选项
    print("\n" + "=" * 60)
    print("交互选项:")
    print("1. 重新运行规划 (相同迷宫)")
    print("2. 重新运行规划 (新迷宫)")
    print("3. 与RRT算法对比")
    print("4. 测试RRT-Connect核心函数")
    print("5. 退出")
    
    while True:
        choice = input("\n请选择 (1-5): ").strip()
        
        if choice == '1':
            # 重新运行规划（相同迷宫）
            planner = RRTConnectPlanner(
                grid_size=20,
                start_pos=(0, 0),
                goal_pos=(19, 19)
            )
            # 使用相同的随机种子
            random.seed(42)
            planner.grid = np.copy(planner.grid)
            path = planner.plan(display_progress=True)
            planner.plot_rrt_trees(show_path=True)
            planner.print_maze_with_path()
            
        elif choice == '2':
            # 重新运行规划（新迷宫）
            planner = RRTConnectPlanner(
                grid_size=20,
                start_pos=(0, 0),
                goal_pos=(19, 19)
            )
            path = planner.plan(display_progress=True)
            planner.plot_rrt_trees(show_path=True)
            planner.print_maze_with_path()
            
        elif choice == '3':
            # 与RRT算法对比
            print("\n与RRT算法对比:")
            print("-" * 40)
            
            # 运行RRT算法
            from copy import deepcopy
            import time
            
            # 创建相同的迷宫
            test_grid = deepcopy(planner.grid)
            
            # RRT算法
            print("运行RRT算法...")
            rrt_start_time = time.time()
            
            class SimpleRRT:
                """简化的RRT算法用于对比"""
                def __init__(self, grid, start, goal):
                    self.grid = grid
                    self.start_node = Node(start[0], start[1])
                    self.goal_node = Node(goal[0], goal[1])
                    self.nodes = [self.start_node]
                    self.path = []
                    self.found = False
                    
                def plan(self, max_iter=2000):
                    for i in range(max_iter):
                        # 随机采样
                        if random.random() < 0.1:
                            rand_node = Node(self.goal_node.x, self.goal_node.y)
                        else:
                            rand_node = Node(random.uniform(0, 19), random.uniform(0, 19))
                        
                        # 找最近节点
                        nearest = min(self.nodes, key=lambda n: n.distance_to(rand_node))
                        
                        # 扩展
                        new_node = planner.steer(nearest, rand_node)
                        
                        # 碰撞检查
                        if planner.check_collision(nearest.x, nearest.y, new_node.x, new_node.y):
                            new_node.parent = nearest
                            self.nodes.append(new_node)
                            
                            # 检查是否到达目标
                            if new_node.distance_to(self.goal_node) < 1.0:
                                if planner.check_collision(new_node.x, new_node.y, self.goal_node.x, self.goal_node.y):
                                    self.goal_node.parent = new_node
                                    self.nodes.append(self.goal_node)
                                    self.found = True
                                    return i
            
            rrt_planner = SimpleRRT(test_grid, (0, 0), (19, 19))
            rrt_iterations = rrt_planner.plan(2000)
            rrt_time = time.time() - rrt_start_time
            
            print(f"RRT算法结果:")
            print(f"  是否找到路径: {'是' if rrt_planner.found else '否'}")
            print(f"  迭代次数: {rrt_iterations if rrt_planner.found else '未找到'}")
            print(f"  节点数: {len(rrt_planner.nodes)}")
            print(f"  耗时: {rrt_time:.2f}秒")
            
            print(f"\nRRT-Connect算法结果:")
            print(f"  是否找到路径: {'是' if planner.found_path else '否'}")
            print(f"  迭代次数: {planner.iteration_count}")
            print(f"  总节点数: {len(planner.tree_a) + len(planner.tree_b)}")
            print(f"  树A节点: {len(planner.tree_a)}")
            print(f"  树B节点: {len(planner.tree_b)}")
            
        elif choice == '4':
            # 测试RRT-Connect核心函数
            print("\n测试RRT-Connect核心函数...")
            
            # 测试extend函数
            print("1. 测试extend函数:")
            test_node = Node(5, 5)
            new_node, status = planner.extend(planner.tree_a, test_node)
            print(f"   扩展状态: {status}")
            if new_node:
                print(f"   新节点: ({new_node.x:.2f}, {new_node.y:.2f})")
            
            # 测试connect函数
            print("\n2. 测试connect函数:")
            test_target = Node(10, 10)
            conn_node, conn_status = planner.connect(planner.tree_b, test_target)
            print(f"   连接状态: {conn_status}")
            if conn_node:
                print(f"   连接节点: ({conn_node.x:.2f}, {conn_node.y:.2f})")
            
            # 测试try_connect_trees函数
            print("\n3. 测试try_connect_trees函数:")
            connected = planner.try_connect_trees(planner.tree_a, planner.tree_b)
            print(f"   树连接结果: {'成功' if connected else '失败'}")
            
            print("\nRRT-Connect核心函数测试完成!")
            
        elif choice == '5':
            print("退出程序。")
            break
        else:
            print("无效选择，请重新输入。")

if __name__ == "__main__":
    main()