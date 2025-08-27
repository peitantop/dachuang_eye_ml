# 眼科疾病诊断系统 - 云端部署指南

这是一个基于深度学习的眼科疾病诊断系统，可以自动分析眼底照片并预测多种眼科疾病。

## 功能特性

- 🖼️ 支持多种图片格式上传
- 🧠 基于CTran模型的深度学习预测
- 📊 8种眼科疾病分类
- 🌐 Web界面和API接口
- 🐳 Docker容器化部署
- 📱 响应式设计

## 支持的疾病类型

1. 健康(N) - 正常眼底
2. 糖尿病(D) - 糖尿病视网膜病变
3. 青光眼(G) - 青光眼
4. 白内障(C) - 白内障
5. 黄斑变性(A) - 年龄相关性黄斑变性
6. 高血压(H) - 高血压视网膜病变
7. 近视(M) - 病理性近视
8. 其他(O) - 其他眼科疾病

## 系统要求

- Python 3.8+
- 至少4GB内存
- 支持CUDA的GPU（可选，用于加速推理）

## 快速开始

### 1. 本地运行

```bash
# 安装依赖
pip install -r requirements.txt

# 确保模型文件存在
# 将训练好的模型文件放在 fuchuang_uestc/best_model_06.pth

# 启动应用
python app.py
```

访问 http://localhost:5000 即可使用系统。

### 2. Docker部署

```bash
# 构建镜像
docker build -t eye-disease-api .

# 运行容器
docker run -d -p 5000:5000 \
  -v $(pwd)/fuchuang_uestc:/app/fuchuang_uestc \
  -v $(pwd)/model:/app/model \
  --name eye-disease-api \
  eye-disease-api
```

### 3. Docker Compose部署

```bash
# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## 云端部署选项

### 1. 阿里云ECS

```bash
# 连接到ECS实例
ssh root@your-ecs-ip

# 安装Docker
curl -fsSL https://get.docker.com | bash
systemctl start docker
systemctl enable docker

# 克隆代码
git clone <your-repo-url>
cd dachuang_eye

# 部署应用
docker-compose up -d
```

### 2. 腾讯云CVM

```bash
# 安装Docker
sudo apt-get update
sudo apt-get install docker.io
sudo systemctl start docker
sudo systemctl enable docker

# 部署应用
docker-compose up -d
```

### 3. 华为云ECS

```bash
# 安装Docker
yum install -y docker
systemctl start docker
systemctl enable docker

# 部署应用
docker-compose up -d
```

### 4. 云服务器配置建议

- **CPU**: 4核以上
- **内存**: 8GB以上
- **存储**: 50GB以上
- **网络**: 公网IP，开放5000端口
- **操作系统**: Ubuntu 20.04+ 或 CentOS 7+

## API接口说明

### 1. 健康检查

```bash
GET /health
```

返回系统状态和模型加载状态。

### 2. 疾病预测（Web界面）

```bash
POST /predict
Content-Type: multipart/form-data

参数: image (图片文件)
```

### 3. 疾病预测（API接口）

```bash
POST /api/predict
Content-Type: multipart/form-data

参数: image (图片文件)
```

### 4. 响应格式

```json
{
  "success": true,
  "probabilities": [0.1, 0.8, 0.2, 0.1, 0.1, 0.1, 0.1, 0.1],
  "predictions": [0, 1, 0, 0, 0, 0, 0, 0],
  "class_names": ["健康(N)", "糖尿病(D)", "青光眼(G)", "白内障(C)", "黄斑变性(A)", "高血压(H)", "近视(M)", "其他(O)"],
  "detected_diseases": ["糖尿病(D)"]
}
```

## 安全配置

### 1. 防火墙设置

```bash
# Ubuntu/Debian
sudo ufw allow 5000
sudo ufw enable

# CentOS/RHEL
sudo firewall-cmd --permanent --add-port=5000/tcp
sudo firewall-cmd --reload
```

### 2. Nginx反向代理（推荐）

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 3. HTTPS配置

```bash
# 安装Certbot
sudo apt-get install certbot python3-certbot-nginx

# 获取SSL证书
sudo certbot --nginx -d your-domain.com
```

## 监控和维护

### 1. 日志查看

```bash
# Docker日志
docker-compose logs -f

# 应用日志
tail -f app.log
```

### 2. 性能监控

```bash
# 查看容器资源使用
docker stats eye-disease-api

# 查看系统资源
htop
```

### 3. 备份和恢复

```bash
# 备份模型文件
tar -czf model_backup_$(date +%Y%m%d).tar.gz fuchuang_uestc/

# 恢复模型文件
tar -xzf model_backup_20231201.tar.gz
```

## 故障排除

### 1. 常见问题

**模型加载失败**
- 检查模型文件路径是否正确
- 确认模型文件完整性
- 检查磁盘空间是否充足

**内存不足**
- 增加服务器内存
- 调整Docker内存限制
- 使用CPU推理而非GPU

**端口被占用**
```bash
# 查看端口占用
netstat -tlnp | grep 5000

# 杀死占用进程
kill -9 <PID>
```

### 2. 性能优化

- 使用GPU加速推理
- 启用模型量化
- 使用缓存机制
- 负载均衡部署

## 联系支持

如有问题，请提交Issue或联系技术支持。

## 许可证

本项目仅供学习和研究使用。
