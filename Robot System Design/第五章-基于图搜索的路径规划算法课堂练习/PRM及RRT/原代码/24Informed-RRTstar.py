# -*- coding: utf-8 -*-
"""
Created on Mon Dec 22 15:37:54 2025

@author: danie
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import random
import math
import time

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
        
    def distance_to(self, other_node):
        """计算到另一个节点的欧氏距离"""
        return np.sqrt((self.x - other_node.x)**2 + (self.y - other_node.y)**2)
    
    def __eq__(self, other):
        return abs(self.x - other.x) < 1e-6 and abs(self.y - other.y) < 1e-6
    
    def __hash__(self):
        return hash((round(self.x, 5), round(self.y, 5)))
    
    def __repr__(self):
        return f"Node({self.x:.2f}, {self.y:.2f})"

class InformedRRTStarPlanner:
    """Informed-RRT*路径规划器"""
    
    def __init__(self, grid_size=20, start_pos=(0, 0), goal_pos=(19, 19)):
        """
        初始化Informed-RRT*规划器
        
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
        
        # RRT*参数
        self.max_iterations = 3000  # 最大迭代次数（比RRT略多，因为需要优化）
        self.step_size = 2.0  # 扩展步长
        self.goal_sample_rate = 0.1  # 目标采样率
        self.goal_threshold = 1.0  # 目标到达阈值
        self.search_radius = 4.0  # 重新连接搜索半径
        self.rewire_radius = 3.0  # 重新布线半径
        
        # Informed采样相关参数
        self.c_best = float('inf')  # 当前最佳路径长度
        self.found_initial_path = False  # 是否找到初始路径
        self.c_min = 0.0  # 起点到终点的直线距离（椭圆短轴）
        
        # 椭圆采样区域参数
        self.ellipse_center = None
        self.ellipse_rotation = 0.0
        self.ellipse_a = 0.0  # 长轴的一半
        self.ellipse_b = 0.0  # 短轴的一半
        
        # RRT树
        self.start_node = Node(start_pos[0], start_pos[1])
        self.goal_node = Node(goal_pos[0], goal_pos[1])
        # 目标点初始代价值为无穷大：否则“新路径代价 < goal.cost”永远不成立，永远接不上目标
        self.goal_node.cost = float('inf')
        self.nodes = [self.start_node]  # 所有节点列表
        self.path = []  # 最终路径
        self.best_path = []  # 最佳路径
        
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
    
    def get_random_node(self):
        """
        Informed-RRT*核心函数1: 获取随机节点
        
        当找到初始路径后，在椭圆区域内采样，否则在整个空间采样
        """
        if self.found_initial_path:
            # 在椭圆区域内采样
            return self.sample_in_ellipse()
        else:
            # 在整个空间随机采样（有一定概率采样目标点）
            return self.get_random_node_uninformed()
    
    def sample_in_ellipse(self):
        """
        在椭圆区域内采样
        椭圆定义：焦点为起点和终点，长轴长度为当前最佳路径长度c_best
        """
        if self.c_best == float('inf'):
            return self.get_random_node()
            
        # 计算椭圆参数
        start = np.array([self.start_node.x, self.start_node.y])
        goal = np.array([self.goal_node.x, self.goal_node.y])
        
        # 椭圆中心
        center = (start + goal) / 2.0
        
        # 焦点之间的距离
        c = np.linalg.norm(goal - start) / 2.0
        
        # 长轴的一半
        a = self.c_best / 2.0
        
        # 短轴的一半（如果c_best小于c_min，则设为一个小值）
        if a**2 - c**2 < 0:
            b = 0.1
        else:
            b = np.sqrt(a**2 - c**2)
        
        # 椭圆的旋转角度（从x轴到起点-终点向量的角度）
        dx = goal[0] - start[0]
        dy = goal[1] - start[1]
        theta = np.arctan2(dy, dx)
        
        # 在单位圆内采样
        max_attempts = 200
        for _ in range(max_attempts):
            # 在单位圆内均匀采样
            r = np.sqrt(random.random())
            phi = random.uniform(0, 2 * np.pi)
            
            # 转换为椭圆内的点（在旋转前的坐标系）
            x_unit = r * np.cos(phi)
            y_unit = r * np.sin(phi)
            
            # 缩放
            x_scaled = x_unit * a
            y_scaled = y_unit * b
            
            # 旋转
            x_rot = x_scaled * np.cos(theta) - y_scaled * np.sin(theta)
            y_rot = x_scaled * np.sin(theta) + y_scaled * np.cos(theta)
            
            # 平移
            x = center[0] + x_rot
            y = center[1] + y_rot
            
            # 检查是否在网格范围内且不在障碍物内
            if (0 <= x < self.grid_size and 0 <= y < self.grid_size and 
                not self.is_point_in_obstacle(x, y)):
                return Node(x, y)
        
        # 多次采样仍落在障碍物内（椭圆被狭窄通道“卡住”），退化为全空间采样，避免死循环
        return self.get_random_node_uninformed()

    def get_random_node_uninformed(self):
        """全空间均匀采样（不做椭圆约束），用于椭圆采样失败时的兜底"""
        if random.random() < self.goal_sample_rate:
            return Node(self.goal_node.x, self.goal_node.y)
        
        attempts = 0
        max_attempts = 100
        while attempts < max_attempts:
            x = random.uniform(0, self.grid_size - 1)
            y = random.uniform(0, self.grid_size - 1)
            if not self.is_point_in_obstacle(x, y):
                return Node(x, y)
            attempts += 1
        
        return Node(self.grid_size / 2, self.grid_size / 2)
    
    def get_nearest_node_index(self, target_node):
        """获取最近节点索引"""
        min_dist = float('inf')
        nearest_index = -1
        
        for i, node in enumerate(self.nodes):
            dist = node.distance_to(target_node)
            if dist < min_dist:
                min_dist = dist
                nearest_index = i
                
        return nearest_index
    
    def steer(self, from_node, to_node):
        """扩展节点"""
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
            
        return new_node
    
    def check_collision(self, x1, y1, x2, y2):
        """检查碰撞"""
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
    
    def find_near_nodes(self, new_node):
        """找到新节点附近的节点"""
        near_nodes = []
        for i, node in enumerate(self.nodes):
            if node.distance_to(new_node) <= self.search_radius:
                near_nodes.append(i)
        return near_nodes
    
    def choose_parent(self, new_node, near_indices):
        """为new_node选择最优父节点"""
        min_cost = float('inf')
        best_parent = None
        best_index = -1
        
        # 检查附近的节点是否能作为更好的父节点
        for i in near_indices:
            near_node = self.nodes[i]
            
            # 目标点已作为路径终点，不允许把它当作父节点（否则代价逻辑会错乱）
            if near_node is self.goal_node:
                continue
            
            # 检查路径是否无碰撞
            if self.check_collision(near_node.x, near_node.y, new_node.x, new_node.y):
                # 计算通过near_node到达new_node的代价
                cost = near_node.cost + near_node.distance_to(new_node)
                
                if cost < min_cost:
                    min_cost = cost
                    best_parent = near_node
                    best_index = i
        
        # 如果找到了更好的父节点，则更新
        if best_parent is not None:
            new_node.parent = best_parent
            new_node.cost = min_cost
            return True
        else:
            # 如果没有找到更好的父节点，使用最近的节点
            nearest_index = self.get_nearest_node_index(new_node)
            if nearest_index >= 0:
                nearest_node = self.nodes[nearest_index]
                if self.check_collision(nearest_node.x, nearest_node.y, new_node.x, new_node.y):
                    new_node.parent = nearest_node
                    new_node.cost = nearest_node.cost + nearest_node.distance_to(new_node)
                    return True
        
        return False
    
    def is_ancestor(self, ancestor, node):
        """判断ancestor是否为node的祖先（用于重布线时防止形成环）"""
        current = node
        while current is not None:
            if current is ancestor:
                return True
            current = current.parent
        return False
    
    def rewire(self, new_node, near_indices):
        """重新连接附近的节点"""
        for i in near_indices:
            near_node = self.nodes[i]
            
            # 跳过新节点自身、它的父节点以及目标点
            if near_node is new_node or near_node is new_node.parent or near_node is self.goal_node:
                continue
            
            # 如果near_node是new_node的祖先，把near_node挂到new_node下会形成环
            if self.is_ancestor(near_node, new_node):
                continue
            
            # 检查通过new_node到达near_node是否代价更小
            new_cost = new_node.cost + new_node.distance_to(near_node)
            
            if new_cost < near_node.cost:
                # 检查路径是否无碰撞
                if self.check_collision(new_node.x, new_node.y, near_node.x, near_node.y):
                    # 更新父节点和代价
                    near_node.parent = new_node
                    near_node.cost = new_cost
    
    def generate_final_course(self, goal_index):
        """生成最终路径"""
        path = []
        current_index = goal_index
        
        # 从目标节点回溯到起点
        while current_index != -1:
            path.append(self.nodes[current_index])
            # 获取父节点索引
            if self.nodes[current_index].parent is not None:
                # 查找父节点在节点列表中的索引
                parent_node = self.nodes[current_index].parent
                # 找到父节点的索引
                parent_index = -1
                for i, node in enumerate(self.nodes):
                    if node == parent_node:
                        parent_index = i
                        break
                current_index = parent_index
            else:
                current_index = -1
        
        # 反转路径，从起点到终点
        path = path[::-1]
        return path
    
    def extract_path(self):
        """提取最佳路径"""
        if not self.found_path or len(self.nodes) == 0:
            return []
        
        # 找到目标节点的索引
        goal_index = -1
        for i, node in enumerate(self.nodes):
            if node == self.goal_node or (abs(node.x - self.goal_node.x) < 1e-6 and abs(node.y - self.goal_node.y) < 1e-6):
                goal_index = i
                break
        
        if goal_index >= 0:
            self.path = self.generate_final_course(goal_index)
            # 更新最佳路径
            self.update_best_path()
        
        return self.path
    
    def update_best_path(self):
        """更新最佳路径"""
        if self.path:
            # 计算当前路径长度
            path_length = 0
            for i in range(len(self.path) - 1):
                path_length += self.path[i].distance_to(self.path[i + 1])
            
            # 如果当前路径更优，则更新最佳路径
            if path_length < self.c_best:
                self.c_best = path_length
                self.best_path = self.path.copy()
                
                # 更新椭圆参数
                start = np.array([self.start_node.x, self.start_node.y])
                goal = np.array([self.goal_node.x, self.goal_node.y])
                self.c_min = np.linalg.norm(goal - start)
                
                # 计算椭圆参数
                self.ellipse_center = (start + goal) / 2.0
                self.ellipse_rotation = np.arctan2(goal[1] - start[1], goal[0] - start[0])
                self.ellipse_a = self.c_best / 2.0
                if self.ellipse_a**2 - (self.c_min/2)**2 < 0:
                    self.ellipse_b = 0.1
                else:
                    self.ellipse_b = np.sqrt(self.ellipse_a**2 - (self.c_min/2)**2)
    
    def plan(self, display_progress=False):
        """执行Informed-RRT*路径规划"""
        print("开始Informed-RRT*路径规划...")
        print(f"起点: {self.start_pos}, 终点: {self.goal_pos}")
        print(f"最大迭代次数: {self.max_iterations}")
        
        start_time = time.time()
        
        for i in range(self.max_iterations):
            self.iteration_count += 1
            
            # 每100次迭代显示一次进度
            if display_progress and i % 100 == 0:
                print(f"  迭代进度: {i}/{self.max_iterations}, 节点数: {len(self.nodes)}, 最佳路径长度: {self.c_best:.2f}")
            
            # ========== Informed-RRT*算法核心步骤 ==========
            
            # 1. 获取随机节点（如果找到路径，在椭圆内采样）
            random_node = self.get_random_node()
            
            # 2. 获取最近节点索引
            nearest_index = self.get_nearest_node_index(random_node)
            if nearest_index < 0:
                continue
            
            nearest_node = self.nodes[nearest_index]
            
            # 3. 扩展节点
            new_node = self.steer(nearest_node, random_node)
            
            # 4. 检查碰撞
            if self.check_collision(nearest_node.x, nearest_node.y, new_node.x, new_node.y):
                # 5. 找到新节点附近的节点
                near_indices = self.find_near_nodes(new_node)
                
                # 6. 为新节点选择最优父节点
                if self.choose_parent(new_node, near_indices):
                    # 7. 添加到树中
                    self.nodes.append(new_node)
                    
                    # 8. 重新连接附近的节点
                    self.rewire(new_node, near_indices)
                    
                    # 9. 检查是否到达目标
                    dist_to_goal = new_node.distance_to(self.goal_node)
                    
                    if dist_to_goal <= self.goal_threshold:
                        # 检查最后一段是否无碰撞
                        if self.check_collision(new_node.x, new_node.y, self.goal_node.x, self.goal_node.y):
                            # 为目标节点选择父节点
                            goal_near_indices = self.find_near_nodes(self.goal_node)
                            
                            # 计算通过new_node到达goal的代价
                            new_goal_cost = new_node.cost + dist_to_goal
                            
                            # 首次连接目标，或新路径代价更低，则更新目标的父节点
                            if self.goal_node.parent is None or new_goal_cost < self.goal_node.cost:
                                self.goal_node.parent = new_node
                                self.goal_node.cost = new_goal_cost
                                
                                # 如果goal_node不在树中，则添加
                                if self.goal_node not in self.nodes:
                                    self.nodes.append(self.goal_node)
                                
                                # 重新连接goal附近的节点
                                self.rewire(self.goal_node, goal_near_indices)
                                
                                # 先置位再提取路径：extract_path内部会检查found_path
                                self.found_path = True
                                self.extract_path()
                                
                                # 只在第一次找到路径时提示
                                if not self.found_initial_path:
                                    print(f"找到初始路径! 迭代次数: {self.iteration_count}, 路径长度: {self.c_best:.2f}")
                                self.found_initial_path = True
        
        # 最终提取最佳路径
        if self.found_path:
            self.extract_path()
            print(f"规划完成! 最佳路径长度: {self.c_best:.2f}")
        
        elapsed_time = time.time() - start_time
        print(f"规划完成，耗时: {elapsed_time:.2f}秒")
        print(f"总迭代次数: {self.iteration_count}")
        print(f"节点总数: {len(self.nodes)}")
        
        if self.found_path:
            print(f"找到路径! 最佳路径节点数: {len(self.best_path)}")
        else:
            print("未找到路径!")
            
        return self.best_path if self.best_path else self.path
    
    def verify_path(self):
        """验证路径是否完全在自由空间中"""
        path_to_check = self.best_path if self.best_path else self.path
        if not path_to_check:
            print("没有路径可验证")
            return False
        
        print("验证路径中...")
        all_valid = True
        
        # 检查所有路径节点
        for i, node in enumerate(path_to_check):
            if self.is_point_in_obstacle(node.x, node.y):
                print(f"  错误：路径节点 {i} ({node.x:.1f}, {node.y:.1f}) 在障碍物内")
                all_valid = False
        
        # 检查所有路径段
        for i in range(len(path_to_check) - 1):
            node1 = path_to_check[i]
            node2 = path_to_check[i + 1]
            
            if not self.check_collision(node1.x, node1.y, node2.x, node2.y):
                print(f"  错误：路径段 {i} 到 {i+1} 与障碍物碰撞")
                all_valid = False
        
        if all_valid:
            print("  路径验证通过：所有节点和路径段都在自由空间中")
        else:
            print("  路径验证失败：发现路径在障碍物内")
        
        return all_valid
    
    def plot_ellipse(self, ax):
        """绘制椭圆采样区域"""
        if not self.found_initial_path or self.c_best == float('inf'):
            return
        
        # 绘制椭圆
        from matplotlib.patches import Ellipse
        ellipse = Ellipse(xy=(self.ellipse_center[1] + 0.5, self.ellipse_center[0] + 0.5),
                         width=2*self.ellipse_a,
                         height=2*self.ellipse_b,
                         angle=np.degrees(self.ellipse_rotation),
                         edgecolor='purple',
                         facecolor='none',
                         linestyle='--',
                         linewidth=2,
                         alpha=0.7,
                         label='采样椭圆区域')
        ax.add_patch(ellipse)
    
    def plot_rrt_tree(self, show_path=True):
        """绘制RRT树和路径"""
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
        
        # 绘制RRT树
        tree_lines = []
        for node in self.nodes:
            if node.parent:
                # 绘制树边
                line, = self.ax.plot([node.parent.y + 0.5, node.y + 0.5], 
                                    [node.parent.x + 0.5, node.x + 0.5], 
                                    'b-', alpha=0.3, linewidth=0.5)
                tree_lines.append(line)
        
        # 绘制椭圆采样区域
        if self.found_initial_path:
            self.plot_ellipse(self.ax)
        
        # 绘制最终路径（最佳路径）
        if show_path and self.best_path:
            path_x = [node.x + 0.5 for node in self.best_path]
            path_y = [node.y + 0.5 for node in self.best_path]
            self.ax.plot(path_y, path_x, 'r-', linewidth=4, label='最佳路径', zorder=10)
            
            # 在路径节点上标记点
            self.ax.plot(path_y, path_x, 'ro', markersize=6, alpha=0.7, label='路径节点', zorder=10)
            
            # 绘制当前路径（如果有的话且与最佳路径不同）
            if self.path and self.path != self.best_path:
                curr_path_x = [node.x + 0.5 for node in self.path]
                curr_path_y = [node.y + 0.5 for node in self.path]
                self.ax.plot(curr_path_y, curr_path_x, 'g--', linewidth=2, alpha=0.7, label='当前路径')
        
        # 标记起点和终点
        self.ax.add_patch(patches.Circle((self.start_pos[1] + 0.5, self.start_pos[0] + 0.5), 
                                        0.4, facecolor='green', edgecolor='darkgreen', 
                                        linewidth=3, label='起点', zorder=20))
        self.ax.add_patch(patches.Circle((self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5), 
                                        0.4, facecolor='red', edgecolor='darkred', 
                                        linewidth=3, label='终点', zorder=20))
        
        # 添加起点和终点的文本标签
        self.ax.text(self.start_pos[1] + 0.5, self.start_pos[0] + 0.5, '起点',
                    ha='center', va='center', fontsize=10, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="green", alpha=0.8), zorder=25)
        
        self.ax.text(self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5, '终点',
                    ha='center', va='center', fontsize=10, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="red", alpha=0.8), zorder=25)
        
        self.ax.set_xlim(0, self.grid_size)
        self.ax.set_ylim(0, self.grid_size)
        self.ax.set_aspect('equal')
        self.ax.invert_yaxis()
        
        title = f'Informed-RRT*路径规划结果 (迭代次数: {self.iteration_count}, 节点数: {len(self.nodes)})'
        if self.found_initial_path:
            title += f'\n最佳路径长度: {self.c_best:.2f}, 椭圆采样区域已激活'
        self.ax.set_title(title, fontsize=14, fontweight='bold')
        
        self.ax.set_xlabel('列', fontsize=12)
        self.ax.set_ylabel('行', fontsize=12)
        
        # 添加网格线
        self.ax.grid(True, which='both', color='lightgray', linestyle='-', linewidth=0.5, alpha=0.5)
        
        # 添加图例
        self.ax.legend(loc='upper right', fontsize=10)
        
        # 添加信息文本框
        path_valid = self.verify_path() if (self.best_path or self.path) else False
        info_text = f'迭代次数: {self.iteration_count}\n节点数: {len(self.nodes)}'
        if self.found_initial_path:
            info_text += f'\n椭圆采样: 激活\n最佳路径长度: {self.c_best:.2f}'
        if self.best_path:
            path_length = sum(self.best_path[i].distance_to(self.best_path[i+1]) for i in range(len(self.best_path)-1))
            info_text += f'\n路径长度: {path_length:.2f}\n路径节点数: {len(self.best_path)}'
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
        
        # 绘制椭圆采样区域
        if self.found_initial_path:
            self.plot_ellipse(self.ax)
        
        # 绘制最终路径（最佳路径）
        if self.best_path:
            path_x = [node.x + 0.5 for node in self.best_path]
            path_y = [node.y + 0.5 for node in self.best_path]
            
            # 绘制路径线
            self.ax.plot(path_y, path_x, 'r-', linewidth=4, label='最佳路径', zorder=10)
            
            # 在路径节点上标记点
            self.ax.plot(path_y, path_x, 'ro', markersize=8, alpha=0.7, label='路径节点', zorder=10)
            
            # 在关键节点上添加序号
            for i, node in enumerate(self.best_path):
                if i % max(1, len(self.best_path) // 10) == 0 or i == len(self.best_path) - 1:
                    node_color = 'red' if self.is_point_in_obstacle(node.x, node.y) else 'blue'
                    self.ax.text(node.y + 0.5, node.x + 0.5, str(i),
                                ha='center', va='center', fontsize=9, fontweight='bold',
                                color='white', 
                                bbox=dict(boxstyle="circle,pad=0.2", facecolor=node_color, alpha=0.7), zorder=15)
        
        # 标记起点和终点
        self.ax.add_patch(patches.Circle((self.start_pos[1] + 0.5, self.start_pos[0] + 0.5), 
                                        0.4, facecolor='green', edgecolor='darkgreen', 
                                        linewidth=3, label='起点', zorder=20))
        self.ax.add_patch(patches.Circle((self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5), 
                                        0.4, facecolor='red', edgecolor='darkred', 
                                        linewidth=3, label='终点', zorder=20))
        
        # 添加起点和终点的文本标签
        self.ax.text(self.start_pos[1] + 0.5, self.start_pos[0] + 0.5, '起点',
                    ha='center', va='center', fontsize=12, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="green", alpha=0.9), zorder=25)
        
        self.ax.text(self.goal_pos[1] + 0.5, self.goal_pos[0] + 0.5, '终点',
                    ha='center', va='center', fontsize=12, fontweight='bold',
                    color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="red", alpha=0.9), zorder=25)
        
        self.ax.set_xlim(0, self.grid_size)
        self.ax.set_ylim(0, self.grid_size)
        self.ax.set_aspect('equal')
        self.ax.invert_yaxis()
        
        # 计算路径长度
        path_length = self.c_best if self.found_path else 0
        
        # 验证路径
        path_valid = self.verify_path() if self.best_path else False
        
        title = f'Informed-RRT* - 最佳路径'
        if self.found_initial_path:
            title += f' (长度: {path_length:.2f}, 椭圆采样激活)'
        else:
            title += f' (长度: {path_length:.2f})'
        title += f', 验证: {"通过" if path_valid else "失败"}'
        
        self.ax.set_title(title, fontsize=14, fontweight='bold')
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
        
        # 设置最佳路径
        if self.best_path:
            for node in self.best_path[1:-1]:  # 排除起点和终点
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
        path_to_print = self.best_path if self.best_path else self.path
        if not path_to_print:
            print("没有找到路径!")
            return
        
        print("\n路径详细信息:")
        print("-" * 40)
        print(f"路径节点数: {len(path_to_print)}")
        
        # 计算路径长度
        path_length = 0
        for i in range(len(path_to_print) - 1):
            segment_length = path_to_print[i].distance_to(path_to_print[i + 1])
            path_length += segment_length
        
        print(f"路径总长度: {path_length:.2f}")
        
        # 检查每个节点是否在障碍物内
        print("\n节点检查:")
        problem_nodes = []
        for i, node in enumerate(path_to_print):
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
        print(f"  RRT树节点数: {len(self.nodes)}")
        print(f"  当前最佳路径长度: {self.c_best:.2f}")
        print(f"  椭圆采样激活: {'是' if self.found_initial_path else '否'}")
        print(f"  规划成功率: {'是' if self.found_path else '否'}")
        
        # 整体验证
        if self.verify_path():
            print("\n路径验证: 通过")
        else:
            print("\n路径验证: 失败")

