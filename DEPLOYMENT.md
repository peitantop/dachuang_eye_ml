# 快速部署指南

## 🚀 一键部署（推荐）

### Windows用户
```bash
# 双击运行
deploy.bat
```

### Linux/Mac用户
```bash
# 添加执行权限并运行
chmod +x deploy.sh
./deploy.sh
```

## 📋 手动部署步骤

### 1. 环境准备
- 安装 [Docker Desktop](https://www.docker.com/products/docker-desktop)
- 确保Docker Compose可用

### 2. 准备模型文件
将训练好的模型文件放在 `fuchuang_uestc/best_model_06.pth`

### 3. 启动服务
```bash
# 构建并启动
docker-compose up -d

# 查看状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 4. 访问系统
- Web界面: http://localhost:5000
- 健康检查: http://localhost:5000/health
- API接口: http://localhost:5000/api/predict

## 🌐 云端部署

### 阿里云/腾讯云/华为云
1. 购买云服务器（建议4核8G以上）
2. 上传代码到服务器
3. 运行部署脚本
4. 开放5000端口
5. 配置域名和SSL（可选）

### 云服务器配置建议
- **CPU**: 4核以上
- **内存**: 8GB以上  
- **存储**: 50GB以上
- **操作系统**: Ubuntu 20.04+ 或 CentOS 7+

## 🔧 常见问题

### 模型加载失败
- 检查模型文件路径
- 确认文件完整性
- 检查磁盘空间

### 端口被占用
```bash
# 查看端口占用
netstat -tlnp | grep 5000

# 修改端口（编辑docker-compose.yml）
ports:
  - "8080:5000"  # 改为8080端口
```

### 内存不足
- 增加服务器内存
- 调整Docker内存限制
- 使用CPU推理

## 📞 技术支持
如有问题，请检查：
1. Docker服务是否正常运行
2. 模型文件是否正确放置
3. 端口是否被占用
4. 防火墙设置
