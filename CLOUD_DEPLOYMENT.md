# 🌐 眼科疾病诊断系统 - 云端部署详细方案

## 📋 部署前准备

### 1. 系统要求
- **CPU**: 4核以上（推荐8核）
- **内存**: 8GB以上（推荐16GB）
- **存储**: 50GB以上（推荐100GB）
- **操作系统**: Ubuntu 20.04+ 或 CentOS 7+
- **网络**: 公网IP，带宽5Mbps以上

### 2. 需要准备的文件
- 完整的项目代码
- 训练好的模型文件 `fuchuang_uestc/best_model_06.pth`
- 域名（可选，用于HTTPS）

## 🚀 方案一：阿里云ECS部署

### 步骤1：购买云服务器
1. 登录阿里云控制台
2. 选择ECS（云服务器）
3. 配置选择：
   - **实例规格**: ecs.g6.2xlarge（8核16G）
   - **镜像**: Ubuntu 20.04 64位
   - **存储**: 100GB SSD云盘
   - **网络**: 专有网络VPC，分配公网IP
   - **安全组**: 开放22(SSH)、80(HTTP)、443(HTTPS)、5000(应用)端口

### 步骤2：连接服务器
```bash
# Windows用户使用PuTTY或PowerShell
ssh root@你的服务器IP

# 更新系统
apt update && apt upgrade -y
```

### 步骤3：安装Docker环境
```bash
# 安装Docker
curl -fsSL https://get.docker.com | bash
systemctl start docker
systemctl enable docker

# 安装Docker Compose
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# 验证安装
docker --version
docker-compose --version
```

### 步骤4：上传项目代码
```bash
# 方法1：使用git（推荐）
apt install git -y
git clone <你的代码仓库地址>
cd dachuang_eye

# 方法2：使用scp上传
# 在本地执行：
scp -r ./dachuang_eye root@服务器IP:/root/

# 方法3：使用阿里云OSS
# 将代码打包上传到OSS，然后在服务器下载
```

### 步骤5：配置模型文件
```bash
# 创建模型目录
mkdir -p fuchuang_uestc
mkdir -p model

# 上传模型文件（使用scp或其他方式）
# 确保模型文件在 fuchuang_uestc/best_model_06.pth
```

### 步骤6：启动服务
```bash
# 构建并启动
docker-compose up -d

# 查看状态
docker-compose ps
docker-compose logs -f
```

### 步骤7：配置防火墙
```bash
# 开放5000端口
ufw allow 5000
ufw allow 22
ufw allow 80
ufw allow 443
ufw enable
```

## ☁️ 方案二：腾讯云CVM部署

### 步骤1：购买云服务器
1. 登录腾讯云控制台
2. 选择云服务器CVM
3. 配置选择：
   - **机型**: 标准型S5（8核16G）
   - **镜像**: Ubuntu Server 20.04 LTS 64位
   - **系统盘**: 100GB SSD云硬盘
   - **网络**: 基础网络或私有网络，分配公网IP
   - **安全组**: 开放22、80、443、5000端口

### 步骤2：连接服务器
```bash
ssh ubuntu@你的服务器IP

# 切换到root用户
sudo su -

# 更新系统
apt update && apt upgrade -y
```

### 步骤3：安装Docker环境
```bash
# 安装Docker
apt install docker.io -y
systemctl start docker
systemctl enable docker

# 安装Docker Compose
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# 验证安装
docker --version
docker-compose --version
```

### 步骤4：部署应用
```bash
# 上传代码（使用git或scp）
git clone <你的代码仓库地址>
cd dachuang_eye

# 启动服务
docker-compose up -d
```

## 🏢 方案三：华为云ECS部署

### 步骤1：购买云服务器
1. 登录华为云控制台
2. 选择弹性云服务器ECS
3. 配置选择：
   - **规格**: 通用计算型（8核16G）
   - **镜像**: Ubuntu 20.04 64位
   - **系统盘**: 100GB SSD
   - **网络**: 虚拟私有云VPC，分配弹性公网IP
   - **安全组**: 开放22、80、443、5000端口

### 步骤2：连接服务器
```bash
ssh root@你的服务器IP

# 更新系统
yum update -y  # CentOS系统
# 或
apt update && apt upgrade -y  # Ubuntu系统
```

### 步骤3：安装Docker环境
```bash
# CentOS系统
yum install -y docker
systemctl start docker
systemctl enable docker

# Ubuntu系统
apt install docker.io -y
systemctl start docker
systemctl enable docker

# 安装Docker Compose
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose
```

## 🔧 通用配置步骤

### 1. 配置Nginx反向代理（推荐）
```bash
# 安装Nginx
apt install nginx -y  # Ubuntu
# 或
yum install nginx -y  # CentOS

# 创建Nginx配置
cat > /etc/nginx/sites-available/eye-disease << 'EOF'
server {
    listen 80;
    server_name your-domain.com;  # 替换为你的域名
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # 上传文件大小限制
        client_max_body_size 16M;
    }
}
EOF

# 启用配置
ln -s /etc/nginx/sites-available/eye-disease /etc/nginx/sites-enabled/
nginx -t
systemctl reload nginx
```

### 2. 配置HTTPS（SSL证书）
```bash
# 安装Certbot
apt install certbot python3-certbot-nginx -y

# 获取SSL证书
certbot --nginx -d your-domain.com

# 自动续期
crontab -e
# 添加以下行：
0 12 * * * /usr/bin/certbot renew --quiet
```

