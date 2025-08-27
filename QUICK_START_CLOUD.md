# 🚀 云端部署快速开始指南

## 📋 部署前检查清单

在开始部署前，请确保：

- [ ] 已购买云服务器（推荐：4核8G以上）
- [ ] 服务器有公网IP
- [ ] 已获取服务器登录信息（IP、用户名、密码/密钥）
- [ ] 已准备好模型文件 `best_model_06.pth`
- [ ] 有域名（可选，用于HTTPS）

## 🌟 一键部署（推荐）

### 步骤1：连接服务器
```bash
# 使用SSH连接服务器
ssh root@你的服务器IP

# 或者使用密钥连接
ssh -i your-key.pem root@你的服务器IP
```

### 步骤2：下载部署脚本
```bash
# 下载云端部署脚本
curl -O https://raw.githubusercontent.com/your-repo/dachuang_eye/main/cloud_deploy.sh

# 或者手动创建脚本（复制上面的cloud_deploy.sh内容）
```

### 步骤3：运行部署脚本
```bash
# 添加执行权限
chmod +x cloud_deploy.sh

# 运行部署脚本
./cloud_deploy.sh
```

**脚本会自动完成：**
- ✅ 安装Docker和Docker Compose
- ✅ 安装Nginx反向代理
- ✅ 配置防火墙
- ✅ 创建应用目录
- ✅ 部署应用
- ✅ 配置SSL证书（可选）
- ✅ 设置自动备份和监控

## 🔧 手动部署步骤

如果一键部署失败，可以按以下步骤手动部署：

### 1. 安装Docker
```bash
# Ubuntu系统
curl -fsSL https://get.docker.com | bash
systemctl start docker
systemctl enable docker

# CentOS系统
yum install -y docker
systemctl start docker
systemctl enable docker
```

### 2. 安装Docker Compose
```bash
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose
```

### 3. 上传项目代码
```bash
# 方法1：使用git
apt install git -y  # Ubuntu
yum install git -y  # CentOS
git clone <你的代码仓库地址>
cd dachuang_eye

# 方法2：使用scp（在本地执行）
scp -r ./dachuang_eye root@服务器IP:/root/
```

### 4. 启动服务
```bash
# 构建并启动
docker-compose up -d

# 查看状态
docker-compose ps
```

## 🌐 访问系统

部署完成后，可以通过以下方式访问：

### 本地访问
- **Web界面**: http://localhost:5000
- **健康检查**: http://localhost:5000/health
- **API接口**: http://localhost:5000/api/predict

### 外网访问
- **Web界面**: http://服务器IP:5000
- **通过Nginx**: http://服务器IP:80
- **域名访问**: http://你的域名.com（如果配置了域名）

## 🔍 验证部署

### 1. 检查服务状态
```bash
# 查看容器状态
docker-compose ps

# 查看应用日志
docker-compose logs -f

# 检查健康状态
curl http://localhost:5000/health
```

### 2. 测试预测功能
```bash
# 使用curl测试API
curl -X POST -F "image=@test_image.jpg" http://localhost:5000/api/predict
```

## 🚨 常见问题解决

### 问题1：端口被占用
```bash
# 查看端口占用
netstat -tlnp | grep 5000

# 杀死占用进程
kill -9 <PID>
```

### 问题2：模型加载失败
```bash
# 检查模型文件
ls -la fuchuang_uestc/

# 检查文件权限
chmod 644 fuchuang_uestc/best_model_06.pth
```

### 问题3：内存不足
```bash
# 查看内存使用
free -h

# 清理Docker缓存
docker system prune -a
```

## 📱 移动端访问

系统已内置响应式设计，支持：
- 📱 手机浏览器
- 📱 微信内置浏览器
- 📱 各种移动端应用

## 🔒 安全配置

### 1. 防火墙设置
```bash
# Ubuntu
ufw allow 22,80,443,5000
ufw enable

# CentOS
firewall-cmd --permanent --add-port=22,80,443,5000/tcp
firewall-cmd --reload
```

### 2. 安全组配置
在云平台控制台中配置安全组，只开放必要端口：
- 22 (SSH)
- 80 (HTTP)
- 443 (HTTPS)
- 5000 (应用)

## 📊 监控和维护

### 1. 查看系统状态
```bash
# 查看容器资源使用
docker stats

# 查看系统资源
htop

# 查看应用日志
docker-compose logs -f
```

### 2. 备份和恢复
```bash
# 手动备份
cd /opt/eye-disease
./backup.sh

# 查看备份文件
ls -la backups/
```

### 3. 更新系统
```bash
# 拉取最新代码
git pull

# 重新部署
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

## 🌍 域名和SSL配置

### 1. 配置域名
1. 在域名服务商处添加A记录
2. 主机记录：`@` 或 `api`
3. 记录值：你的服务器公网IP

### 2. 配置SSL证书
```bash
# 安装Certbot
apt install certbot python3-certbot-nginx -y

# 获取SSL证书
certbot --nginx -d your-domain.com
```

## 📞 获取帮助

### 1. 查看日志
```bash
# 应用日志
docker-compose logs -f

# 系统日志
journalctl -u eye-disease.service -f

# Nginx日志
tail -f /var/log/nginx/access.log
```

### 2. 常见错误码
- **500**: 内部服务器错误，检查应用日志
- **502**: 网关错误，检查Docker容器状态
- **503**: 服务不可用，检查服务是否启动
- **404**: 页面未找到，检查路由配置

### 3. 联系支持
如遇问题，请提供：
- 云平台和服务器配置信息
- 错误日志内容
- 具体的错误现象
- 已尝试的解决方案

## 🎯 部署成功标志

当看到以下信息时，说明部署成功：

```
🎉 部署完成！

📋 部署信息:
应用目录: /opt/eye-disease
Web界面: http://服务器IP:80
健康检查: http://服务器IP:5000/health

🔧 管理命令:
查看状态: docker-compose ps
查看日志: docker-compose logs -f
```

## ⚡ 性能优化建议

### 1. 硬件配置
- **CPU**: 8核以上（推荐16核）
- **内存**: 16GB以上（推荐32GB）
- **存储**: 100GB以上SSD
- **网络**: 带宽10Mbps以上

### 2. 软件优化
- 启用GPU加速（如果有GPU）
- 调整Docker内存限制
- 配置Nginx缓存
- 启用Gzip压缩

---

**🎉 恭喜！你的眼科疾病诊断系统已成功部署到云端！**

现在全球用户都可以通过互联网访问你的AI诊断服务了！