def compare_algorithms():
    """比较RRT和Informed-RRT*算法"""
    import time
    
    print("=" * 60)
    print("RRT vs Informed-RRT* 算法比较")
    print("=" * 60)
    
    # 设置相同的随机种子以获得可比较的结果
    random.seed(42)
    
    # 测试次数
    num_tests = 3
    rrt_times = []
    rrt_lengths = []
    informed_times = []
    informed_lengths = []
    
    for test_num in range(num_tests):
        print(f"\n测试 {test_num + 1}/{num_tests}")
        
        # 1. 测试原始RRT算法
        print("\n1. 运行原始RRT算法...")
        random.seed(42 + test_num)  # 不同测试使用不同但可控的随机种子
        
        # 重新导入原始RRT算法（这里我们简化，实际使用时需要导入原始RRT类）
        # 注意：为了简化，我们直接使用InformedRRTStarPlanner但关闭椭圆采样
        class SimpleRRTPlanner(InformedRRTStarPlanner):
            def get_random_node(self):
                """重写为原始RRT的采样方式"""
                if random.random() < self.goal_sample_rate:
                    return Node(self.goal_node.x, self.goal_node.y)
                
                attempts = 0
                max_attempts = 100
                
                while attempts < max_attempts:
                    x = random.uniform(0, self.grid_size - 1)
                    y = random.uniform(0, self.grid_size - 1)
                    
                    if not self.is_point_in_obstacle(x, y):
                        return Node(x, y)
                    
                    attempts += 1
                
                return Node(self.grid_size / 2, self.grid_size / 2)
            
            def plan(self, display_progress=False):
                """简化版的RRT规划"""
                print("开始RRT路径规划...")
                start_time = time.time()
                
                for i in range(self.max_iterations):
                    self.iteration_count += 1
                    
                    # 获取随机节点
                    random_node = self.get_random_node()
                    
                    # 获取最近节点索引
                    nearest_index = self.get_nearest_node_index(random_node)
                    if nearest_index < 0:
                        continue
                    
                    nearest_node = self.nodes[nearest_index]
                    
                    # 扩展节点
                    new_node = self.steer(nearest_node, random_node)
                    
                    # 检查碰撞
                    if self.check_collision(nearest_node.x, nearest_node.y, new_node.x, new_node.y):
                        new_node.parent = nearest_node
                        new_node.cost = nearest_node.cost + nearest_node.distance_to(new_node)
                        
                        # 添加到树中
                        self.nodes.append(new_node)
                        
                        # 检查是否到达目标
                        dist_to_goal = self.calc_dist_to_goal(new_node)
                        
                        if dist_to_goal <= self.goal_threshold:
                            if self.check_collision(new_node.x, new_node.y, self.goal_node.x, self.goal_node.y):
                                self.goal_node.parent = new_node
                                self.goal_node.cost = new_node.cost + dist_to_goal
                                self.nodes.append(self.goal_node)
                                
                                goal_index = len(self.nodes) - 1
                                self.path = self.generate_final_course(goal_index)
                                self.found_path = True
                                break
                
                elapsed_time = time.time() - start_time
                
                # 计算路径长度
                path_length = 0
                if self.path:
                    for i in range(len(self.path) - 1):
                        path_length += self.path[i].distance_to(self.path[i + 1])
                
                return self.path, elapsed_time, path_length
            
            def calc_dist_to_goal(self, node):
                """计算到目标的距离"""
                return node.distance_to(self.goal_node)
        
        # 运行RRT
        rrt_planner = SimpleRRTPlanner(
            grid_size=20,
            start_pos=(0, 0),
            goal_pos=(19, 19)
        )
        rrt_planner.max_iterations = 2000  # RRT使用较少迭代
        
        rrt_path, rrt_time, rrt_length = rrt_planner.plan()
        rrt_times.append(rrt_time)
        if rrt_length > 0:
            rrt_lengths.append(rrt_length)
        
        print(f"  RRT结果: 时间={rrt_time:.2f}s, 路径长度={rrt_length:.2f}")
        
        # 2. 测试Informed-RRT*算法
        print("\n2. 运行Informed-RRT*算法...")
        random.seed(42 + test_num)  # 使用相同的随机种子
        
        informed_planner = InformedRRTStarPlanner(
            grid_size=20,
            start_pos=(0, 0),
            goal_pos=(19, 19)
        )
        
        informed_start = time.time()
        informed_path = informed_planner.plan(display_progress=False)
        informed_time = time.time() - informed_start
        informed_times.append(informed_time)
        
        informed_length = informed_planner.c_best if informed_planner.found_path else 0
        if informed_length > 0:
            informed_lengths.append(informed_length)
        
        print(f"  Informed-RRT*结果: 时间={informed_time:.2f}s, 最佳路径长度={informed_length:.2f}")
        
        # 3. 显示Informed-RRT*的结果
        if informed_planner.found_path:
            print("\n3. 显示Informed-RRT*结果...")
            informed_planner.plot_rrt_tree(show_path=True)
    
    # 统计比较结果
    print("\n" + "=" * 60)
    print("算法比较总结:")
    print("=" * 60)
    
    if rrt_times and rrt_lengths:
        avg_rrt_time = np.mean(rrt_times)
        avg_rrt_length = np.mean(rrt_lengths)
        print(f"RRT算法平均:")
        print(f"  时间: {avg_rrt_time:.2f}秒")
        print(f"  路径长度: {avg_rrt_length:.2f}")
    
    if informed_times and informed_lengths:
        avg_informed_time = np.mean(informed_times)
        avg_informed_length = np.mean(informed_lengths)
        print(f"\nInformed-RRT*算法平均:")
        print(f"  时间: {avg_informed_time:.2f}秒")
        print(f"  最佳路径长度: {avg_informed_length:.2f}")
        
        if rrt_lengths:
            improvement = ((avg_rrt_length - avg_informed_length) / avg_rrt_length) * 100
            print(f"\n路径长度改进: {improvement:.1f}%")
            print(f"时间增加: {((avg_informed_time - avg_rrt_time) / avg_rrt_time) * 100:.1f}%")

