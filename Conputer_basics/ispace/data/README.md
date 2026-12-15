# 会议室预约系统 - 后端 API

基于 Flask 的会议室预约管理系统后端服务，支持用户管理、预约管理、人脸识别等功能。

## 📋 功能特性

- ✅ 用户注册与登录（JWT认证）
- ✅ 管理员审核机制
- ✅ 会议室预约与冲突检测
- ✅ 人脸识别录入与验证
- ✅ 预约状态管理
- ✅ 实时会议室状态查询

## 🛠️ 技术栈

- **框架**: Flask 2.2.2
- **数据库**: MySQL (PyMySQL)
- **认证**: JWT (PyJWT)
- **人脸识别**: DeepFace + FaceNet512
- **图像处理**: OpenCV, Pillow

## 📦 项目结构

```
.
├── all_server_open.py      # 主应用入口
├── db_configuration.py     # 数据库配置
├── user_login.py           # 登录模块
├── user_add.py             # 注册模块
├── booking.py              # 预约模块
├── admin.py                # 管理员模块
├── face.py                 # 人脸识别模块
├── requirements.txt        # 依赖列表
├── .env.example            # 环境变量示例
├── run.sh                  # Linux/Mac 启动脚本
├── run.bat                 # Windows 启动脚本
└── README.md               # 本文件
```

## 🚀 快速开始

### 1. 环境要求

- Python 3.8+
- MySQL 5.7+
- pip

### 2. 安装步骤

#### 方法一：使用启动脚本（推荐）

**Linux/Mac:**
```bash
chmod +x run.sh
./run.sh
```

**Windows:**
```cmd
run.bat
```

#### 方法二：手动安装

```bash
# 1. 创建虚拟环境
python3 -m venv venv

# 2. 激活虚拟环境
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入你的配置

# 5. 运行服务器
python all_server_open.py
```

### 3. 数据库配置

执行提供的 SQL 脚本创建数据库表：

```sql
-- 创建数据库
CREATE DATABASE ClassDB;

-- 执行 SQL 脚本（见文档中的完整SQL）
```

### 4. 环境变量配置

复制 `.env.example` 为 `.env`，并修改配置：

```env
# 数据库配置
MYSQL_HOST=your_host
MYSQL_USER=your_user
MYSQL_PASSWORD=your_password
MYSQL_DB=ClassDB
MYSQL_PORT=3306

# JWT密钥（生产环境必须修改）
JWT_SECRET_KEY=your_random_secret_key

# 人脸识别阈值 (可选)
FACE_THRESHOLD=0.40
```

## 📡 API 接口

### 用户相关

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/user/add` | POST | 用户注册 |
| `/api/user/login` | POST | 用户登录 |
| `/api/user/verify-token` | POST | 验证令牌 |

### 预约相关

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/rooms` | GET | 获取会议室列表 |
| `/api/booking/create` | POST | 创建预约 |
| `/api/bookings/my?userId=X` | GET | 获取我的预约 |
| `/api/booking/cancel` | POST | 取消预约 |

### 管理员相关

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/admin/pending-users` | GET | 待审核用户 |
| `/api/admin/approve-user` | POST | 审批用户 |
| `/api/admin/all-bookings` | GET | 所有预约 |
| `/api/admin/update-booking-status` | POST | 更新预约状态 |

### 人脸识别

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/upload` | POST | 录入人脸 |
| `/api/verify` | POST | 验证人脸 |

## 🔧 配置说明

### 人脸识别阈值调整

在 `.env` 文件中设置 `FACE_THRESHOLD`:

- `0.30` - 严格模式（误识率低，拒绝率高）
- `0.40` - 平衡模式（推荐）
- `0.50` - 宽松模式（误识率高，拒绝率低）

### CORS 配置

开发环境可以使用 `*` 允许所有域名：
```env
ALLOWED_ORIGINS=*
```

生产环境应指定具体域名：
```env
ALLOWED_ORIGINS=https://yourdomain.com,https://app.yourdomain.com
```

## ⚠️ 注意事项

1. **首次运行**: DeepFace会自动下载模型文件（约200MB），需要良好的网络环境
2. **密钥安全**: 生产环境必须修改 `JWT_SECRET_KEY`
3. **数据库连接**: 确保数据库服务可访问
4. **端口占用**: 默认使用5000端口，可通过环境变量修改

## 🐛 常见问题

### 1. DeepFace 安装失败

```bash
# 尝试单独安装
pip install deepface
pip install tf-keras

# 如果仍然失败，可能需要安装 TensorFlow
pip install tensorflow==2.15.0
```

### 2. 数据库连接失败

- 检查数据库服务是否运行
- 验证连接信息是否正确
- 确认防火墙规则允许连接

### 3. 人脸识别不准确

- 调整 `FACE_THRESHOLD` 值
- 确保光线充足
- 保持面部正对摄像头
- 避免佩戴口罩或帽子

## 📝 开发建议

### 生产环境部署

1. 使用 `gunicorn` 运行：
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 all_server_open:create_app()
```

2. 使用 Nginx 反向代理

3. 配置 HTTPS

4. 设置日志记录

### 性能优化

- 启用数据库连接池
- 添加 Redis 缓存
- 使用 CDN 加速静态资源

## 📄 许可证

本项目仅供学习使用，不建议用于商业用途。

## 👥 贡献

欢迎提交 Issue 和 Pull Request！

## 📧 联系方式

如有问题，请通过 Issue 提问。