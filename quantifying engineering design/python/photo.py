import pandas as pd
import matplotlib.pyplot as plt
import matplotlib

# 1. 配置中文字体（防止图形中的中文显示为方块）
# 如果你是 Windows 系统，通常使用 SimHei（黑体）
matplotlib.rcParams['font.family'] = 'SimHei'
matplotlib.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题


def plot_cleaned_data(file_path):
    # 2. 读取清洗后的数据
    if not os.path.exists(file_path):
        print(f"错误：找不到文件 {file_path}")
        return

    df = pd.read_excel(file_path)

    # 3. 筛选出数值类型的列（只有数字才能画曲线）
    numeric_cols = df.select_dtypes(include=['number']).columns.tolist()

    if not numeric_cols:
        print("表格中没有可绘制的数值型数据。")
        return

    # 4. 创建画布
    plt.figure(figsize=(12, 6))

    # 5. 绘制曲线
    # 我们假设第一列可能是时间或序号，如果不是，则以行索引作为 X 轴
    # 这里我们绘制所有数值列的对比图
    for col in numeric_cols:
        # 如果列名里包含 'ID' 或 '编号'，通常不参与绘图，可以跳过
        if 'ID' in col.upper() or '编号' in col:
            continue

        plt.plot(df.index, df[col], label=col, linewidth=1.5)

    # 6. 图表装饰
    plt.title('工程设计数据趋势图 (清洗后)', fontsize=15)
    plt.xlabel('样本索引 (Index)', fontsize=12)
    plt.ylabel('数值', fontsize=12)
    plt.legend(loc='upper right')  # 显示图例
    plt.grid(True, linestyle='--', alpha=0.6)  # 显示网格

    # 7. 自动调整布局并显示
    plt.tight_layout()

    # 保存图片（可选）
    image_path = file_path.replace('.xlsx', '_plot.png')
    plt.savefig(image_path, dpi=300)
    print(f"图表已生成并保存为: {image_path}")

    plt.show()


# ================= 运行绘图 =================
if __name__ == "__main__":
    import os

    # 填入你清洗后的表格地址
    cleaned_file = r"D:\course\quantifying engineering design\ZC3000-003_clean1.xlsx"

    plot_cleaned_data(cleaned_file)