import sounddevice as sd
import numpy as np
import matplotlib.pyplot as plt
import soundfile as sf
from scipy.fft import fft, fftfreq

# ========== 解决Matplotlib中文乱码 ==========
plt.rcParams["font.family"] = ["SimHei"]   # Windows用黑体
# plt.rcParams["font.family"] = ["Arial Unicode MS"]  # Mac系统请启用这行，注释上一行
plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

# ===================== 基础参数配置 =====================
SAMPLING_RATE = 44100
RECORD_SECONDS = 5
SAVE_FILE = "phone_mic_audio.wav"

# 查看音频设备
print("=== 可用音频设备列表 ===")
print(sd.query_devices())
print("\n当前默认输入设备：", sd.default.device[0])

# ===================== 采集麦克风信号 =====================
print(f"\n开始录音 {RECORD_SECONDS} 秒...")
audio_signal = sd.rec(
    int(SAMPLING_RATE * RECORD_SECONDS),
    samplerate=SAMPLING_RATE,
    channels=1,
    dtype="float32"
)
sd.wait()
print("录音完成！")
audio_signal = audio_signal.squeeze()

# ===================== 存储音频文件 =====================
sf.write(SAVE_FILE, audio_signal, SAMPLING_RATE)
print(f"音频已保存为：{SAVE_FILE}")

# ===================== 确认采样频率 =====================
print(f"\n配置采样率：{SAMPLING_RATE} Hz")
data, file_sr = sf.read(SAVE_FILE)
print(f"文件实际采样率：{file_sr} Hz")

# ===================== 绘制时域 + 频谱 =====================
time_axis = np.linspace(0, RECORD_SECONDS, len(audio_signal))
N = len(audio_signal)

plt.figure(figsize=(12, 8))

# 时域波形
plt.subplot(2, 1, 1)
plt.plot(time_axis, audio_signal)
plt.title("麦克风信号 时域波形")
plt.xlabel("时间 (秒)")
plt.ylabel("振幅")
plt.grid(True)

# 频谱
fft_vals = fft(audio_signal)
freq_axis = fftfreq(N, 1 / SAMPLING_RATE)
mask = freq_axis >= 0
freq_axis = freq_axis[mask]
amp = np.abs(fft_vals[mask])

plt.subplot(2, 1, 2)
plt.plot(freq_axis, amp)
plt.title("麦克风信号 频谱")
plt.xlabel("频率 (Hz)")
plt.ylabel("幅度")
plt.xlim(0, 10000)
plt.grid(True)

plt.tight_layout()
plt.show()