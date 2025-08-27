@echo off
chcp 65001 >nul
echo 🚀 开始部署眼科疾病诊断系统...

REM 检查Docker是否安装
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker未安装，请先安装Docker Desktop
    echo 下载地址: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM 检查Docker Compose是否安装
docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker Compose未安装，请先安装Docker Compose
    pause
    exit /b 1
)

echo ✅ Docker环境检查通过

REM 创建必要的目录
if not exist "fuchuang_uestc" (
    echo 📁 创建模型目录...
    mkdir fuchuang_uestc
)

if not exist "model" (
    echo 📁 创建模型目录...
    mkdir model
)

REM 检查模型文件
if not exist "fuchuang_uestc\best_model_06.pth" (
    echo ⚠️  警告: 模型文件不存在
    echo 请将训练好的模型文件放在 fuchuang_uestc\best_model_06.pth
    echo 或者修改app.py中的模型路径
    echo.
)

REM 构建并启动容器
echo 🚀 构建Docker镜像...
docker-compose build

if %errorlevel% neq 0 (
    echo ❌ 构建失败
    pause
    exit /b 1
)

echo 🚀 启动服务...
docker-compose up -d

if %errorlevel% neq 0 (
    echo ❌ 启动失败
    pause
    exit /b 1
)

echo.
echo 🎉 部署完成！
echo.
echo 📋 使用说明:
echo 1. Web界面: http://localhost:5000
echo 2. 健康检查: http://localhost:5000/health
echo 3. API接口: http://localhost:5000/api/predict
echo.
echo 🔧 管理命令:
echo 查看日志: docker-compose logs -f
echo 重启服务: docker-compose restart
echo 停止服务: docker-compose down
echo.
echo ⚠️  注意事项:
echo 1. 确保模型文件已放置在正确位置
echo 2. 检查防火墙是否开放5000端口
echo 3. 如需外网访问，请配置域名和SSL证书
echo.

REM 等待服务启动
echo 等待服务启动...
timeout /t 10 /nobreak >nul

REM 检查服务状态
echo 🔍 检查服务状态...
docker-compose ps

echo.
echo 部署脚本执行完成！
pause
