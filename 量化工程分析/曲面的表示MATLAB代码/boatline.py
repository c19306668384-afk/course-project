import numpy as np
from stl import mesh
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

def calculate_waterline(stl_path, mass, water_density=1000):
    """计算STL模型的吃水线位置"""
    # 加载STL文件
    obj = mesh.Mesh.from_file(stl_path)
    vertices = obj.vectors.reshape(-1, 3)
    
    # 计算模型包围盒和体积
    min_z, max_z = np.min(vertices[:, 2]), np.max(vertices[:, 2])
    volume = obj.get_mass_properties()[0]
    
    # 阿基米德原理计算浸没高度
    submerged_ratio = (mass / water_density) / volume
    waterline_z = min_z + submerged_ratio * (max_z - min_z)
    
    return waterline_z, obj

def visualize_ship(obj, waterline_z):
    vertices = obj.vectors.reshape(-1, 3)
    fig = plt.figure(figsize=(12, 6))
    # 3D可视化
    ax1 = fig.add_subplot(121, projection='3d')
    ax1.set_title('3D Ship Model with Waterline')
    
    # 绘制船体
    mesh_collection = Poly3DCollection(obj.vectors, alpha=0.5, linewidths=0.5)
    mesh_collection.set_facecolor('lightgray')
    ax1.add_collection3d(mesh_collection)
    
    # 绘制吃水线平面
    x = np.linspace(*ax1.get_xlim(), 50)
    y = np.linspace(*ax1.get_ylim(), 50)
    X, Y = np.meshgrid(x, y)
    Z = np.full_like(X, waterline_z)
    ax1.plot_surface(X, Y, Z, color='blue', alpha=0.3)
    
    # 2D侧视图
    ax2 = fig.add_subplot(122)
    ax2.set_title('Side View with Waterline')
    
    # 提取侧视图轮廓
    x, z = vertices[:, 0], vertices[:, 2]
    ax2.scatter(x, z, s=1, c='gray', alpha=0.5)
    
    # 绘制吃水线
    ax2.axhline(y=waterline_z, color='blue', linestyle='--', 
               label=f'Waterline (z={waterline_z:.2f}m)')
    
    ax2.legend()
    plt.tight_layout()
    plt.show()

# 使用示例
if __name__ == "__main__":
    stl_file = "D:\桌面\装配体\最终号.stl"  # 替换为您的STL文件路径
    mass = 2.0  # 物体质量(kg)
    
    waterline, ship_obj = calculate_waterline(stl_file, mass)
    print(f"吃水线位置(z坐标): {waterline:.4f} 米")
    
    visualize_ship(ship_obj, waterline)