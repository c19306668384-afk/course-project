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

    # ---- 时域子图（使用原始信号，保持不变） ----
    ax1.plot(t, signal)
    ax1.set_xlabel('时间 $t$ / s', fontsize=label_fontsize)
    ax1.set_ylabel('幅值', fontsize=label_fontsize)
    ax1.tick_params(labelsize=10)
    ax1.axhline(y=0, color='black', linewidth=0.8)
    ax1.axvline(x=0, color='black', linewidth=0.8)
    ax1.spines['right'].set_visible(False)
    ax1.spines['top'].set_visible(False)
    ax1.xaxis.set_ticks_position('bottom')
    ax1.yaxis.set_ticks_position('left')
    ax1.set_xlim(left=0)
    ax1.relim()
    ax1.autoscale_view()

    # ---- 频域子图（去除直流分量） ----
    # 可选：去除直流分量（如果想去直流，取消下面一行的注释）
    # signal_for_fft = signal - np.mean(signal)  # 零均值化，去除直流
    signal_for_fft = signal  # 使用原始信号（不去直流）

    X = fft(signal_for_fft)
    freqs = fftfreq(N, 1/fs)
    half = N // 2
    X_half = X[:half]
    freqs_half = freqs[:half]
    magnitude = np.abs(X_half) * 2 / N
    magnitude[0] = magnitude[0] / 2

    # 打印诊断信息
    max_mag = np.max(magnitude)
    max_idx = np.argmax(magnitude)
    max_freq = freqs_half[max_idx]
    print(f"  频谱最大值: {max_mag:.3e}  at 频率 {max_freq:.2f} Hz")
    if max_freq < 0.5:
        print("  ℹ️ 峰值在 0 Hz 附近，建议去除直流分量以查看其他频率成分")

    ax2.plot(freqs_half, magnitude)
    ax2.set_xlabel('频率 $f$ / Hz', fontsize=label_fontsize)
    ax2.set_ylabel('幅值谱', fontsize=label_fontsize)
    ax2.tick_params(labelsize=10)
    ax2.axhline(y=0, color='black', linewidth=0.8)
    ax2.axvline(x=0, color='black', linewidth=0.8)
    ax2.spines['right'].set_visible(False)
    ax2.spines['top'].set_visible(False)
    ax2.xaxis.set_ticks_position('bottom')
    ax2.yaxis.set_ticks_position('left')
    ax2.set_xlim(left=0)
    
    # 动态纵轴范围
    if max_mag > 0:
        ax2.set_ylim(0, max_mag * 1.1)
    else:
        ax2.set_ylim(0, 1)
    
    ax2.relim()
    ax2.autoscale_view()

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
            print(f"  -> 有效数据长度: {len(signal)} 点")
            save_name = f"{key}(n).png"
            save_path = os.path.join(output_dir, save_name)
            plot_time_frequency(signal, fs, titles[key], save_path)
            print(f"  -> 已成功保存: {save_path}\n")
        except Exception as e:
            print(f"  -> 出错: {e}")
            traceback.print_exc()