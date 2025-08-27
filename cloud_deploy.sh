#!/bin/bash

# 眼科疾病诊断系统 - 云端部署自动化脚本
# 适用于Ubuntu/CentOS系统

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否为root用户
check_root() {
    if [ "$EUID" -eq 0 ]; then
        log_warning "检测到root用户，建议使用普通用户运行此脚本"
        read -p "是否继续？(y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
}

# 检测操作系统
detect_os() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$NAME
        VER=$VERSION_ID
    else
        log_error "无法检测操作系统版本"
        exit 1
    fi
    
    log_info "检测到操作系统: $OS $VER"
    
    if [[ "$OS" == *"Ubuntu"* ]]; then
        OS_TYPE="ubuntu"
    elif [[ "$OS" == *"CentOS"* ]] || [[ "$OS" == *"Red Hat"* ]]; then
        OS_TYPE="centos"
    else
        log_error "不支持的操作系统: $OS"
        exit 1
    fi
}

# 安装Docker
install_docker() {
    log_info "安装Docker..."
    
    if command -v docker &> /dev/null; then
        log_info "Docker已安装，版本: $(docker --version)"
        return 0
    fi
    
    if [ "$OS_TYPE" = "ubuntu" ]; then
        # Ubuntu安装Docker
        sudo apt-get update
        sudo apt-get install -y apt-transport-https ca-certificates curl gnupg lsb-release
        
        # 添加Docker官方GPG密钥
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
        
        # 添加Docker仓库
        echo "deb [arch=amd64 signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
        
        sudo apt-get update
        sudo apt-get install -y docker-ce docker-ce-cli containerd.io
        
    elif [ "$OS_TYPE" = "centos" ]; then
        # CentOS安装Docker
        sudo yum install -y yum-utils
        sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
        sudo yum install -y docker-ce docker-ce-cli containerd.io
    fi
    
    # 启动Docker服务
    sudo systemctl start docker
    sudo systemctl enable docker
    
    # 将当前用户添加到docker组
    sudo usermod -aG docker $USER
    
    log_success "Docker安装完成"
}

# 安装Docker Compose
install_docker_compose() {
    log_info "安装Docker Compose..."
    
    if command -v docker-compose &> /dev/null; then
        log_info "Docker Compose已安装，版本: $(docker-compose --version)"
        return 0
    fi
    
    # 安装最新版本的Docker Compose
    sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
    
    log_success "Docker Compose安装完成"
}

# 安装Nginx
install_nginx() {
    log_info "安装Nginx..."
    
    if command -v nginx &> /dev/null; then
        log_info "Nginx已安装，版本: $(nginx -v 2>&1)"
        return 0
    fi
    
    if [ "$OS_TYPE" = "ubuntu" ]; then
        sudo apt-get update
        sudo apt-get install -y nginx
    elif [ "$OS_TYPE" = "centos" ]; then
        sudo yum install -y nginx
    fi
    
    # 启动Nginx服务
    sudo systemctl start nginx
    sudo systemctl enable nginx
    
    log_success "Nginx安装完成"
}

# 配置防火墙
configure_firewall() {
    log_info "配置防火墙..."
    
    if command -v ufw &> /dev/null; then
        # Ubuntu UFW
        sudo ufw allow 22/tcp
        sudo ufw allow 80/tcp
        sudo ufw allow 443/tcp
        sudo ufw allow 5000/tcp
        sudo ufw --force enable
        log_success "UFW防火墙配置完成"
    elif command -v firewall-cmd &> /dev/null; then
        # CentOS firewalld
        sudo firewall-cmd --permanent --add-port=22/tcp
        sudo firewall-cmd --permanent --add-port=80/tcp
        sudo firewall-cmd --permanent --add-port=443/tcp
        sudo firewall-cmd --permanent --add-port=5000/tcp
        sudo firewall-cmd --reload
        log_success "firewalld防火墙配置完成"
    else
        log_warning "未检测到防火墙，请手动开放端口：22, 80, 443, 5000"
    fi
}

