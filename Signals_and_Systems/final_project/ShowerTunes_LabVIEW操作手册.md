# ShowerTunes LabVIEW LMS 仿真 —— 详细操作手册

> **对应项目**：ShowerTunes（数字信号处理期末项目）
> **目标**：使用 LabVIEW 搭建 LMS 自适应滤波器，验证淋浴噪声降噪效果
> **算法参数**：滤波器阶数 N=64，步长 μ=0.02，采样率 fs=44.1kHz
> **目标性能**：SNR 改善量 ≥ 12dB，收敛时间 ~23ms

---

## 准备工作

**确认已安装：**
- LabVIEW 2019 或以上版本
- NI Sound and Vibration Toolkit（用于读 WAV 文件；如未装可用替代方案）
- NI Signal Processing Toolkit（提供 LMS VI；如未装可自己搭建算法）
- 6 个 WAV 文件已放好路径：`D:\course\Signals_and_Systems\final_project\audio_ready\`

**音频文件清单：**
```
ref_low.wav     ← 参考信号_低档水压
ref_mid.wav     ← 参考信号_中档水压
ref_high.wav    ← 参考信号_高档水压
mix_low.wav     ← 主麦信号_低档水压（水声+音乐）
mix_mid.wav     ← 主麦信号_中档水压
mix_high.wav    ← 主麦信号_高档水压
```

---

## 第一步：新建 VI

```
1. 打开 LabVIEW
2. 菜单：File → New VI
3. 菜单：File → Save As
   保存路径：D:\course\Signals_and_Systems\final_project\
   文件名：LMS_ShowerTunes.vi
   点 Save
```

这时候你会看到两个窗口：
- **前面板（Front Panel）**：白色背景，放控件
- **程序框图（Block Diagram）**：灰色背景，放函数

按 **Ctrl+E** 在两窗口间切换。

---

## 第二步：前面板设计

### 怎么打开控件面板

右键点前面板空白处 → 弹出 **Controls 面板**（如果没弹出，点菜单 View → Controls Palette）

---

### 控件清单（共 11 个）

| 编号 | 控件名称 | 类型 | 路径 | 默认值/说明 |
|:----:|---------|-----|------|------------|
| 1 | 参考信号路径（x）| File Path Control | Controls → Modern → String & Path → File Path Control | 选 ref_low.wav |
| 2 | 混合信号路径（d）| File Path Control | Controls → Modern → String & Path → File Path Control | 选 mix_low.wav |
| 3 | 滤波器阶数 N | Numeric Control | Controls → Modern → Numeric → Numeric Control | 64（I32 整数）|
| 4 | 步长 μ | Numeric Control | Controls → Modern → Numeric → Numeric Control | 0.02（DBL 双精度）|
| 5 | 停止按钮 | Stop Button | Controls → Modern → Boolean → Stop Button | 默认 |
| 6 | x(n) 参考信号 | Waveform Graph | Controls → Modern → Graph → Waveform Graph | 显示原始参考麦信号 |
| 7 | d(n) 主麦信号 | Waveform Graph | Controls → Modern → Graph → Waveform Graph | 显示主麦混合信号（降噪前）|
| 8 | e(n) 误差信号 | Waveform Graph | Controls → Modern → Graph → Waveform Graph | 显示降噪后的误差信号（音乐）|
| 9 | y(n) 估计的噪声 | Waveform Graph | Controls → Modern → Graph → Waveform Graph | 显示估计出的水声分量 |
| 10 | SNR 改善量 (dB) | Numeric Indicator | Controls → Modern → Numeric → Numeric Indicator | 小数点后 2 位 |
| 11 | 运行状态 | String Indicator | Controls → Modern → String & Path → String Indicator | 显示"正在处理低档..."等 |

---

### 逐个放置详细操作

#### 控件 1&2：WAV 文件路径输入

```
1. 右键前面板 → Controls → Modern → String & Path → File Path Control
2. 点击放置，双击标签改名为"参考信号路径（x）"
3. 重复一次，改名为"混合信号路径（d）"
4. 放在前面板左上角
```

#### 控件 3：滤波器阶数 N

```
1. 右键 → Controls → Modern → Numeric → Numeric Control
2. 放置，双击标签改名为"滤波器阶数 N"
3. 右键控件 → Properties → Data Type → 改为 I32（整数）
4. 在控件上直接输入默认值：64
```

#### 控件 4：步长 μ

```
1. 再放一个 Numeric Control
2. 改名为"步长 μ"
3. 数据类型保持 DBL（双精度浮点）
4. 默认值输入：0.02
```

#### 控件 5：停止按钮

```
1. 右键 → Controls → Modern → Boolean → Stop Button
2. 放到右上角
3. 不用改名，保持"Stop"
```

#### 控件 6–9：4 个波形图

```
1. 右键 → Controls → Modern → Graph → Waveform Graph
2. 放置，分别改名为：
   · "x(n) 参考信号"
   · "d(n) 主麦信号（降噪前）"
   · "e(n) 误差信号（降噪后音乐）"
   · "y(n) 估计的噪声"
