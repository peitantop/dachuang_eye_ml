#!/bin/bash

# 眼科疾病诊断系统部署脚本
# 适用于Ubuntu/CentOS系统

set -e

echo "🚀 开始部署眼科疾病诊断系统..."

# 检查操作系统
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$NAME
    VER=$VERSION_ID
else
    echo "无法检测操作系统版本"
    exit 1
fi

echo "检测到操作系统: $OS $VER"

# 安装Docker
install_docker() {
    echo "📦 安装Docker..."
    
    if command -v docker &> /dev/null; then
        echo "Docker已安装，版本: $(docker --version)"
        return 0
    fi
    
    if [[ "$OS" == *"Ubuntu"* ]]; then
        # Ubuntu安装Docker
        sudo apt-get update
        sudo apt-get install -y apt-transport-https ca-certificates curl gnupg lsb-release
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
        echo "deb [arch=amd64 signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
        sudo apt-get update
        sudo apt-get install -y docker-ce docker-ce-cli containerd.io
    elif [[ "$OS" == *"CentOS"* ]] || [[ "$OS" == *"Red Hat"* ]]; then
        # CentOS/RHEL安装Docker
        sudo yum install -y yum-utils
        sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
        sudo yum install -y docker-ce docker-ce-cli containerd.io
    else
        echo "不支持的操作系统: $OS"
        exit 1
    fi
    
    # 启动Docker服务
    sudo systemctl start docker
    sudo systemctl enable docker
    
    # 将当前用户添加到docker组
    sudo usermod -aG docker $USER
    
    echo "Docker安装完成"
}

# 安装Docker Compose
install_docker_compose() {
    echo "📦 安装Docker Compose..."
    
    if command -v docker-compose &> /dev/null; then
        echo "Docker Compose已安装，版本: $(docker-compose --version)"
        return 0
    fi
    
    # 安装最新版本的Docker Compose
    sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
    
    echo "Docker Compose安装完成"
}

# 配置防火墙
configure_firewall() {
    echo "🔥 配置防火墙..."
    
    if command -v ufw &> /dev/null; then
        # Ubuntu UFW
        sudo ufw allow 5000/tcp
        sudo ufw allow ssh
        echo "UFW防火墙配置完成"
    elif command -v firewall-cmd &> /dev/null; then
        # CentOS firewalld
        sudo firewall-cmd --permanent --add-port=5000/tcp
        sudo firewall-cmd --permanent --add-service=ssh
        sudo firewall-cmd --reload
        echo "firewalld防火墙配置完成"
    else
        echo "未检测到防火墙，请手动开放5000端口"
    fi
}

# 创建必要的目录
create_directories() {
    echo "📁 创建必要的目录..."
    
    # 创建模型目录
    sudo mkdir -p /opt/eye-disease/fuchuang_uestc
    sudo mkdir -p /opt/eye-disease/model
    
    # 设置权限
    sudo chown -R $USER:$USER /opt/eye-disease
    
    echo "目录创建完成"
}

# 部署应用
deploy_application() {
    echo "🚀 部署应用..."
    
    # 切换到应用目录
    cd /opt/eye-disease
    
    # 检查模型文件
    if [ ! -f "fuchuang_uestc/best_model_06.pth" ]; then
        echo "⚠️  警告: 模型文件不存在，请将训练好的模型文件放在 fuchuang_uestc/best_model_06.pth"
        echo "   或者修改app.py中的模型路径"
    fi
    
    # 构建并启动容器
    echo "构建Docker镜像..."
    docker-compose build
    
    echo "启动服务..."
    docker-compose up -d
    
    echo "应用部署完成"
}

# 检查服务状态
check_status() {
    echo "🔍 检查服务状态..."
    
    # 等待服务启动
    sleep 10
    
    # 检查容器状态
    echo "容器状态:"
    docker-compose ps
    
    # 检查健康状态
    echo "健康检查:"
    if command -v curl &> /dev/null; then
        curl -s http://localhost:5000/health | python3 -m json.tool 2>/dev/null || echo "健康检查失败"
    else
        echo "curl未安装，无法进行健康检查"
    fi
    
    echo "服务状态检查完成"
}

# 显示使用说明
show_instructions() {
    echo ""
    echo "🎉 部署完成！"
    echo ""
    echo "📋 使用说明:"
    echo "1. Web界面: http://$(hostname -I | awk '{print $1}'):5000"
    echo "2. 健康检查: http://$(hostname -I | awk '{print $1}'):5000/health"
    echo "3. API接口: http://$(hostname -I | awk '{print $1}'):5000/api/predict"
    echo ""
    echo "🔧 管理命令:"
    echo "查看日志: docker-compose logs -f"
    echo "重启服务: docker-compose restart"
    echo "停止服务: docker-compose down"
    echo "更新服务: docker-compose pull && docker-compose up -d"
    echo ""
    echo "⚠️  注意事项:"
    echo "1. 确保模型文件已放置在正确位置"
    echo "2. 检查防火墙是否开放5000端口"
    echo "3. 如需外网访问，请配置域名和SSL证书"
}

# 主函数
main() {
    echo "开始部署眼科疾病诊断系统..."
    echo "操作系统: $OS $VER"
    echo ""
    
    # 检查是否为root用户
    if [ "$EUID" -eq 0 ]; then
        echo "❌ 请不要使用root用户运行此脚本"
        exit 1
    fi
    
    # 执行部署步骤
    install_docker
    install_docker_compose
    configure_firewall
    create_directories
    deploy_application
    check_status
    show_instructions
}

# 运行主函数
main "$@"
