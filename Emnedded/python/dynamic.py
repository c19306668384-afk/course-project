import numpy as np

# ===================== 1. 定义机械臂 Standard DH 参数 =====================
# DH参数表：[a_i, alpha_i(rad), d_i, theta_bias(rad)]
DH_params = np.array([
    [0, np.pi / 2, 0.078, 0],  # Link 1
    [0.14, 0, 0, 0],  # Link 2
    [0.14, 0, 0.019, 0],  # Link 3
])

n = DH_params.shape[0]

# ===================== 2. 动力学参数 =====================
dyn_params = [
    {
        "m": 0.062,
        "r": np.array([0.0, -0.0272, 0.0037]),
        "I": np.array([
            [7.53e-5, 0, 0],
            [0, 5.6e-5, 2.01e-5],
            [0, 2.01e-5, 8.43e-5]
        ])
    },
    {
        "m": 0.088,
        "r": np.array([-0.07, 0.0, -0.0165]),
        "I": np.diag([4.77e-5, 3.17e-4, 3.64e-4])
    },
    {
        "m": 0.026,
        "r": np.array([-0.105, 0.0, 0.0025]),
        "I": np.diag([4.8e-6, 4.98e-5, 5.45e-5])
    }
]

# ===================== 3. 输入运动状态 =====================
q = np.array([np.pi / 3, np.pi / 4, -np.pi / 4])
qd = np.array([0.1, 0.2, 0.3])
qdd = np.array([0.5, 1.0, -0.5])

# 基座加速度 (模拟重力)
g_vec = np.array([0, 0, 9.81])


# ===================== 4. 辅助函数 =====================
def get_transform_matrices(q_vals):
    """计算 Standard DH 的 R_{i-1, i} 和 P_{i-1, i}"""
    Rs = []
    Ps = []
    for i in range(n):
        a = DH_params[i, 0]
        alpha = DH_params[i, 1]
        d = DH_params[i, 2]
        theta = DH_params[i, 3] + q_vals[i]

        ct, st = np.cos(theta), np.sin(theta)
        ca, sa = np.cos(alpha), np.sin(alpha)

        # R_{i-1, i}
        R = np.array([
            [ct, -st * ca, st * sa],
            [st, ct * ca, -ct * sa],
            [0, sa, ca]
        ])
        # P_{i-1, i} (位置向量)
        P = np.array([a * ct, a * st, d])

        Rs.append(R)
        Ps.append(P)
    return Rs, Ps


# ===================== 5. 牛顿-欧拉 递归动力学算法 =====================

# 初始化
omega = [np.zeros(3)] * (n + 1)
v_dot = [np.zeros(3)] * (n + 1)
omega_dot = [np.zeros(3)] * (n + 1)
omega[0] = np.zeros(3)
omega_dot[0] = np.zeros(3)
v_dot[0] = g_vec

F = [np.zeros(3)] * n
N = [np.zeros(3)] * n

R_list, P_list = get_transform_matrices(q)
z0 = np.array([0, 0, 1])

print('\n' + '=' * 60)
print('牛顿-欧拉法计算过程')
print('=' * 60)

# --- A. 前向递推 (Forward Recursion) ---
for i in range(n):
    R_prev_curr = R_list[i].T  # R_i^{i-1}
    P_vec = P_list[i]

    # 1. 速度传播
    omega[i + 1] = R_prev_curr @ (omega[i] + qd[i] * z0)

    # 2. 角加速度传播
    term1 = omega_dot[i] + qdd[i] * z0
    term2 = np.cross(omega[i], qd[i] * z0)
    omega_dot[i + 1] = R_prev_curr @ (term1 + term2)

    # 3. 线加速度传播
    acc_term = np.cross(omega_dot[i], P_vec) + \
               np.cross(omega[i], np.cross(omega[i], P_vec))
    v_dot[i + 1] = R_prev_curr @ (v_dot[i] + acc_term)

    # 4. 质心加速度
    r_c = dyn_params[i]["r"]
    acc_c = np.cross(omega_dot[i + 1], r_c) + \
            np.cross(omega[i + 1], np.cross(omega[i + 1], r_c))
    v_dot_c = v_dot[i + 1] + acc_c

    # 5. 惯性力/力矩
    m = dyn_params[i]["m"]
    I = dyn_params[i]["I"]
    F[i] = m * v_dot_c
    N[i] = I @ omega_dot[i + 1] + np.cross(omega[i + 1], I @ omega[i + 1])

# --- B. 后向递推 (Backward Recursion)
f_forces = [np.zeros(3)] * (n + 1)
n_moments = [np.zeros(3)] * (n + 1)
tau = np.zeros(n)

f_forces[n] = np.zeros(3)
n_moments[n] = np.zeros(3)

for i in range(n - 1, -1, -1):
    # --- 6. 力平衡 (计算坐标系 i 处的力) ---
    if i == n - 1:
        f_next_proj = np.zeros(3)
        n_next_proj = np.zeros(3)
    else:
        # R_list[i+1] 是 R_{i, i+1}
        f_next_proj = R_list[i + 1] @ f_forces[i + 1]
        n_next_proj = R_list[i + 1] @ n_moments[i + 1]

    # f_forces[i] 是作用在连杆 i 末端 (Frame i) 的合力
    f_forces[i] = f_next_proj + F[i]

    # --- 7. 力矩平衡 (计算坐标系 i 处的力矩) ---
    r_c = dyn_params[i]["r"]
    term_F = np.cross(r_c, F[i])  # 惯性力产生的力矩

    if i == n - 1:
        term_f_next = np.zeros(3)
    else:
        # 下一级连杆对当前的力产生的力矩 (力臂 P_{i, i+1})
        term_f_next = np.cross(P_list[i + 1], f_next_proj)

    # n_moments[i] 是作用在连杆 i 末端 (Frame i) 的合力矩
    n_moments[i] = N[i] + n_next_proj + term_F + term_f_next

    # --- 8. 关键修正：将力和力矩平移回关节轴 (Frame i-1) ---
    # Standard DH: 关节 i 在 Frame i-1，但刚才算的 n_moments[i] 在 Frame i

    # R_list[i] 即 R_{i-1, i} (从 i 变换到 i-1)
    R_curr_prev = R_list[i]

    # 1. 旋转回 Frame i-1
    f_in_prev = R_curr_prev @ f_forces[i]
    n_in_prev = R_curr_prev @ n_moments[i]

    # 2. 加上连杆本身长度产生的力臂力矩 (Cross Product)
    # P_list[i] 是连杆矢量 P_{i-1, i}
    moment_arm_term = np.cross(P_list[i], f_in_prev)

    # 3. 得到关节处的总力矩
    total_torque_at_joint = n_in_prev + moment_arm_term

    # 4. 提取 Z 分量 (Standard DH 关节轴为 Z_{i-1})
    tau[i] = total_torque_at_joint[2]

# ===================== 6. 输出动力学结果 =====================
print(f'输入:')
print(f'   关节位置 q: {q}')
print(f'   关节速度 qd: {qd}')
print(f'   关节加速度 qdd: {qdd}')
print('\n计算结果 (Standard DH Newton-Euler):')
for i in range(n):
    print(f'   关节 {i + 1} 输出力矩: {tau[i]:.6f} Nm')