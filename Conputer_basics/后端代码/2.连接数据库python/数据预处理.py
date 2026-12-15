"""
手写 PCA 完整实现（带注释）
- 读取本地图片（支持 jpg/png/bmp，递归子目录）
- 预处理：灰度化、resize、展平
- 两种 PCA 实现：SVD（推荐）与协方差矩阵的特征分解（直观）
- 投影 -> 得到低维特征；展示 eigenfaces 和重建示例
"""

import os
from glob import glob
import numpy as np
from PIL import Image
import matplotlib.pyplot as plt
from PIL import Image, ImageOps
import dlib
import cv2

# -----------------------------

# 配置
# -----------------------------
data_dir = r"D:\xianxingdaishu\pca\date\班级数据"
img_size = (128, 128)   # 缩放尺寸
k = 100                 # 目标主成分数（降到 k 维）
exts = ["*.jpg", "*.png", "*.bmp"]

# -----------------------------
# 1) 读取并预处理图像
# -----------------------------
import cv2
import dlib
import numpy as np
from PIL import Image, ImageOps
from glob import glob
import os

detector = dlib.get_frontal_face_detector()
predictor = dlib.shape_predictor("shape_predictor_68_face_landmarks.dat")


# ----------------------------
#  光照归一化（可选：简单版）
# ----------------------------
def normalize_illumination(img):
    img = img.astype(np.float32) / 255.0
    img = img ** 0.8      # gamma 校正
    img = cv2.equalizeHist((img * 255).astype(np.uint8))
    return img

def crop_with_template(img, left_eye, right_eye, output_size=(128,128)):
    """
    img: 灰度图 (numpy array)
    left_eye/right_eye: dlib 对齐后的眼睛位置（在对齐后坐标）
    """

    # 眼睛距离（缩放参考）
    d = np.linalg.norm(np.array(left_eye) - np.array(right_eye))

    # 眼睛中点
    ex = (left_eye[0] + right_eye[0]) / 2
    ey = (left_eye[1] + right_eye[1]) / 2

    # ---- 模板参数（可微调） ----
    w = int(2.0 * d)   # 水平方向覆盖 2 倍眼距
    h = int(2.5 * d)   # 垂直方向覆盖 2.5 倍眼距

    x1 = int(ex - w/2)
    y1 = int(ey - 0.5*d)
    x2 = x1 + w
    y2 = y1 + h

    # 边界保护
    x1 = max(0, x1); y1 = max(0, y1)
    x2 = min(img.shape[1], x2); y2 = min(img.shape[0], y2)

    crop = img[y1:y2, x1:x2]

    # 统一缩放至 128×128
    crop = cv2.resize(crop, output_size)

    return crop

# ----------------------------
#   使用 5 个关键点做仿射对齐
# ----------------------------
def align_face(pil_img, output_size=(128, 128)):
    img = np.array(pil_img.convert("RGB"))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    faces = detector(gray)
    if len(faces) == 0:
        return pil_img.convert("L")

    face = faces[0]
    shape = predictor(gray, face)

    # 5 点
    left_eye = np.mean([(shape.part(36).x, shape.part(36).y),
                        (shape.part(39).x, shape.part(39).y)], axis=0)
    right_eye = np.mean([(shape.part(42).x, shape.part(42).y),
                         (shape.part(45).x, shape.part(45).y)], axis=0)
    nose = (shape.part(30).x, shape.part(30).y)
    left_mouth = (shape.part(48).x, shape.part(48).y)
    right_mouth = (shape.part(54).x, shape.part(54).y)

    src_points = np.array([left_eye, right_eye, nose, left_mouth, right_mouth], dtype=np.float32)

    # 标准 128×128 模板点
    dst_points = np.array([
        [40, 48],  # 左眼
        [88, 48],  # 右眼
        [64, 72],  # 鼻尖
        [48, 96],  # 左嘴角
        [80, 96]   # 右嘴角
    ], dtype=np.float32)

    # 5 点仿射对齐
    M, _ = cv2.estimateAffinePartial2D(src_points, dst_points)
    aligned = cv2.warpAffine(img, M, output_size)

    # 转灰度
    aligned_gray = cv2.cvtColor(aligned, cv2.COLOR_BGR2GRAY)

    # ------⭕ 这里加入统一裁剪模板 ------
    # 注意：眼睛坐标要用对齐后的 dest 点
    cropped = crop_with_template(
        aligned_gray,
        left_eye=(40, 48),
        right_eye=(88, 48),
        output_size=output_size
    )
    # ------------------------------------

    # 光照归一化
    cropped = normalize_illumination(cropped)

    return Image.fromarray(cropped)


    
