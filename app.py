import os
import torch
import torch.nn as nn
from torchvision import transforms, models
from flask import Flask, request, jsonify, render_template_string
from werkzeug.utils import secure_filename
import numpy as np
from PIL import Image
import io
import base64
from model.Ctran import CTranModel
import json

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# 全局变量
model = None
device = None
class_names = ['健康(N)', '糖尿病(D)', '青光眼(G)', '白内障(C)', 
              '黄斑变性(A)', '高血压(H)', '近视(M)', '其他(O)']

def load_model():
    """加载预训练模型"""
    global model, device
    
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f'使用设备: {device}')
    
    # 加载backbone
    backbone = models.densenet121(weights=models.DenseNet121_Weights).features
    
    # 创建模型
    model = CTranModel(num_labels=8, device=device, backbone_model=backbone, use_lmt=True).to(device)
    
    # 加载预训练权重
    model_path = 'fuchuang_uestc/best_model_06.pth'
    try:
        model.load_state_dict(torch.load(model_path, map_location=device))
        print(f"模型已成功从 {model_path} 加载")
        model.eval()
    except Exception as e:
        print(f"加载模型时出错: {e}")
        return False
    
    return True

def preprocess_image(image_file):
    """预处理上传的图片"""
    try:
        # 读取图片
        image = Image.open(image_file.stream).convert('RGB')
        
        # 调整图片大小
        image = image.resize((448, 224))  # 根据你的模型输入尺寸调整
        
        # 转换为tensor并归一化
        transform = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225])
        ])
        
        image_tensor = transform(image).unsqueeze(0)
        return image_tensor, image
    except Exception as e:
        print(f"图片预处理错误: {e}")
        return None, None

def predict_diseases(image_tensor):
    """使用模型预测疾病"""
    global model, device
    
    try:
        with torch.no_grad():
            # 将图片移到设备上
            image_tensor = image_tensor.to(device)
            
            # 进行预测
            outputs = model(image_tensor)
            
            # 应用sigmoid函数获取概率
            probabilities = torch.sigmoid(outputs)
            
            # 转换为numpy数组
            probs = probabilities.cpu().numpy()[0]
            
            # 获取预测结果
            predictions = (probs > 0.5).astype(int)
            
            return probs, predictions
            
    except Exception as e:
        print(f"预测错误: {e}")
        return None, None

@app.route('/')
def index():
    """主页"""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>眼科疾病诊断系统</title>
        <meta charset="utf-8">
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
            .upload-form { border: 2px dashed #ccc; padding: 20px; text-align: center; margin: 20px 0; }
            .result { margin: 20px 0; padding: 15px; background-color: #f5f5f5; border-radius: 5px; }
            .disease-item { margin: 10px 0; padding: 10px; background-color: white; border-radius: 3px; }
            .high-risk { border-left: 4px solid #ff4444; }
            .medium-risk { border-left: 4px solid #ffaa00; }
            .low-risk { border-left: 4px solid #44ff44; }
            button { background-color: #4CAF50; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
            button:hover { background-color: #45a049; }
            input[type="file"] { margin: 10px 0; }
        </style>
    </head>
    <body>
        <h1>眼科疾病诊断系统</h1>
        <p>上传眼底照片，系统将自动分析并给出疾病预测结果</p>
        
        <div class="upload-form">
            <form id="uploadForm" enctype="multipart/form-data">
                <input type="file" name="image" accept="image/*" required>
                <br>
                <button type="submit">开始诊断</button>
            </form>
        </div>
        
        <div id="result" class="result" style="display: none;">
            <h3>诊断结果</h3>
            <div id="resultContent"></div>
        </div>
        
        <script>
            document.getElementById('uploadForm').onsubmit = function(e) {
                e.preventDefault();
                
                const formData = new FormData();
                const fileInput = document.querySelector('input[type="file"]');
                formData.append('image', fileInput.files[0]);
                
                fetch('/predict', {
                    method: 'POST',
                    body: formData
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        displayResults(data);
                    } else {
                        alert('预测失败: ' + data.error);
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    alert('请求失败，请重试');
                });
            };
            
            function displayResults(data) {
                const resultDiv = document.getElementById('result');
                const contentDiv = document.getElementById('resultContent');
                
                let html = '<h4>预测概率:</h4>';
                data.probabilities.forEach((prob, index) => {
                    const className = data.class_names[index];
                    let riskClass = 'low-risk';
                    if (prob > 0.7) riskClass = 'high-risk';
                    else if (prob > 0.5) riskClass = 'medium-risk';
                    
                    html += `<div class="disease-item ${riskClass}">
                        <strong>${className}:</strong> ${(prob * 100).toFixed(2)}%
                    </div>`;
                });
                
                if (data.detected_diseases.length > 0) {
                    html += '<h4>检测到的疾病:</h4>';
                    data.detected_diseases.forEach(disease => {
                        html += `<div class="disease-item high-risk">${disease}</div>`;
                    });
                } else {
                    html += '<h4>检测结果: 未检测到明显疾病</h4>';
                }
                
                contentDiv.innerHTML = html;
                resultDiv.style.display = 'block';
            }
        </script>
    </body>
    </html>
    """
    return render_template_string(html)

@app.route('/predict', methods=['POST'])
def predict():
    """预测接口"""
    try:
        # 检查是否有文件
        if 'image' not in request.files:
            return jsonify({'success': False, 'error': '没有上传文件'})
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'success': False, 'error': '没有选择文件'})
        
        # 预处理图片
        image_tensor, original_image = preprocess_image(file)
        if image_tensor is None:
            return jsonify({'success': False, 'error': '图片预处理失败'})
        
        # 进行预测
        probabilities, predictions = predict_diseases(image_tensor)
        if probabilities is None:
            return jsonify({'success': False, 'error': '模型预测失败'})
        
        # 获取检测到的疾病
        detected_diseases = []
        for i, pred in enumerate(predictions):
            if pred == 1:
                detected_diseases.append(class_names[i])
        
        # 准备返回结果
        result = {
            'success': True,
            'probabilities': probabilities.tolist(),
            'predictions': predictions.tolist(),
            'class_names': class_names,
            'detected_diseases': detected_diseases
        }
        
        return jsonify(result)
        
    except Exception as e:
        print(f"预测接口错误: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/health')
def health_check():
    """健康检查接口"""
    return jsonify({'status': 'healthy', 'model_loaded': model is not None})

@app.route('/api/predict', methods=['POST'])
def api_predict():
    """API预测接口（供其他系统调用）"""
    try:
        # 检查是否有文件
        if 'image' not in request.files:
            return jsonify({'success': False, 'error': '没有上传文件'})
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'success': False, 'error': '没有选择文件'})
        
        # 预处理图片
        image_tensor, original_image = preprocess_image(file)
        if image_tensor is None:
            return jsonify({'success': False, 'error': '图片预处理失败'})
        
        # 进行预测
        probabilities, predictions = predict_diseases(image_tensor)
        if probabilities is None:
            return jsonify({'success': False, 'error': '模型预测失败'})
        
        # 准备返回结果
        result = {
            'success': True,
            'probabilities': probabilities.tolist(),
            'predictions': predictions.tolist(),
            'class_names': class_names,
            'timestamp': str(torch.cuda.Event() if torch.cuda.is_available() else '')
        }
        
        return jsonify(result)
        
    except Exception as e:
        print(f"API预测接口错误: {e}")
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    # 加载模型
    if load_model():
        print("模型加载成功，启动Flask应用...")
        app.run(host='0.0.0.0', port=5000, debug=False)
    else:
        print("模型加载失败，无法启动应用")
