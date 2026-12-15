import numpy as np


def get_transform_matrix(a, alpha, d, theta):
    """
    根据 Craig DH 参数计算单步变换矩阵 T_{i-1}^{i}
    """
    T = np.array([
        [np.cos(theta), -np.sin(theta), 0, a],
        [np.sin(theta) * np.cos(alpha), np.cos(theta) * np.cos(alpha), -np.sin(alpha), -d * np.sin(alpha)],
        [np.sin(theta) * np.sin(alpha), np.cos(theta) * np.sin(alpha), np.cos(alpha), d * np.cos(alpha)],
        [0, 0, 0, 1]
    ])
    return T


def forward_kinematics(joint_angles):
    """
    正运动学解算
    :param joint_angles: 关节角列表 [theta1, theta2, theta3] (单位：弧度)
    :return: 末端执行器相对于基座的变换矩阵 T03
    """
    # 你的 DH 参数表 [a_i-1, alpha_i-1, d_i, theta_i_offset]
    dh_table = [
        [0, 0, 0, 0],  # i=1
        [0, np.pi / 2, 0.011, 0],  # i=2
        [0.14, 0, 0, 0]  # i=3
    ]

    T03 = np.eye(4)

    for i in range(len(joint_angles)):
        a = dh_table[i][0]
        alpha = dh_table[i][1]
        d = dh_table[i][2]
        # 实际 theta = 输入角度 + DH表中的偏移
        theta = joint_angles[i] + dh_table[i][3]

        # 累乘变换矩阵
        Ti_minus_1_i = get_transform_matrix(a, alpha, d, theta)
        T03 = np.dot(T03, Ti_minus_1_i)

    return T03


# --- 测试代码 ---
if __name__ == "__main__":
    # 假设三个关节转动角度（弧度）
    test_angles = [1.56, 0, 0.5]  # 零位状态

    res_matrix = forward_kinematics(test_angles)

    print("末端位姿矩阵 T03:")
    print(np.round(res_matrix, 4))

    print("\n末端位置坐标 (x, y, z):")
    print(f"X: {res_matrix[0, 3]:.4f}")
    print(f"Y: {res_matrix[1, 3]:.4f}")
    print(f"Z: {res_matrix[2, 3]:.4f}")