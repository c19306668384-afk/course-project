import numpy as np

# ===================== 1. 定义机械臂Standard DH参数 =====================
# DH参数表：[a_i, alpha_i(rad), d_i, theta_i(rad)]
DH_params = np.array([
    [0, np.pi / 2, 0.078, 0],  # 连杆1（旋转关节）：a1=0.565 + q(0), α1=0°, d1=0, θ1=0
    [0.14, 0, 0, 0],  # 连杆2（旋转关节）：a2=0.4m, α2=0°, d2=0, θ2=-pi/2 + q(1)
    [0.14, 0, 0.019,0],  # 连杆3（旋转关节）：a3=0.1m, α3=-90°, d3=0, θ3=pi/2 + q(2)
])

n = DH_params.shape[0]  # 机械臂自由度（4个）

# ===================== 2. 输入关节变量 =====================
q = np.array([np.pi / 3, np.pi / 4, -np.pi / 4])

# ===================== 3. 计算每个连杆的齐次变换矩阵 =====================
T_list = []
for i in range(n):
    a = DH_params[i, 0]
    alpha = DH_params[i, 1]
    d = DH_params[i,2]
    theta = DH_params[i, 3] + q[i]

    # Standard DH齐次变换矩阵
    T_i = np.array([
        [np.cos(theta), -np.sin(theta) * np.cos(alpha), np.sin(theta) * np.sin(alpha), a * np.cos(theta)],
        [np.sin(theta), np.cos(theta) * np.cos(alpha), -np.cos(theta) * np.sin(alpha), a * np.sin(theta)],
        [0, np.sin(alpha), np.cos(alpha), d],
        [0, 0, 0, 1]
    ])

    T_list.append(T_i)

# ===================== 4. 计算末端总变换矩阵 =====================
T_total = np.eye(4)
for i in range(n):
    T_total = T_total @ T_list[i]

# ===================== 5. 提取末端位姿信息 =====================
pos = np.array([T_total[0, 3], T_total[1, 3], T_total[2, 3]])  # 位置
R = T_total[0:3, 0:3]  # 旋转矩阵

# 欧拉角（ZYX顺序）
beta = np.arctan2(-R[2, 0], np.sqrt(R[0, 0] ** 2 + R[1, 0] ** 2))
if abs(beta - np.pi / 2) < 1e-6:
    alpha = 0
    gamma = np.arctan2(R[0, 1], R[1, 1])
elif abs(beta + np.pi / 2) < 1e-6:
    alpha = 0
    gamma = -np.arctan2(R[0, 1], R[1, 1])
else:
    alpha = np.arctan2(R[1, 0], R[0, 0])
    gamma = np.arctan2(R[2, 1], R[2, 2])
euler_zyx = np.array([alpha, beta, gamma])

# 四元数
w = 0.5 * np.sqrt(1 + R[0, 0] + R[1, 1] + R[2, 2])
x = (R[2, 1] - R[1, 2]) / (4 * w)
y = (R[0, 2] - R[2, 0]) / (4 * w)
z = (R[1, 0] - R[0, 1]) / (4 * w)
quaternion = np.array([w, x, y, z])

# ===================== 6. 输出结果 =====================
print('=' * 60)
print('机械臂正运动学结果')
print('=' * 60)
print('1. 关节变量：')
for i in range(0, n):
    print(f'   关节{i + 1}（旋转角度）：{q[i]:.4f} rad ({np.degrees(q[i]):.2f}°)')

print('\n2. 末端位置（m）：')
print(f'   x = {pos[0]:.4f}, y = {pos[1]:.4f}, z = {pos[2]:.4f}')

print('\n3. 旋转矩阵：')
print(f'   [{R[0, 0]:.4f}, {R[0, 1]:.4f}, {R[0, 2]:.4f}]')
print(f'   [{R[1, 0]:.4f}, {R[1, 1]:.4f}, {R[1, 2]:.4f}]')
print(f'   [{R[2, 0]:.4f}, {R[2, 1]:.4f}, {R[2, 2]:.4f}]')

print('\n4. 欧拉角（ZYX顺序，rad）：')
print(f'   绕z轴：{euler_zyx[0]:.4f}, 绕y轴：{euler_zyx[1]:.4f}, 绕x轴：{euler_zyx[2]:.4f}')
print(
    f'   （转换为角度：{np.degrees(euler_zyx[0]):.2f}°, {np.degrees(euler_zyx[1]):.2f}°, {np.degrees(euler_zyx[2]):.2f}°）')

print('\n5. 四元数（w, x, y, z）：')
print(f'   [{quaternion[0]:.4f}, {quaternion[1]:.4f}, {quaternion[2]:.4f}, {quaternion[3]:.4f}]')

# ===================== 8. 验证变换矩阵 =====================
print('\n' + '=' * 60)
print('变换矩阵验证')
print('=' * 60)

# 计算每个变换矩阵并显示
T_accum = np.eye(4)
for i in range(n):
    T_accum = T_accum @ T_list[i]
    print(f'T0_{i + 1}:')
    print(T_accum)
    print()