# ----------------------------
#   加载并处理图像
# ----------------------------
def load_images(folder, img_size=(128,128), exts=("*.jpg","*.png","*.bmp")):
    paths = []
    for e in exts:
        paths.extend(glob(os.path.join(folder, "**", e), recursive=True))

    imgs = []
    good_paths = []

    for p in paths:
        try:
            img = Image.open(p)
            img = ImageOps.exif_transpose(img)

            img = align_face(img, output_size=img_size)
            img = img.convert("L")

            arr = np.asarray(img, dtype=np.float32)
            imgs.append(arr.flatten())
            good_paths.append(p)

        except Exception as e:
            print("读取失败:", p, e)

    X = np.stack(imgs, axis=0) if len(imgs) > 0 else np.zeros((0, img_size[0]*img_size[1]))
    return X, good_paths




def load_images(folder, img_size=(128,128), exts=("*.jpg","*.png","*.bmp")):
    paths = []
    for e in exts:
        paths.extend(glob(os.path.join(folder, "**", e), recursive=True))

    imgs = []
    good_paths = []

    for p in paths:
        try:
            img = Image.open(p)
            img = ImageOps.exif_transpose(img)  # ← 自动修正旋转方向
            img = img.convert("L")              # ← 转灰度
            img = align_face(img)
            if img.mode != "L":
                img = img.convert("L")  
            img = img.resize(img_size)          # ← 统一尺寸

            arr = np.asarray(img, dtype=np.float32)
            imgs.append(arr.flatten())          # 展平
            good_paths.append(p)

        except Exception as e:
            print("读取失败:", p, e)

    # 组合矩阵
    if len(imgs) > 0:
        X = np.stack(imgs, axis=0)
    else:
        X = np.zeros((0, img_size[0]*img_size[1]))

    return X, good_paths

    X = np.stack(imgs, axis=0) if len(imgs) > 0 else np.zeros((0, img_size[0]*img_size[1]))
    return X, good_paths

X, paths = load_images(data_dir, img_size=img_size, exts=exts)
N, D = X.shape
print("读取图片数量:", N, "单张展平维度:", D)

if N == 0:
    raise RuntimeError("没有读取到任何图片，请确认路径和格式是否正确。")

# -----------------------------
# 2) 计算均值并中心化（zero-mean）
# -----------------------------
mean_vector = X.mean(axis=0)    # (D,)
Xc = X - mean_vector            # (N, D)
print("均值向量 shape:", mean_vector.shape, "中心化后 Xc shape:", Xc.shape)

# -----------------------------
# 3A) PCA 方法一：SVD（推荐）
#    Xc = U * S * Vt  -> Vt 的行就是主成分方向（在原始像素空间）
# -----------------------------
def pca_svd(Xc, k):
    # Xc: (N, D)
    # 使用经济型 SVD（full_matrices=False）更省内存
    # 注意：对大型 D 或 N 都可以用，但耗时取决于 min(N, D)
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)  # U:(N,m), S:(m,), Vt:(m,D), m=min(N,D)
    components = Vt[:k, :]            # (k, D) - 每一行是一个主成分 (v_i^T)
    explained_variance = (S**2) / (N - 1) if N > 1 else S**2
    explained_variance = explained_variance[:k]
    # 投影：Y = Xc @ components.T  -> (N, k)
    Y = Xc @ components.T
    return components, explained_variance, Y

components_svd, ev_svd, Y_svd = pca_svd(Xc, min(k, min(N, D)))
print("SVD PCA 完成。components shape:", components_svd.shape, "Y shape:", Y_svd.shape)

