import pandas as pd
import numpy as np
import os


def clean_engineering_data(input_path, output_path):
    """
    专门针对工程设计数据进行清洗的函数
    """
    try:
        # 1. 加载数据
        print(f"正在读取文件: {input_path}")
        # 使用 openpyxl 引擎读取 Excel
        df = pd.read_excel(input_path)

        initial_count = len(df)
        print(f"原始数据共有: {initial_count} 行")

        # 2. 去除完全重复的行
        df = df.drop_duplicates()

        # 3. 处理缺失值 (删除含有空值的行)
        # 如果你希望保留空值并填充（例如填充为0），可以改为 df = df.fillna(0)
        df = df.dropna()

        # 4. 去除数值型列的噪点 (使用 IQR 算法)
        # 仅对数字类型的列进行操作
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            # 计算四分位数
            Q1 = df[col].quantile(0.25)
            Q3 = df[col].quantile(0.75)
            IQR = Q3 - Q1

            # 定义正常范围边界
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR

            # 记录清洗前的行数以便对比
            pre_filter_count = len(df)

            # 过滤掉超出边界的噪点
            df = df[(df[col] >= lower_bound) & (df[col] <= upper_bound)]

            removed = pre_filter_count - len(df)
            if removed > 0:
                print(f"列 [{col}] 已剔除 {removed} 条噪点数据 (有效范围: {lower_bound:.2f} 至 {upper_bound:.2f})")

        # 5. 保存结果到新表格
        df.to_excel(output_path, index=False)

        final_count = len(df)
        print("-" * 30)
        print(f"清洗成功！")
        print(f"总计剔除噪点/重复/空值: {initial_count - final_count} 行")
        print(f"最终有效数据: {final_count} 行")
        print(f"新文件保存地址: {output_path}")

    except Exception as e:
        print(f"发生错误: {e}")


# ================= 配置路径并运行 =================
if __name__ == "__main__":
    # 你的原始文件地址 (使用 r 前缀防止路径转义)
    input_file = r"D:\course\quantifying engineering design\ZC3000-003.xlsx"

    # 自动生成新文件名：在原文件夹下生成 "_cleaned" 后缀的文件
    output_file = r"D:\course\quantifying engineering design\ZC3000-003_cleaned.xlsx"

    # 执行清洗
    if os.path.exists(input_file):
        clean_engineering_data(input_file, output_file)
    else:
        print("错误：找不到指定的 Excel 文件，请检查路径是否正确。")