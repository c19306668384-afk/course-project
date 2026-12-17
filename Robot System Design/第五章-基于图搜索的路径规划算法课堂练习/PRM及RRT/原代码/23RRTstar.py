# -*- coding: utf-8 -*-
"""
Created on Mon Dec 22 15:56:47 2025
@author: danie
RRT* 修复版：修复半径公式、递归栈溢出、交互菜单bug、采样兜底等问题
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
    """RRT*树节点类"""
    def __init__(self, x, y):
        self.x = x  # x: 行坐标 (row)
        self.y = y  # y: 列坐标 (col)
        self.parent = None
        self.cost = 0.0  # 从起点到该节点的代价
        self.children = []  # 子节点列表（用于RRT*重布线）

    def distance_to(self, other_node):
        """计算到另一个节点的欧氏距离"""
        return np.sqrt((self.x - other_node.x)**2 + (self.y - other_node.y)**2)

    def __eq__(self, other):
        if not isinstance(other, Node):
            return False
        return abs(self.x - other.x) < 1e-6 and abs(self.y - other.y) < 1e-6

    def __hash__(self):
        return hash((round(self.x, 5), round(self.y, 5)))

    def __repr__(self):
        return f"Node({self.x:.2f}, {self.y:.2f})"


class RRTStarPlanner:
    """RRT*路径规划器（渐近最优）"""
    def __init__(self, grid_size=20, start_pos=(0, 0), goal_pos=(19, 19)):
        self.grid_size = grid_size
        self.start_pos = start_pos
        self.goal_pos = goal_pos

        # 创建迷宫栅格 (0=自由, 1=障碍)
        self.grid = self.create_maze()

        # RRT*参数
        self.max_iterations = 3000
        self.step_size = 2.0
        self.goal_sample_rate = 0.1
        self.goal_threshold = 1.0
        self.r_max = 5.0          # 统一：最大搜索半径（替代原来两个重复参数）
        self.gamma = 5.0          # RRT*渐近最优系数

        # RRT*树
        self.start_node = Node(start_pos[0], start_pos[1])
        self.goal_node = Node(goal_pos[0], goal_pos[1])
        self.nodes = [self.start_node]
        self.path = []
        self.best_path_cost = float('inf')
        self.best_goal_node = None
        self.cost_history = []
        self.found_path = False

        # 可视化相关
        self.fig = None
        self.ax = None
        self.iteration_count = 0

    def create_maze(self):
        """创建20x20迷宫"""
        grid = np.zeros((self.grid_size, self.grid_size))

        # 随机障碍物，避开起点终点
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if (i, j) != self.start_pos and (i, j) != self.goal_pos:
                    if random.random() < 0.2:
                        grid[i, j] = 1

        # 起点终点周围清空障碍
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                nr, nc = self.start_pos[0] + dx, self.start_pos[1] + dy
                if 0 <= nr < self.grid_size and 0 <= nc < self.grid_size:
                    grid[nr, nc] = 0
                nr, nc = self.goal_pos[0] + dx, self.goal_pos[1] + dy
                if 0 <= nr < self.grid_size and 0 <= nc < self.grid_size:
                    grid[nr, nc] = 0

        # 固定墙壁
        for i in range(5, 15):
            grid[i, 8] = 1
            grid[i, 12] = 1
        for j in range(5, 15):
            grid[8, j] = 1
            grid[12, j] = 1
        for i in range(2, 8):
            grid[i, 15] = 1
        for j in range(10, 16):
            grid[15, j] = 1
        return grid

    def is_point_in_obstacle(self, x, y):
        """
        检查点是否在障碍物内
        x: row, y: col
        格心坐标 +0.5 -> 栅格索引
        """
        row = int(math.floor(x + 0.5))
        col = int(math.floor(y + 0.5))
        if row < 0 or row >= self.grid_size or col < 0 or col >= self.grid_size:
            return True
        return self.grid[row, col] == 1

    def get_random_node(self):
        """目标偏置采样，采样失败兜底处理"""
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

        # 兜底中点，额外校验碰撞；如果中点也在障碍，返回None表示本次采样作废
        mx = self.grid_size / 2
        my = self.grid_size / 2
        if not self.is_point_in_obstacle(mx, my):
            print("警告：多次尝试未找到自由空间点，返回中点")
            return Node(mx, my)
        else:
            print("警告：采样耗尽，兜底中点也在障碍内，本次采样丢弃")
            return None

    def get_nearest_node_index(self, target_node):
        """暴力查找最近节点索引 O(n)"""
        min_dist = float('inf')
        nearest_index = -1
        for i, node in enumerate(self.nodes):
            dist = node.distance_to(target_node)
            if dist < min_dist:
                min_dist = dist
                nearest_index = i
        return nearest_index

    def steer(self, from_node, to_node):
        """从from_node向to_node扩展step_size步长"""
        dx = to_node.x - from_node.x
        dy = to_node.y - from_node.y
        dist = np.sqrt(dx**2 + dy**2)
        if dist <= self.step_size:
            return Node(to_node.x, to_node.y)
        else:
            return Node(
                from_node.x + dx / dist * self.step_size,
                from_node.y + dy / dist * self.step_size
            )

    def check_collision(self, x1, y1, x2, y2):
        """Amanatides-Woo 精确线段栅格碰撞检测（保留你原版）"""
        if self.is_point_in_obstacle(x1, y1) or self.is_point_in_obstacle(x2, y2):
            return False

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
        """RRT*标准渐近半径，返回附近节点索引列表"""
        n = len(self.nodes)
        dim = 2
        if n <= 1:
            return []
        # 标准公式 r = gamma * (log(n)/n)^(1/dim)
        r = self.gamma * (math.log(n) / n) ** (1.0 / dim)
        r = min(r, self.r_max)
        near_indices = []
        for i, node in enumerate(self.nodes):
            if node.distance_to(new_node) <= r:
                near_indices.append(i)
        return near_indices

    def choose_parent(self, new_node, near_indices):
        """从邻近节点选代价最小的无碰撞父节点"""
        min_cost = float('inf')
        best_parent = None
        for i in near_indices:
            near_node = self.nodes[i]
            if self.check_collision(near_node.x, near_node.y, new_node.x, new_node.y):
                cost = near_node.cost + near_node.distance_to(new_node)
                if cost < min_cost:
                    min_cost = cost
                    best_parent = near_node
        return best_parent, min_cost

    def rewire(self, new_node, near_indices):
        """重布线：用new_node优化附近节点；去掉递归，子节点代价更新单独BFS"""
        for i in near_indices:
            near_node = self.nodes[i]
            if near_node is new_node:
                continue
            if near_node.parent is new_node:
                continue
            if self.check_collision(new_node.x, new_node.y, near_node.x, near_node.y):
                new_cost = new_node.cost + new_node.distance_to(near_node)
                if new_cost < near_node.cost:
                    # 从旧父节点移除
                    old_parent = near_node.parent
                    if old_parent is not None and near_node in old_parent.children:
                        old_parent.children.remove(near_node)
                    # 设置新父
                    near_node.parent = new_node
                    near_node.cost = new_cost
                    new_node.children.append(near_node)
                    # BFS迭代更新所有后代代价
                    self.update_children_cost_bfs(near_node)

    def update_children_cost_bfs(self, start_node):
        """BFS迭代更新子节点代价，替代递归，防止RecursionError"""
        queue = [start_node]
        while queue:
            u = queue.pop(0)
            for v in u.children:
                v.cost = u.cost + u.distance_to(v)
                queue.append(v)

    def check_goal_connection(self, new_node):
        """检查是否可以连接到目标，更新最优路径"""
        dist_to_goal = new_node.distance_to(self.goal_node)
        if dist_to_goal <= self.goal_threshold:
            if self.check_collision(new_node.x, new_node.y, self.goal_node.x, self.goal_node.y):
                new_cost = new_node.cost + dist_to_goal
                if new_cost < self.best_path_cost:
                    self.best_path_cost = new_cost
                    self.best_goal_node = new_node
                    self.found_path = True
                    self.cost_history.append((self.iteration_count, new_cost))
                    print(f"找到新路径! 代价: {self.best_path_cost:.2f}, 迭代次数: {self.iteration_count}")

    def generate_final_course(self):
        """回溯生成路径"""
        if not self.best_goal_node:
            return []
        goal_node = Node(self.goal_node.x, self.goal_node.y)
        goal_node.parent = self.best_goal_node
        goal_node.cost = self.best_path_cost
        path = []
        current_node = goal_node
        while current_node is not None:
            path.append(current_node)
            current_node = current_node.parent
        path = path[::-1]
        path[0] = self.start_node
        return path

    def plan(self, display_progress=False):
        """主规划循环"""
        print("开始RRT*路径规划...")
        print(f"起点: {self.start_pos}, 终点: {self.goal_pos}")
        print(f"最大迭代次数: {self.max_iterations}")
        print(f"r_max={self.r_max}, gamma={self.gamma}, step_size={self.step_size}")
        start_time = time.time()

        for i in range(self.max_iterations):
            self.iteration_count += 1
            if display_progress and i % 500 == 0:
                print(f"  迭代进度: {i}/{self.max_iterations}, 节点数: {len(self.nodes)}, "
                      f"最佳路径代价: {self.best_path_cost if self.found_path else 'N/A'}")

            random_node = self.get_random_node()
            if random_node is None:
                continue

            nearest_index = self.get_nearest_node_index(random_node)
            if nearest_index < 0:
                continue
            nearest_node = self.nodes[nearest_index]
            new_node = self.steer(nearest_node, random_node)

            if self.check_collision(nearest_node.x, nearest_node.y, new_node.x, new_node.y):
                near_indices = self.find_near_nodes(new_node)
                best_parent, min_cost = self.choose_parent(new_node, near_indices)
                if best_parent is None:
                    best_parent = nearest_node
                    min_cost = nearest_node.cost + nearest_node.distance_to(new_node)
                new_node.parent = best_parent
                new_node.cost = min_cost
                self.nodes.append(new_node)
                if best_parent not in new_node.parent.children:
                    best_parent.children.append(new_node)
                self.rewire(new_node, near_indices)
                self.check_goal_connection(new_node)

        if self.found_path:
            self.path = self.generate_final_course()

        elapsed_time = time.time() - start_time
        print(f"\n规划完成，耗时: {elapsed_time:.2f}秒")
        print(f"总迭代次数: {self.iteration_count}")
        print(f"节点总数: {len(self.nodes)}")
        if self.found_path:
            print(f"找到最优路径! 路径代价: {self.best_path_cost:.2f}")
            print(f"路径节点数: {len(self.path)}")
        else:
            print("未找到路径!")
        return self.path

    def verify_path(self):
        """验证路径"""
        if not self.path:
            print("没有路径可验证")
            return False
        print("验证路径中...")
        all_valid = True
        for i, node in enumerate(self.path):
            if self.is_point_in_obstacle(node.x, node.y):
                print(f"  错误：路径节点 {i} ({node.x:.1f}, {node.y:.1f}) 在障碍物内")
                all_valid = False
        for i in range(len(self.path) - 1):
            n1, n2 = self.path[i], self.path[i+1]
            if not self.check_collision(n1.x, n1.y, n2.x, n2.y):
                print(f"  错误：路径段 {i} 到 {i+1} 与障碍物碰撞")
                all_valid = False
        if all_valid:
            print("  路径验证通过：所有节点和路径段都在自由空间中")
        else:
            print("  路径验证失败：发现路径在障碍物内")
        return all_valid

    def plot_rrt_tree(self, show_path=True):
        """绘制完整RRT树+路径"""
        self.fig, self.ax = plt.subplots(figsize=(14, 14))
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if self.grid[i, j] == 1:
                    self.ax.add_patch(patches.Rectangle((j, i), 1, 1, facecolor='black', edgecolor='gray'))
                else:
                    self.ax.add_patch(patches.Rectangle((j, i), 1, 1, facecolor='white', edgecolor='gray'))
        # 绘制树边
        for node in self.nodes:
            if node.parent:
                self.ax.plot([node.parent.y + 0.5, node.y + 0.5],
                             [node.parent.x + 0.5, node.x + 0.5],
                             'b-', alpha=0.3, linewidth=0.5)
        # 绘制路径
        if show_path and self.path:
            path_x = [node.x + 0.5 for node in self.path]
            path_y = [node.y + 0.5 for node in self.path]
            self.ax.plot(path_y, path_x, 'r-', linewidth=4, label='最优路径')
            self.ax.plot(path_y, path_x, 'ro', markersize=6, alpha=0.8, label='路径节点')
            problem_nodes = [n for n in self.path if self.is_point_in_obstacle(n.x, n.y)]
            if problem_nodes:
                px = [n.x + 0.5 for n in problem_nodes]
                py = [n.y + 0.5 for n in problem_nodes]
                self.ax.plot(py, px, 'yx', markersize=12, linewidth=3, label='问题节点')
        # 起点终点圆
        self.ax.add_patch(patches.Circle((self.start_pos[1]+0.5, self.start_pos[0]+0.5), 0.4, facecolor='green', edgecolor='darkgreen', lw=3, label='起点'))
        self.ax.add_patch(patches.Circle((self.goal_pos[1]+0.5, self.goal_pos[0]+0.5), 0.4, facecolor='red', edgecolor='darkred', lw=3, label='终点'))
        self.ax.text(self.start_pos[1]+0.5, self.start_pos[0]+0.5, '起点', ha='center', va='center', fontsize=10, fontweight='bold', color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="green", alpha=0.8))
        self.ax.text(self.goal_pos[1]+0.5, self.goal_pos[0]+0.5, '终点', ha='center', va='center', fontsize=10, fontweight='bold', color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="red", alpha=0.8))
        self.ax.set_xlim(0, self.grid_size)
        self.ax.set_ylim(0, self.grid_size)
        self.ax.set_aspect('equal')
        self.ax.invert_yaxis()
        self.ax.set_title(f'RRT*路径规划结果 (迭代次数: {self.iteration_count}, 节点数: {len(self.nodes)})', fontsize=14, fontweight='bold')
        self.ax.set_xlabel('列', fontsize=12)
        self.ax.set_ylabel('行', fontsize=12)
        self.ax.grid(True, which='both', color='lightgray', linestyle='-', linewidth=0.5, alpha=0.5)
        self.ax.legend(loc='upper right', fontsize=10)
        path_valid = self.verify_path() if self.path else False
        info_text = f'迭代次数: {self.iteration_count}\n节点数: {len(self.nodes)}\nr_max: {self.r_max}'
        if self.path:
            path_length = sum(self.path[i].distance_to(self.path[i+1]) for i in range(len(self.path)-1))
            info_text += f'\n路径长度: {path_length:.2f}\n路径节点数: {len(self.path)}'
            info_text += f'\n路径验证: {"通过" if path_valid else "失败"}'
            info_text += f'\n最优路径代价: {self.best_path_cost:.2f}'
        info_text += f'\n规划状态: {"成功" if self.found_path else "失败"}'
        self.ax.text(0.02, 0.98, info_text, transform=self.ax.transAxes, verticalalignment='top', bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8), fontsize=10)
        plt.tight_layout()
        plt.show()

    def plot_path_only(self):
        """仅绘制路径简洁视图"""
        self.fig, self.ax = plt.subplots(figsize=(10, 10))
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if self.grid[i, j] == 1:
                    self.ax.add_patch(patches.Rectangle((j, i), 1, 1, facecolor='black', edgecolor='gray'))
                else:
                    self.ax.add_patch(patches.Rectangle((j, i), 1, 1, facecolor='white', edgecolor='gray'))
        if self.path:
            path_x = [node.x + 0.5 for node in self.path]
            path_y = [node.y + 0.5 for node in self.path]
            self.ax.plot(path_y, path_x, 'r-', linewidth=4, label='最优路径')
            self.ax.plot(path_y, path_x, 'ro', markersize=8, alpha=0.7, label='路径节点')
            for i, node in enumerate(self.path):
                if self.is_point_in_obstacle(node.x, node.y):
                    self.ax.plot(node.y + 0.5, node.x + 0.5, 'yx', markersize=12, linewidth=3, label='问题节点' if i == 0 else "")
                if i % max(1, len(self.path) // 10) == 0 or i == len(self.path) - 1:
                    nc = 'red' if self.is_point_in_obstacle(node.x, node.y) else 'blue'
                    self.ax.text(node.y + 0.5, node.x + 0.5, str(i), ha='center', va='center', fontsize=9, fontweight='bold', color='white', bbox=dict(boxstyle="circle,pad=0.2", facecolor=nc, alpha=0.7))
        self.ax.add_patch(patches.Circle((self.start_pos[1]+0.5, self.start_pos[0]+0.5), 0.4, facecolor='green', edgecolor='darkgreen', lw=3, label='起点'))
        self.ax.add_patch(patches.Circle((self.goal_pos[1]+0.5, self.goal_pos[0]+0.5), 0.4, facecolor='red', edgecolor='darkred', lw=3, label='终点'))
        self.ax.text(self.start_pos[1]+0.5, self.start_pos[0]+0.5, '起点', ha='center', va='center', fontsize=12, fontweight='bold', color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="green", alpha=0.9))
        self.ax.text(self.goal_pos[1]+0.5, self.goal_pos[0]+0.5, '终点', ha='center', va='center', fontsize=12, fontweight='bold', color='white', bbox=dict(boxstyle="round,pad=0.3", facecolor="red", alpha=0.9))
        self.ax.set_xlim(0, self.grid_size)
        self.ax.set_ylim(0, self.grid_size)
        self.ax.set_aspect('equal')
        self.ax.invert_yaxis()
        path_length = 0
        if self.path:
            path_length = sum(self.path[i].distance_to(self.path[i+1]) for i in range(len(self.path)-1))
        path_valid = self.verify_path() if self.path else False
        self.ax.set_title(f'RRT*路径规划 - 最优路径 (长度: {path_length:.2f}, 代价: {self.best_path_cost:.2f}, 验证: {"通过" if path_valid else "失败"})', fontsize=14, fontweight='bold')
        self.ax.set_xlabel('列', fontsize=12)
        self.ax.set_ylabel('行', fontsize=12)
        self.ax.legend(loc='upper right', fontsize=10)
        plt.tight_layout()
        plt.show()

    def plot_cost_progression(self):
        """绘制代价收敛曲线"""
        if not self.found_path or not self.cost_history:
            print("未找到路径，无法绘制代价变化图")
            return
        fig, ax = plt.subplots(figsize=(10, 6))
        iterations = [item[0] for item in self.cost_history]
        costs = [item[1] for item in self.cost_history]
        ax.step(iterations, costs, where='post', color='b', linewidth=2, label='最佳路径代价')
        ax.axhline(y=self.best_path_cost, color='r', linestyle='--', linewidth=2, label=f'最终代价: {self.best_path_cost:.2f}')
        ax.set_xlabel('迭代次数', fontsize=12)
        ax.set_ylabel('路径代价', fontsize=12)
        ax.set_title('RRT*路径代价随迭代次数的变化', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        ax.axvline(x=iterations[0], color='g', linestyle=':', linewidth=2, label=f'首次找到路径 (第{iterations[0]}次)')
        ax.legend(fontsize=10)
        plt.tight_layout()
        plt.show()

    def print_maze_with_path(self):
        """控制台打印迷宫"""
        maze_with_path = np.zeros((self.grid_size, self.grid_size), dtype=str)
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                maze_with_path[i, j] = '█' if self.grid[i, j] == 1 else '·'
        maze_with_path[self.start_pos] = 'S'
        maze_with_path[self.goal_pos] = 'G'
        for node in self.path[1:-1]:
            x, y = int(node.x + 0.5), int(node.y + 0.5)
            if 0 <= x < self.grid_size and 0 <= y < self.grid_size:
                if maze_with_path[x, y] == '·':
                    maze_with_path[x, y] = '*'
                elif maze_with_path[x, y] == '█':
                    maze_with_path[x, y] = 'X'
        print("\n迷宫地图 (S=起点, G=终点, █=障碍物, *=路径, X=路径在障碍物上, ·=自由空间):")
        print("=" * (self.grid_size * 2 + 3))
        for i in range(self.grid_size):
            print("│", end=" ")
            for j in range(self.grid_size):
                print(maze_with_path[i, j], end=" ")
            print("│")
        print("=" * (self.grid_size * 2 + 3))

    def print_path_details(self):
        """打印路径详情"""
        if not self.path:
            print("没有找到路径!")
            return
        print("\n路径详细信息:")
        print("-" * 40)
        print(f"路径节点数: {len(self.path)}")
        print(f"最优路径代价: {self.best_path_cost:.2f}")
        path_length = sum(self.path[i].distance_to(self.path[i+1]) for i in range(len(self.path)-1))
        print(f"路径总长度: {path_length:.2f}")
        print("\n节点检查:")
        problem_nodes = []
        for i, node in enumerate(self.path):
            in_obs = self.is_point_in_obstacle(node.x, node.y)
            print(f"  节点 {i:2d}: ({node.x:.1f}, {node.y:.1f}) - {'障碍物内' if in_obs else '自由空间'}")
            if in_obs:
                problem_nodes.append(i)
        if problem_nodes:
            print(f"\n警告：发现 {len(problem_nodes)} 个节点在障碍物内: {problem_nodes}")
        print("\n规划统计:")
        print(f"  总迭代次数: {self.iteration_count}")
        print(f"  RRT*树节点数: {len(self.nodes)}")
        print(f"  r_max: {self.r_max}, gamma: {self.gamma}")
        print(f"  规划成功率: {'是' if self.found_path else '否'}")
        if self.verify_path():
            print("\n路径验证: 通过")
        else:
            print("\n路径验证: 失败")


def main():
    print("=" * 60)
    print("RRT*路径规划演示 - 20x20栅格迷宫 (渐近最优版 修复)")
    print("=" * 60)
    random.seed(42)
    planner = RRTStarPlanner(grid_size=20, start_pos=(0, 0), goal_pos=(19, 19))
    old_maze = np.copy(planner.grid)  # 保存迷宫，给选项1复用
    path = planner.plan(display_progress=True)

    planner.plot_rrt_tree(show_path=True)
    planner.plot_path_only()
    planner.plot_cost_progression()
    planner.print_maze_with_path()
    planner.print_path_details()

    print("\n" + "=" * 60)
    print("交互选项:")
    print("1. 重新运行规划 (相同迷宫)")
    print("2. 重新运行规划 (新迷宫)")
    print("3. 调整参数重新运行")
    print("4. 退出")

    while True:
        choice = input("\n请选择 (1-4): ").strip()
        if choice == '1':
            # 复用之前保存的迷宫
            planner = RRTStarPlanner(grid_size=20, start_pos=(0, 0), goal_pos=(19, 19))
            planner.grid = old_maze
            path = planner.plan(display_progress=True)
            planner.plot_rrt_tree(show_path=True)
            planner.print_maze_with_path()
        elif choice == '2':
            planner = RRTStarPlanner(grid_size=20, start_pos=(0, 0), goal_pos=(19, 19))
            old_maze = np.copy(planner.grid)
            path = planner.plan(display_progress=True)
            planner.plot_rrt_tree(show_path=True)
            planner.print_maze_with_path()
        elif choice == '3':
            print("\n调整RRT*参数:")
            try:
                max_iter = int(input("  最大迭代次数 (默认3000): ") or "3000")
                step_size = float(input("  步长 (默认2.0): ") or "2.0")
                r_max = float(input("  最大搜索半径r_max (默认5.0): ") or "5.0")
                gamma = float(input("  gamma系数 (默认5.0): ") or "5.0")
                planner = RRTStarPlanner(grid_size=20, start_pos=(0, 0), goal_pos=(19, 19))
                old_maze = np.copy(planner.grid)
                planner.max_iterations = max_iter
                planner.step_size = step_size
                planner.r_max = r_max
                planner.gamma = gamma
                path = planner.plan(display_progress=True)
                planner.plot_rrt_tree(show_path=True)
                planner.print_maze_with_path()
            except ValueError:
                print("参数输入错误，请重新输入数值")
        elif choice == '4':
            print("退出程序。")
            break
        else:
            print("无效选择，请重新输入。")


if __name__ == "__main__":
    main()