3. 右键图 → Properties → Format：
   - X轴：Time（时间轴）
   - Y轴：Amplitude
4. 图的大小：拖拽右下角拉大一些
```

#### 控件 10：SNR 改善量显示

```
1. 右键 → Controls → Modern → Numeric → Numeric Indicator（注意是 Indicator 不是 Control）
2. 改名为"SNR 改善量 (dB)"
3. 右键 → Properties → Format → 小数点后保留 2 位
```

#### 控件 11：状态文字显示

```
1. 放置，改名为"运行状态"
2. 用于显示"正在处理低档..."等提示文字
```

---

### 前面板布局建议

```
┌──────────────────────────────────────────────────────────┐
│  参考信号路径（x）: [___文件路径___▼]    [Stop]          │
│  混合信号路径（d）: [___文件路径___▼]                    │
│  滤波器阶数 N: [64]   步长 μ: [0.02]   SNR改善量: [0.00] │
│  运行状态: [_________________]                           │
├────────────────┬─────────────────────────────────────────┤
│ x(n) 参考信号  │ d(n) 主麦信号（降噪前）                  │
│                │                                         │
├────────────────┼─────────────────────────────────────────┤
│ e(n) 误差信号  │ y(n) 估计的噪声                          │
│ （降噪后音乐） │                                         │
└────────────────┴─────────────────────────────────────────┘
```

---

## 第三步：程序框图设计

按 **Ctrl+E** 切换到程序框图。

### 怎么打开函数面板

右键点程序框图空白处 → 弹出 **Functions 面板**

---

### 整体结构：放一个 For 循环

> **为什么用 For 循环？** 我们要对 3 组文件（低/中/高）依次处理，一个外层循环跑 3 次就行。

**路径**：Functions → Programming → Structures → **For Loop**

```
1. 右键框图 → Functions → Programming → Structures → For Loop
2. 在框图中画一个大矩形（占满大部分区域）
3. 在 For Loop 左上角的 N 端子上，右键 → Create Constant
4. 输入值：3（跑 3 档：低/中/高）
```

---

### 模块一：读取 WAV 文件

**路径**：Functions → Programming → File I/O → Sound File Operations → **Sound File Read.vi**

> 如果找不到，换路径：Functions → Measurement I/O → Sound and Vibration → Sound File Read.vi

```
For 循环外面放 2 个 Sound File Read.vi：
（分别读 x 和 d，因为要先读完整个文件再处理）

1. 右键框图 → Functions → Programming → File I/O →
   Sound File Operations → Sound File Read.vi
   放在 For 循环左侧外部

2. 复制一份（Ctrl+D），共 2 个

3. 第 1 个（读 x）：
   · 左端"file path"端子 → 连前面板的"参考信号路径（x）"
   · 右端"data"输出 → 用隧道接入 For 循环（作为数组索引）

4. 第 2 个（读 d）：
   · "file path"→ 连"混合信号路径（d）"
   · "data"输出 → 同样接入 For 循环

5. 两个VI的"error out"端子 → 右键 → Create Indicator（方便调试看错误）
```

**关键连线：** `data` 输出端子连到 For 循环左边框上会出现"隧道"（小方块），右键隧道 → **Indexing** 勾掉 → 选 **Auto-index**（这样每次循环自动取对应文件）

---

### 模块二：信号归一化

**目的**：把信号幅度归一化到 [-1, 1]，避免算法发散。

**路径**：Functions → Mathematics → Array Operations → **Array Max & Min**

```
For 循环内部：

1. 放置 Array Max & Min：
   右键 → Functions → Mathematics → Array Operations → Array Max & Min
   · 输入：x(n) 数组（来自 Sound File Read.vi 的 data）
   · 输出：max_x（最大绝对值）

2. 取绝对值：
   Functions → Numeric → Absolute Value
   · 输入：max_x

3. 归一化用除法：
   右键 → Functions → Numeric → Divide
   · 上输入：x(n) 数组
   · 下输入：max_x_abs（绝对值）
   · 输出：x_norm

4. 对 d(n) 做同样操作（Array Max & Min → Abs → Divide）→ d_norm
```

---

### 模块三：LMS 自适应滤波核心

两种方案可选，新手推荐方案 A。

---

#### 方案 A：使用 LabVIEW 内置 LMS VI（推荐）

**路径**：Functions → Signal Processing → Filters → **Adaptive Filter → LMS Adaptive Filter.vi**

> 如果没安装 Signal Processing Toolkit，看方案 B。

```
1. 找到 LMS Adaptive Filter.vi 放入 For 循环内