# -----------------------------
# 3B) PCA 方法二：协方差矩阵 + 特征分解（直观）
#    当 D 不是很大时可用（C = (1/(N-1)) Xc^T Xc，大小 D x D）
# -----------------------------
def pca_cov_eig(Xc, k):
    # Xc: (N, D)
    N = Xc.shape[0]
    cov = (Xc.T @ Xc) / (N - 1)    # D x D
    # 对称矩阵用 eigh 更稳定（按升序返回）
    eigvals, eigvecs = np.linalg.eigh(cov)  # eigvals: (D,), eigvecs: (D,D) 列是特征向量
    # 将特征值按降序排列
    idx = eigvals.argsort()[::-1]
    eigvals = eigvals[idx]
    eigvecs = eigvecs[:, idx]
    components = eigvecs[:, :k].T   # 变成 (k, D) 与 SVD 输出格式一致
    Y = Xc @ components.T           # (N, k)
    return components, eigvals[:k], Y

# 仅在 D 可承受时运行（D^2 内存/计算）
if D <= 5000:  # 经验阈值，可根据内存调整
    components_cov, ev_cov, Y_cov = pca_cov_eig(Xc, min(k, D))
    print("协方差 PCA 完成。components shape:", components_cov.shape, "Y shape:", Y_cov.shape)
else:
    print("D 很大，跳过协方差矩阵法以节省内存（推荐使用 SVD 方法）")

# -----------------------------
# 4) 可视化：显示前几个 Eigenfaces（主成分），以及重建示例
# -----------------------------
def show_eigenfaces(components, mean_vector, img_size, n_show=9):
    # components: (k, D)
    n_show = min(n_show, components.shape[0])
    plt.figure(figsize=(8,8))
    for i in range(n_show):
        comp = components[i].reshape(img_size)
        # 为可视化，将主成分标准化到 [0,1]
        comp_norm = (comp - comp.min()) / (comp.max() - comp.min() + 1e-12)
        plt.subplot(int(np.sqrt(n_show))+1, int(np.sqrt(n_show))+1, i+1)
        plt.imshow(comp_norm, cmap='gray')
        plt.title(f"PC {i+1}")
        plt.axis('off')
    plt.suptitle("前若干主成分（Eigenfaces）")
    plt.show()

def reconstruct_sample(Y, components, mean_vector, sample_idx=0):
    # Y: (N,k), components: (k,D), mean_vector: (D,)
    coeffs = Y[sample_idx]                    # (k,)
    rec = coeffs @ components                 # (D,)
    rec = rec + mean_vector                   # 加回均值得到重建图像
    return rec.reshape(img_size)

# 显示前 9 个 Eigenfaces（SVD 结果）
show_eigenfaces(components_svd, mean_vector, img_size, n_show=9)

# 重建第0张图像（示例）
rec0 = reconstruct_sample(Y_svd, components_svd, mean_vector, sample_idx=0)
orig0 = X[0].reshape(img_size)

plt.figure(figsize=(6,3))
plt.subplot(1,2,1); plt.imshow(orig0, cmap='gray'); plt.title("原图 (灰度)"); plt.axis('off')
plt.subplot(1,2,2); plt.imshow(rec0, cmap='gray'); plt.title(f"重建 (k={components_svd.shape[0]})"); plt.axis('off')
plt.show()

# -----------------------------
# 5) 保存结果（可选）
# -----------------------------
np.save("pca_mean_hand.npy", mean_vector)
np.save("pca_components_hand.npy", components_svd)   # (k, D)
np.save("pca_proj_hand.npy", Y_svd)                  # (N, k)
print("均值、主成分、投影特征已保存为 npy 文件。")

import numpy as np
import matplotlib.pyplot as plt

def show_pc_heatmaps(components, img_size=(128,128), n_show=9):
    H, W = img_size
    n = min(n_show, components.shape[0])

    plt.figure(figsize=(14, 14))

    for i in range(n):
        pc = components[i].reshape(H, W)
        heat = np.abs(pc)   # 强度热力图（绝对值）

        plt.subplot(3, 3, i+1)
        plt.imshow(heat, cmap='hot')
        plt.title(f"PC {i+1}")
        plt.axis("off")

    plt.tight_layout()
    plt.show()

show_pc_heatmaps(components_svd, img_size=(128,128), n_show=9)

