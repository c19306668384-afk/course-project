import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
from scipy.fft import fft, fftfreq
import os
import traceback

# ========== 参数配置 ==========
fs = 16000  # 采样频率 16 kHz

file_paths = {
    'x': r"D:\信号与系统\期末\audio_ready\data\中频\x(n).xlsx",
    'e': r"D:\信号与系统\期末\audio_ready\data\中频\e(n).xlsx",
    'd': r"D:\信号与系统\期末\audio_ready\data\中频\d(n).xlsx",
    'y': r"D:\信号与系统\期末\audio_ready\data\中频\y(n).xlsx"
}

output_dir = r"D:\信号与系统\期末\audio_ready\data\中频"

titles = {
    'x': '原始参考噪声 x(n)',
    'e': '降噪后音乐 e(n)',
    'd': '降噪前混合音频 d(n)',
    'y': '估计噪声 y(n)'
}

# 若文件很大，取消下面注释以截取前 N 点测试
# MAX_POINTS = 8192

# ========== 绘图风格 ==========
rcParams['font.sans-serif'] = ['SimSun', 'Times New Roman']
rcParams['axes.unicode_minus'] = False
rcParams['mathtext.default'] = 'regular'
rcParams['font.size'] = 10
rcParams['lines.linewidth'] = 0.8
rcParams['lines.color'] = 'black'
rcParams['axes.grid'] = True
rcParams['grid.linestyle'] = '--'
rcParams['grid.alpha'] = 0.6

label_fontsize = 12
title_fontsize = 14

# ========== 读取函数 ==========
def read_signal(filepath, max_rows=None):
    df = pd.read_excel(filepath, header=None, skiprows=1, nrows=max_rows)
    if df.empty:
        raise ValueError("文件为空")
    if df.shape[1] >= 2:
        signal = df.iloc[:, 1].values
    else:
        signal = df.iloc[:, 0].values
    signal = pd.to_numeric(signal, errors='coerce')
    signal = signal[~np.isnan(signal)]
    if len(signal) == 0:
        raise ValueError("未提取到有效数值数据")
    return np.array(signal)

# ========== 绘图函数 ==========
def plot_time_frequency(signal, fs, title_str, save_path):
    N = len(signal)
    t = np.arange(N) / fs

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), dpi=100)
    fig.subplots_adjust(hspace=0.4, bottom=0.15)

    # ---- 时域子图 ----
    ax1.plot(t, signal)
    ax1.set_xlabel('时间 $t$ / s', fontsize=label_fontsize)
    ax1.set_ylabel('幅值', fontsize=label_fontsize)
    ax1.tick_params(labelsize=10)
    # 绘制通过原点的轴线
    ax1.axhline(y=0, color='black', linewidth=0.8)
    ax1.axvline(x=0, color='black', linewidth=0.8)
    ax1.spines['right'].set_visible(False)
    ax1.spines['top'].set_visible(False)
    ax1.xaxis.set_ticks_position('bottom')
    ax1.yaxis.set_ticks_position('left')
    # 横轴从0开始
    ax1.set_xlim(left=0)
    ax1.relim()
    ax1.autoscale_view()

    # ---- 频域子图（已修正全0问题） ----
    # 1. 核心改进：去除直流分量（信号去均值），防止 0Hz 的巨大幅值压缩其他频段
    signal_no_dc = signal - np.mean(signal)

    X = fft(signal_no_dc)
    freqs = fftfreq(N, 1/fs)
    half = N // 2
    X_half = X[:half]
    freqs_half = freqs[:half]
    magnitude = np.abs(X_half) * 2 / N
    magnitude[0] = magnitude[0] / 2

    # 2. 核心改进：画图时切片 [1:] 跳过 0 Hz 频点，并确保纵轴自适应缩放
    ax2.plot(freqs_half[1:], magnitude[1:])
    ax2.set_xlabel('频率 $f$ / Hz', fontsize=label_fontsize)
    ax2.set_ylabel('幅值谱', fontsize=label_fontsize)
    ax2.tick_params(labelsize=10)
    ax2.axhline(y=0, color='black', linewidth=0.8)
    ax2.axvline(x=0, color='black', linewidth=0.8)
    ax2.spines['right'].set_visible(False)
    ax2.spines['top'].set_visible(False)
    ax2.xaxis.set_ticks_position('bottom')
    ax2.yaxis.set_ticks_position('left')
    
    # 设置坐标轴显示边界
    ax2.set_xlim(left=0)
    ax2.set_ylim(bottom=0)
    
    # 3. 核心改进：强制重新自适应纵轴缩放，让真实的音乐频谱撑满屏幕
    ax2.relim()
    ax2.autoscale(enable=True, axis='y', tight=True)

    # ---- 图题 ----
    fig.text(0.5, 0.02, title_str, ha='center', va='bottom',
             fontsize=title_fontsize, fontweight='bold')

    plt.savefig(save_path, dpi=600, bbox_inches='tight', pad_inches=0.1)
    plt.close(fig)

# ========== 主程序 ==========
if __name__ == "__main__":
    os.makedirs(output_dir, exist_ok=True)

    for key, path in file_paths.items():
        print(f"正在处理: {path}")
        try:
            max_rows = MAX_POINTS if 'MAX_POINTS' in globals() else None
            signal = read_signal(path, max_rows=max_rows)
            
            # 打印时域信号的基本统计特征，方便排查 Excel 数据是否真的有效
            print(f"  -> 有效数据长度: {len(signal)} 点")
            print(f"  -> 时域最大绝对值: {np.max(np.abs(signal)):.6f}")
            
            save_name = f"{key}(n).png"
            save_path = os.path.join(output_dir, save_name)
            plot_time_frequency(signal, fs, titles[key], save_path)
            print(f"  -> 已成功保存: {save_path}\n")
        except Exception as e:
            print(f"  -> 出错: {e}")
            traceback.print_exc()
            