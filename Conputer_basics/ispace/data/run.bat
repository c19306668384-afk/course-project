@echo off
chcp 65001 >nul
setlocal
title 会议室预约系统启动器

echo ======================================
echo       会议室预约系统启动脚本
echo ======================================

REM 1. 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 goto ERROR_PYTHON

REM 2. 检查虚拟环境是否存在，存在则直接跳转到运行
if exist "venv" goto RUN_SERVER

REM --- 如果没有环境，则执行以下安装步骤 ---
echo.
echo [检测] 未找到虚拟环境，正在首次构建...
echo [1/3] 创建 venv 文件夹...
python -m venv venv
if errorlevel 1 goto ERROR_VENV

echo [2/3] 激活环境...
call venv\Scripts\activate.bat

echo [3/3] 安装依赖库 - 请耐心等待...
REM 使用清华源加速
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 goto ERROR_PIP

echo.
echo 环境配置完成！

:RUN_SERVER
REM --- 启动服务区域 ---
REM 确保环境已激活
if exist "venv\Scripts\activate.bat" call venv\Scripts\activate.bat

echo.
echo ======================================
echo       正在启动 Flask 服务器...
echo    [请勿关闭此窗口，按 Ctrl+C 停止]
echo ======================================
echo.

python all_server_open.py

REM 如果程序异常退出
if errorlevel 1 goto ERROR_CRASH
pause
exit /b

REM --- 错误处理区域 ---
:ERROR_PYTHON
echo.
echo [错误] 未找到 Python！
echo 请先安装 Python 3.8+ 并务必勾选 "Add to PATH"。
pause
exit /b

:ERROR_VENV
echo.
echo [错误] 创建虚拟环境失败。请检查权限或 Python 安装。
pause
exit /b

:ERROR_PIP
echo.
echo [错误] 依赖安装失败。请检查网络连接。
pause
exit /b

:ERROR_CRASH
echo.
echo [警告] 服务器异常退出。请检查上方报错信息。
pause
exit /b