### 3. 配置系统服务
```bash
# 创建systemd服务文件
cat > /etc/systemd/system/eye-disease.service << 'EOF'
[Unit]
Description=Eye Disease Diagnosis API
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/root/dachuang_eye
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF

# 启用服务
systemctl daemon-reload
systemctl enable eye-disease.service
systemctl start eye-disease.service
```

### 4. 配置日志轮转
```bash
# 创建日志轮转配置
cat > /etc/logrotate.d/eye-disease << 'EOF'
/root/dachuang_eye/logs/*.log {
    daily
    missingok
    rotate 7
    compress
    delaycompress
    notifempty
    create 644 root root
}
EOF
```

## 📊 监控和维护

### 1. 系统监控
```bash
# 安装htop监控工具
apt install htop -y

# 查看系统资源
htop

# 查看Docker容器状态
docker stats

# 查看应用日志
docker-compose logs -f
```

### 2. 性能优化
```bash
# 调整Docker内存限制
# 编辑 docker-compose.yml
deploy:
  resources:
    limits:
      memory: 8G  # 根据服务器内存调整
    reservations:
      memory: 4G

# 启用GPU加速（如果有GPU）
# 在docker-compose.yml中添加：
runtime: nvidia
environment:
  - NVIDIA_VISIBLE_DEVICES=all
```

### 3. 备份策略
```bash
# 创建备份脚本
cat > /root/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/root/backups"
DATE=$(date +%Y%m%d_%H%M%S)

# 创建备份目录
mkdir -p $BACKUP_DIR

# 备份模型文件
tar -czf $BACKUP_DIR/model_$DATE.tar.gz fuchuang_uestc/

# 备份代码
tar -czf $BACKUP_DIR/code_$DATE.tar.gz --exclude=node_modules --exclude=__pycache__ .

# 删除7天前的备份
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

echo "备份完成: $DATE"
EOF

chmod +x /root/backup.sh

# 添加到定时任务
crontab -e
# 添加以下行（每天凌晨2点备份）：
0 2 * * * /root/backup.sh
```

## 🚨 故障排除

### 1. 常见问题及解决方案

**问题1：端口被占用**
```bash
# 查看端口占用
netstat -tlnp | grep 5000

# 杀死占用进程
kill -9 <PID>

# 或者修改端口
# 编辑 docker-compose.yml
ports:
  - "8080:5000"  # 改为8080端口
```

**问题2：内存不足**
```bash
# 查看内存使用
free -h

# 清理Docker缓存
docker system prune -a

# 调整Docker内存限制
# 编辑 docker-compose.yml
deploy:
  resources:
    limits:
      memory: 4G  # 减少内存限制
```

**问题3：模型加载失败**
```bash
# 检查模型文件
ls -la fuchuang_uestc/

# 检查文件权限
chmod 644 fuchuang_uestc/best_model_06.pth

# 检查磁盘空间
df -h
```

### 2. 日志分析
```bash
# 查看应用日志
docker-compose logs -f

# 查看系统日志
journalctl -u eye-disease.service -f

# 查看Nginx日志
tail -f /var/log/nginx/access.log
tail -f /var/log/nginx/error.log
```

## 🌍 域名和SSL配置

### 1. 域名解析
1. 在域名服务商处添加A记录
2. 主机记录：`@` 或 `api`
3. 记录值：你的服务器公网IP
4. TTL：600秒

### 2. SSL证书配置
```bash
# 使用Let's Encrypt免费证书
certbot --nginx -d your-domain.com

# 或者使用付费证书
# 将证书文件上传到服务器
# 配置Nginx使用SSL
```

## 📱 移动端适配

### 1. 响应式设计
- 系统已内置响应式CSS
- 支持手机、平板、电脑访问
- 触摸友好的界面设计

### 2. 移动端优化
```bash
# 在Nginx配置中添加移动端优化
location / {
    proxy_pass http://127.0.0.1:5000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    
    # 移动端优化
    proxy_set_header User-Agent $http_user_agent;
    proxy_set_header Accept-Encoding gzip;
}
```

## 🔒 安全配置

### 1. 防火墙配置
```bash
# 只开放必要端口
ufw default deny incoming
ufw default allow outgoing
ufw allow ssh
ufw allow 80
ufw allow 443
ufw allow 5000
ufw enable
```

### 2. 安全组配置
- 阿里云：在ECS安全组中只开放必要端口
- 腾讯云：在CVM安全组中配置访问规则
- 华为云：在ECS安全组中设置入方向规则

### 3. 定期更新
```bash
# 创建更新脚本
cat > /root/update.sh << 'EOF'
#!/bin/bash
cd /root/dachuang_eye

# 拉取最新代码
git pull

# 重新构建并启动
docker-compose down
docker-compose build --no-cache
docker-compose up -d

echo "更新完成: $(date)"
EOF

chmod +x /root/update.sh
```

## 📞 技术支持

### 1. 部署检查清单
- [ ] 服务器配置满足要求
- [ ] Docker环境安装成功
- [ ] 代码上传完成
- [ ] 模型文件放置正确
- [ ] 服务启动成功
- [ ] 端口开放配置
- [ ] 域名解析配置
- [ ] SSL证书配置
- [ ] 防火墙配置
- [ ] 监控和备份配置

### 2. 获取帮助
- 查看系统日志：`docker-compose logs -f`
- 检查服务状态：`docker-compose ps`
- 查看系统资源：`htop`
- 检查网络连接：`netstat -tlnp`

### 3. 联系方式
如有问题，请提供以下信息：
- 云平台和服务器配置
- 错误日志信息
- 具体的错误现象
- 已尝试的解决方案

---

**注意**: 本部署方案适用于生产环境，请根据实际需求调整配置参数。建议在正式部署前先在测试环境验证。