# 创建应用目录
create_directories() {
    log_info "创建应用目录..."
    
    # 创建应用目录
    sudo mkdir -p /opt/eye-disease
    sudo mkdir -p /opt/eye-disease/fuchuang_uestc
    sudo mkdir -p /opt/eye-disease/model
    sudo mkdir -p /opt/eye-disease/logs
    sudo mkdir -p /opt/eye-disease/backups
    
    # 设置权限
    sudo chown -R $USER:$USER /opt/eye-disease
    
    log_success "目录创建完成"
}

# 配置Nginx反向代理
configure_nginx() {
    log_info "配置Nginx反向代理..."
    
    # 创建Nginx配置
    sudo tee /etc/nginx/sites-available/eye-disease > /dev/null << 'EOF'
server {
    listen 80;
    server_name _;  # 匹配所有域名
    
    client_max_body_size 16M;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # 健康检查
    location /health {
        proxy_pass http://127.0.0.1:5000/health;
        access_log off;
    }
}
EOF
    
    # 启用配置
    if [ -d /etc/nginx/sites-enabled ]; then
        sudo ln -sf /etc/nginx/sites-available/eye-disease /etc/nginx/sites-enabled/
    else
        # CentOS Nginx配置
        sudo mv /etc/nginx/sites-available/eye-disease /etc/nginx/conf.d/eye-disease.conf
    fi
    
    # 测试配置
    sudo nginx -t
    
    # 重载Nginx
    sudo systemctl reload nginx
    
    log_success "Nginx配置完成"
}

# 创建系统服务
create_systemd_service() {
    log_info "创建系统服务..."
    
    sudo tee /etc/systemd/system/eye-disease.service > /dev/null << 'EOF'
[Unit]
Description=Eye Disease Diagnosis API
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/eye-disease
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF
    
    # 重载systemd
    sudo systemctl daemon-reload
    
    log_success "系统服务创建完成"
}

# 创建备份脚本
create_backup_script() {
    log_info "创建备份脚本..."
    
    cat > /opt/eye-disease/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/eye-disease/backups"
DATE=$(date +%Y%m%d_%H%M%S)

# 创建备份目录
mkdir -p $BACKUP_DIR

# 备份模型文件
if [ -d "fuchuang_uestc" ]; then
    tar -czf $BACKUP_DIR/model_$DATE.tar.gz fuchuang_uestc/
    echo "模型文件备份完成: model_$DATE.tar.gz"
fi

# 备份代码
tar -czf $BACKUP_DIR/code_$DATE.tar.gz --exclude=node_modules --exclude=__pycache__ --exclude=logs --exclude=backups .
echo "代码备份完成: code_$DATE.tar.gz"

# 删除7天前的备份
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

echo "备份完成: $DATE"
EOF
    
    chmod +x /opt/eye-disease/backup.sh
    
    # 添加到定时任务
    (crontab -l 2>/dev/null; echo "0 2 * * * /opt/eye-disease/backup.sh") | crontab -
    
    log_success "备份脚本创建完成"
}

# 创建监控脚本
create_monitor_script() {
    log_info "创建监控脚本..."
    
    cat > /opt/eye-disease/monitor.sh << 'EOF'
#!/bin/bash

# 检查Docker服务状态
if ! systemctl is-active --quiet docker; then
    echo "$(date): Docker服务未运行，正在重启..." >> /opt/eye-disease/logs/monitor.log
    sudo systemctl restart docker
fi

# 检查应用容器状态
cd /opt/eye-disease
if ! docker-compose ps | grep -q "Up"; then
    echo "$(date): 应用容器未运行，正在重启..." >> /opt/eye-disease/logs/monitor.log
    docker-compose up -d
fi

# 检查磁盘空间
DISK_USAGE=$(df / | tail -1 | awk '{print $5}' | sed 's/%//')
if [ $DISK_USAGE -gt 80 ]; then
    echo "$(date): 磁盘使用率过高: ${DISK_USAGE}%" >> /opt/eye-disease/logs/monitor.log
fi

# 检查内存使用
MEM_USAGE=$(free | grep Mem | awk '{printf("%.0f", $3/$2 * 100.0)}')
if [ $MEM_USAGE -gt 80 ]; then
    echo "$(date): 内存使用率过高: ${MEM_USAGE}%" >> /opt/eye-disease/logs/monitor.log
fi
EOF
    
    chmod +x /opt/eye-disease/monitor.sh
    
    # 添加到定时任务（每5分钟检查一次）
    (crontab -l 2>/dev/null; echo "*/5 * * * * /opt/eye-disease/monitor.sh") | crontab -
    
    log_success "监控脚本创建完成"
}