2. 连线：
   · "desired input d(n)" 端子 → d_norm 数组
   · "reference input x(n)" 端子 → x_norm 数组
   · "filter length" 端子 → 右键 Create Constant → 输入 64
   · "mu (step size)" 端子 → 右键 Create Constant → 输入 0.02
   
3. 输出连线：
   · "error output e(n)" → 连到前面板 e(n) 波形图
   · "output y(n)" → 连到前面板 y(n) 波形图
   · "filter coefficients" → 右键 Create Indicator（可不显示）
```

---

#### 方案 B：自己搭建 LMS 算法（熟悉原理用）

在 For 循环内，再嵌套一个 **While Loop** 处理每个采样点：

**外层 While Loop 结构：**

```
Functions → Programming → Structures → While Loop
在其中：
  ·  循环变量 i 代表当前采样点编号（0 到 总长-1）
  · 用 Shift Register 保存权重数组 w
```

**Shift Register 怎么用：**
```
1. 右键 While Loop 左边框 → Add Shift Register
   （左边出现三角形向下，右边出现三角形向上）
2. 左边接入初始值：全零的 64 元素数组
   右键 → Functions → Array → Initialize Array
   · element：0.0（DBL）
   · dimensions：64
3. 右边的 Shift Register 接更新后的 w 数组
```

**卷积计算 y(n) = Σ w(k)·x(n-k)：**
```
1. 嵌套一个内层 For Loop，循环次数 = 64
2. 内层 For Loop 内：
   · 从 x 数组取 x(n-k)：
     Functions → Array → Index Array
     · 数组：x_norm
     · 索引：(i - loop_index)，当 < 0 时取 0
   · 乘以 w(k)：Functions → Numeric → Multiply
   · 累加：Functions → Numeric → Add + Shift Register
3. 输出 y(n) = 内层 For Loop 的累加结果
```

**误差 e(n) = d(n) - y(n)：**
```
Functions → Numeric → Subtract
· 上输入：d_norm 第 i 个元素（用 Index Array 取出）
· 下输入：y(n)
· 输出：e(n)（单个值）
```

**权重更新 w(k) = w(k) + μ·e(n)·x(n-k)：**
```
1. 内层 For Loop 内再遍历 64 次：
   · 计算 δw(k) = μ · e(n) · x(n-k)
     Multiply × 3 个：μ、e(n)、x(n-k)
   · 加到旧 w(k)：
     Index Array 取 w(k) → Add → Replace Array Subset 更新
   
2. 更新后的 w 数组 → 接 Shift Register 右端
```

**把每步 e(n) 收集成数组：**
```
While Loop 右端加一个 Tunnel：
· 右键 While Loop 右边框 → 让 e(n) 出来
· While Loop 外用 Build Array 把每步的 e(n) 拼成完整的 e 数组
（更简单：右键 While Loop 右边框的隧道 → Enable Indexing，这样自动累积）
```

---

### 模块四：计算 SNR

放在 For 循环内，LMS 之后。

**路径**：Functions → Signal Processing → Waveform Measurements → **Mean Power**

```
计算降噪前 SNR（d 中的信号段 vs 噪声段）：

1. 取 d_norm 的前 N 点作为"纯噪声段"：
   Functions → Array → Array Subset
   · 数组：d_norm
   · index：0
   · length：22050（0.5秒 × 44100Hz，假设前0.5秒是纯水声）
   → 得到 noise_d

2. 计算噪声功率 P_noise：
   Functions → Signal Processing → Waveform Measurements → 
   Mean Square（均方值）
   · 输入：noise_d

3. 取 d_norm 的后半段作为"信号段"（含音乐的部分）：
   Array Subset：index = 22050，length = 剩余长度
   → 得到 signal_d

4. 计算信号功率 P_signal：Mean Square

5. SNR_before = 10·log10(P_signal / P_noise)：
   Functions → Numeric → Divide → Log10 → Multiply（×10）

6. 对 e(n) 做同样的操作 → SNR_after

7. SNR 改善量 = SNR_after - SNR_before：Subtract
   → 连到前面板的 SNR 改善量 Indicator
```

---

### 模块五：波形图输出

在 For 循环内：

```
每个信号分别连到对应的波形图：

1. x_norm → 前面板"x(n) 参考信号"Waveform Graph
   （直接连线，LabVIEW 会自动识别数组作为波形数据）

2. d_norm → 前面板"d(n) 主麦信号"Waveform Graph

3. e(n) 数组（LMS 输出）→ 前面板"e(n) 误差信号"Waveform Graph

4. y(n) 数组（LMS 输出）→ 前面板"y(n) 估计的噪声"Waveform Graph