def main():
    """主函数"""
    print("=" * 60)
    print("Informed-RRT*路径规划演示 - 20x20栅格迷宫")
    print("=" * 60)
    
    print("\n选项:")
    print("1. 运行Informed-RRT*算法")
    print("2. 比较RRT和Informed-RRT*算法")
    
    choice = input("请选择 (1-2): ").strip()
    
    if choice == '1':
        # 设置随机种子以获得可重复的结果
        random.seed(42)
        
        # 创建Informed-RRT*规划器
        planner = InformedRRTStarPlanner(
            grid_size=20,
            start_pos=(0, 0),      # 左上角
            goal_pos=(19, 19)      # 右下角
        )
        
        # 执行路径规划
        print("\n执行Informed-RRT*路径规划...")
        path = planner.plan(display_progress=True)
        
        # 显示可视化结果
        print("\n1. 显示完整RRT树和路径...")
        planner.plot_rrt_tree(show_path=True)
        
        print("\n2. 显示仅路径视图...")
        planner.plot_path_only()
        
        # 在控制台打印迷宫和路径
        planner.print_maze_with_path()
        
        # 打印详细路径信息
        planner.print_path_details()
        
    elif choice == '2':
        compare_algorithms()
    else:
        print("无效选择！")

if __name__ == "__main__":
    main()