# 部署应用
deploy_application() {
    log_info "部署应用..."
    
    # 切换到应用目录
    cd /opt/eye-disease
    
    # 检查模型文件
    if [ ! -f "fuchuang_uestc/best_model_06.pth" ]; then
        log_warning "模型文件不存在，请将训练好的模型文件放在 fuchuang_uestc/best_model_06.pth"
        log_warning "或者修改app.py中的模型路径"
    fi
    
    # 构建并启动容器
    log_info "构建Docker镜像..."
    docker-compose build
    
    log_info "启动服务..."
    docker-compose up -d
    
    # 等待服务启动
    log_info "等待服务启动..."
    sleep 15
    
    # 检查服务状态
    if docker-compose ps | grep -q "Up"; then
        log_success "应用部署成功"
    else
        log_error "应用部署失败"
        docker-compose logs
        exit 1
    fi
}

# 配置SSL证书（可选）
configure_ssl() {
    read -p "是否配置SSL证书？(y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        log_info "配置SSL证书..."
        
        # 安装Certbot
        if [ "$OS_TYPE" = "ubuntu" ]; then
            sudo apt-get install -y certbot python3-certbot-nginx
        elif [ "$OS_TYPE" = "centos" ]; then
            sudo yum install -y certbot python3-certbot-nginx
        fi
        
        read -p "请输入域名: " DOMAIN
        
        if [ ! -z "$DOMAIN" ]; then
            # 更新Nginx配置
            sudo sed -i "s/server_name _;/server_name $DOMAIN;/" /etc/nginx/sites-available/eye-disease
            
            # 重载Nginx
            sudo systemctl reload nginx
            
            # 获取SSL证书
            sudo certbot --nginx -d $DOMAIN --non-interactive --agree-tos --email admin@$DOMAIN
            
            log_success "SSL证书配置完成"
        else
            log_warning "域名为空，跳过SSL配置"
        fi
    fi
}

# 显示部署结果
show_deployment_result() {
    log_success "部署完成！"
    echo
    echo "📋 部署信息:"
    echo "应用目录: /opt/eye-disease"
    echo "Web界面: http://$(hostname -I | awk '{print $1}'):80"
    echo "直接访问: http://$(hostname -I | awk '{print $1}'):5000"
    echo "健康检查: http://$(hostname -I | awk '{print $1}'):5000/health"
    echo
    echo "🔧 管理命令:"
    echo "查看状态: docker-compose ps"
    echo "查看日志: docker-compose logs -f"
    echo "重启服务: docker-compose restart"
    echo "停止服务: docker-compose down"
    echo "系统服务: sudo systemctl status eye-disease"
    echo
    echo "📁 重要目录:"
    echo "应用代码: /opt/eye-disease"
    echo "模型文件: /opt/eye-disease/fuchuang_uestc"
    echo "日志文件: /opt/eye-disease/logs"
    echo "备份文件: /opt/eye-disease/backups"
    echo
    echo "⚠️  注意事项:"
    echo "1. 确保模型文件已放置在正确位置"
    echo "2. 检查防火墙是否开放必要端口"
    echo "3. 如需外网访问，请配置域名和SSL证书"
    echo "4. 定期检查备份和监控日志"
}

# 主函数
main() {
    echo "🚀 开始云端部署眼科疾病诊断系统..."
    echo "操作系统: $OS $VER"
    echo
    
    # 执行部署步骤
    check_root
    detect_os
    install_docker
    install_docker_compose
    install_nginx
    configure_firewall
    create_directories
    configure_nginx
    create_systemd_service
    create_backup_script
    create_monitor_script
    deploy_application
    configure_ssl
    show_deployment_result
}

# 运行主函数
main "$@"