🔑 设置采样率信息（让 X 轴显示时间而非点数）：
   Functions → Signal Processing → Waveform → Build Waveform
   · dt 端子：1/44100 ≈ 2.268e-5（每个采样点的时间间隔）
   · Y 端子：信号数组
   输出的 waveform 数据类型 → 接波形图，X 轴就会变成秒
```

---

### 模块六：循环状态文字提示

```
For 循环内放一个 Case Structure，根据循环索引 i 输出对应文字：

1. Functions → Programming → Structures → Case Structure
   · 选择端子（selector）连 For Loop 的循环变量 i
   
2. Case 0："正在处理低档水压..."
   Case 1："正在处理中档水压..."
   Case 2："正在处理高档水压..."
   
3. 每个 Case 内：右键 → String Constant，写文字，
   连到 For 循环右边框（Enable Indexing 关掉）→ 
   接前面板"运行状态"String Indicator
```

---

## 第四步：完整连线检查表

运行前按这个清单逐项检查：

| 检查点 | 应连状态 |
|--------|---------|
| Sound File Read.vi 的 error out | 有 Indicator 或 wire merge |
| LMS VI 的 mu 端子 | 连到 0.02 常量 |
| LMS VI 的 filter length | 连到 64 常量 |
| For Loop 的 N 端子 | 连到 3 常量 |
| 4 个波形图 | 均有数据连入 |
| Stop 按钮 | 连到 While Loop 停止条件（如有 While Loop）|
| SNR 改善量 | 最终结果连到 Indicator |

---

## 第五步：运行

```
1. 回到前面板（Ctrl+E 切换）

2. 在两个文件路径框里，点最右边的文件夹图标
   · 参考信号路径：选 ref_low.wav
   · 混合信号路径：选 mix_low.wav

3. 确认 N=64，μ=0.02

4. 点工具栏最左侧白色箭头（Run，快捷键 Ctrl+R）

5. 观察：
   · 4 个波形图应各自显示不同形态的信号
   · e(n) 波形在最初 ~23ms（约 1013 个采样点）后幅度应显著变小
   · SNR 改善量显示值应 ≥ 12dB

6. 依次换文件路径运行中档（mid）、高档（high），记录每次的 SNR 改善量
```

---

## 调参指南

| 现象 | 调整 |
|------|------|
| e(n) 一直震荡不收敛 | μ 调小（如 0.005）|
| e(n) 收敛太慢 | μ 调大（如 0.05）|
| 高频段降噪不彻底 | N 调大（如 128）|
| 算法发散（输出爆炸）| μ 调小，或检查 x(n) 是否归一化 |
| 收敛时间远超 23ms | 重新检查归一化，或增加 μ |

---

## 常见报错和解决方法

| 报错 | 原因 | 解决 |
|------|------|------|
| 白色箭头变成了断箭头 | 有未连线的必须端子 | Ctrl+E 切框图，找带有黑点的端子，右键 Create Constant |
| Sound File Read 报错 -47501 | 文件路径有中文 | 把文件移到纯英文路径 |
| 波形图全是直线 | data 输出为空数组 | 检查文件路径是否正确，Sound File Read 的 error 是否有值 |
| LMS VI 找不到 | 没有 Signal Processing Toolkit | 用方案 B 自搭，或 Help → Find Examples → "adaptive filter" |
| SNR 显示 NaN | 信号段功率计算有零 | 检查 Array Subset 的 index 和 length 是否超出数组范围 |
| LabVIEW 崩溃 | While Loop 没有退出条件 | 加上 i ≥ N 的判断条件 |

---

## 最终实验数据汇总表

运行完成后，把 3 档水压的结果填入下表：

| 档位 | SNR 改善量 (dB) | 收敛时间 (ms) | 是否达标 (≥12dB) |
|:----:|:-------------:|:------------:|:----------------:|
| 低档 | ___ | ___ | ✅ / ❌ |
| 中档 | ___ | ___ | ✅ / ❌ |
| 高档 | ___ | ___ | ✅ / ❌ |

> 全部达标即说明 LMS 自适应滤波器（N=64, μ=0.02）在淋浴噪声环境下能稳定工作。

---

## 快速上手路线（新手建议）

先只做一个**最小版本**，验证通后再加功能：

```
第1轮（10分钟）：
  · 只放 2 个 Sound File Read + 1 个 Waveform Graph
  · 确认 wav 文件能正常读出来并显示波形

第2轮（20分钟）：
  · 加入 LMS VI（用内置的，不自己写）
  · 连上 e(n) 输出到波形图
  · 确认 e(n) 有信号

第3轮（20分钟）：
  · 加 SNR 计算和数值显示
  · 加文件批量处理循环
```

这样分步走，每次只增加一个功能，遇到问题更容易定位。遇到具体错误信息截图给我，我帮你判断怎么改。

---

*文档版本：v1.0 | 适用 LabVIEW：2019+ | 创建日期：2026-06-17*
