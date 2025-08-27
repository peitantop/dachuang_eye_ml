import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, random_split
from torchvision import transforms,models
from ODIR_Dataset import ODIR_Dataset
from sklearn.metrics import precision_score, recall_score, f1_score, accuracy_score
import numpy as np
import matplotlib.pyplot as plt
from tqdm import tqdm
import time
import os
import cv2
# from models import CTranModel
from model.CTran import CTranModel
from model.grad_cam import GradCAM

# 设置随机种子以确保可重复性
torch.manual_seed(42)

# 定义多标签FocalLoss
class MultiLabelFocalLoss(nn.Module):
    def __init__(self, alpha=1, gamma=2, reduction='mean'):
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma
        self.reduction = reduction
        self.bce_with_logits = nn.BCEWithLogitsLoss(reduction='none')
    
    def forward(self, inputs, targets):
        bce_loss = self.bce_with_logits(inputs, targets)
        pt = torch.exp(-bce_loss)
        focal_loss = self.alpha * (1-pt)**self.gamma * bce_loss
        
        if self.reduction == 'mean':
            return focal_loss.mean()
        elif self.reduction == 'sum':
            return focal_loss.sum()
        else:
            return focal_loss



# 计算性能指标
def calculate_metrics(y_true, y_pred):
    # 将预测概率转换为二进制标签（阈值0.5）
    y_pred_binary = (y_pred > 0.5).astype(int)
    
    n_labels = y_true.shape[1]  # 标签数量（疾病类别数）
    
    # 初始化每个类别的指标列表
    precisions = []
    recalls = []
    f1s = []
    accuracies = []
    
    # 对每个标签分别计算指标
    for i in range(n_labels):
        # 提取当前标签的真实值和预测值
        y_true_i = y_true[:, i]
        y_pred_i = y_pred_binary[:, i]
        
        # 计算当前标签的各项指标
        precision_i = precision_score(y_true_i, y_pred_i, zero_division=0)
        recall_i = recall_score(y_true_i, y_pred_i, zero_division=0)
        f1_i = f1_score(y_true_i, y_pred_i, zero_division=0)
        accuracy_i = accuracy_score(y_true_i, y_pred_i)
        
        # 保存每个类别的指标
        precisions.append(precision_i)
        recalls.append(recall_i)
        f1s.append(f1_i)
        accuracies.append(accuracy_i)
    
    # 计算平均值
    avg_precision = np.mean(precisions)
    avg_recall = np.mean(recalls)
    avg_f1 = np.mean(f1s)
    avg_accuracy = np.mean(accuracies)
    
    # 返回每个类别的指标和平均值
    return {
        'per_class': {
            'precision': precisions,
            'recall': recalls,
            'f1': f1s,
            'accuracy': accuracies
        },
        'average': {
            'precision': avg_precision,
            'recall': avg_recall,
            'f1': avg_f1,
            'accuracy': avg_accuracy
        }
    }

# 训练函数
def train_model(model, train_loader, val_loader, criterion, optimizer, device, num_epochs, patience):
    best_metric = 0  # 使用准确率、精确率和召回率的平均值作为评估指标
    best_model_state = None
    patience_counter = 0
    train_metrics_history = []
    val_metrics_history = []
    
    for epoch in range(num_epochs):
        # 训练阶段
        model.train()
        train_losses = []
        train_true = []
        train_pred = []
        start_time = time.time()
        
        train_pbar = tqdm(train_loader, desc=f'Epoch {epoch+1}/{num_epochs} [Train]')
        for inputs, labels in train_pbar:
            inputs, labels = inputs.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            train_losses.append(loss.item())
            train_true.extend(labels.cpu().numpy())
            train_pred.extend(outputs.detach().cpu().numpy())
            
            # 更新进度条
            train_pbar.set_postfix({'loss': f'{np.mean(train_losses):.4f}'})
        
        # 计算训练指标
        train_metrics_detailed = calculate_metrics(
            np.array(train_true), np.array(train_pred)
        )
        
        # 验证阶段
        model.eval()
        val_losses = []
        val_true = []
        val_pred = []
        
        val_pbar = tqdm(val_loader, desc=f'Epoch {epoch+1}/{num_epochs} [Val]')
        with torch.no_grad():
            for inputs, labels in val_pbar:
                inputs, labels = inputs.to(device), labels.to(device)
                outputs = model(inputs)
                loss = criterion(outputs, labels)
                
                val_losses.append(loss.item())
                val_true.extend(labels.cpu().numpy())
                val_pred.extend(outputs.cpu().numpy())
                
                # 更新进度条
                val_pbar.set_postfix({'loss': f'{np.mean(val_losses):.4f}'})
        
        # 计算验证指标
        val_metrics_detailed = calculate_metrics(
            np.array(val_true), np.array(val_pred)
        )
        
        # 保存指标历史
        train_metrics = {
            'loss': np.mean(train_losses),
            **train_metrics_detailed['average'],
            'per_class': train_metrics_detailed['per_class']
        }
        val_metrics = {
            'loss': np.mean(val_losses),
            **val_metrics_detailed['average'],
            'per_class': val_metrics_detailed['per_class']
        }
        train_metrics_history.append(train_metrics)
        val_metrics_history.append(val_metrics)
        
        # 计算剩余时间
        time_per_epoch = time.time() - start_time
        remaining_epochs = num_epochs - (epoch + 1)
        remaining_time = remaining_epochs * time_per_epoch
        
        # 打印训练信息
        print(f'\nEpoch {epoch+1}/{num_epochs} - Time remaining: {remaining_time/60:.1f} minutes')
        print('\nTraining Results:')
        print(f'Average - Loss: {train_metrics["loss"]:.4f}, '
              f'Precision: {train_metrics["precision"]:.4f}, '
              f'Recall: {train_metrics["recall"]:.4f}, '
              f'F1: {train_metrics["f1"]:.4f}, '
              f'Accuracy: {train_metrics["accuracy"]:.4f}')
        print('\nPer-class metrics:')
        for i in range(len(train_metrics["per_class"]["precision"])):
            print(f'Class {i+1} - '
                  f'Precision: {train_metrics["per_class"]["precision"][i]:.4f}, '
                  f'Recall: {train_metrics["per_class"]["recall"][i]:.4f}, '
                  f'F1: {train_metrics["per_class"]["f1"][i]:.4f}, '
                  f'Accuracy: {train_metrics["per_class"]["accuracy"][i]:.4f}')
        
        print('\nValidation Results:')
        print(f'Average - Loss: {val_metrics["loss"]:.4f}, '
              f'Precision: {val_metrics["precision"]:.4f}, '
              f'Recall: {val_metrics["recall"]:.4f}, '
              f'F1: {val_metrics["f1"]:.4f}, '
              f'Accuracy: {val_metrics["accuracy"]:.4f}')
        print('\nPer-class metrics:')
        for i in range(len(val_metrics["per_class"]["precision"])):
            print(f'Class {i+1} - '
                  f'Precision: {val_metrics["per_class"]["precision"][i]:.4f}, '
                  f'Recall: {val_metrics["per_class"]["recall"][i]:.4f}, '
                  f'F1: {val_metrics["per_class"]["f1"][i]:.4f}, '
                  f'Accuracy: {val_metrics["per_class"]["accuracy"][i]:.4f}')
        
        # 计算综合评估指标（准确率、精确率和召回率的平均值）
        current_metric = (val_metrics['accuracy'] + val_metrics['precision'] + val_metrics['recall']) / 3
        
        # 保存最佳模型（基于综合评估指标）
        if current_metric > best_metric:
            best_metric = current_metric
            best_model_state = model.state_dict()
            patience_counter = 0
        else:
            patience_counter += 1
        
        # 早停
        if patience_counter >= patience:
            print(f'\nEarly stopping triggered after {epoch+1} epochs')
            break
    
    return best_model_state, train_metrics_history, val_metrics_history

# 测试函数
def test_model(model, test_loader, criterion, device):
    model.eval()
    test_losses = []
    test_true = []
    test_pred = []
    
    # 获取最后一个卷积层用于Grad-CAM
    target_layer = None
    for module in model.modules():
        if isinstance(module, nn.Conv2d):
            target_layer = module
    
    grad_cam = GradCAM(model, target_layer)
    
    # 正常测试评估 - 不需要梯度
    with torch.no_grad():
        for batch_idx, (inputs, labels) in enumerate(tqdm(test_loader, desc='Testing')):
            inputs, labels = inputs.to(device), labels.to(device)
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            
            test_losses.append(loss.item())
            test_true.extend(labels.cpu().numpy())
            test_pred.extend(outputs.cpu().numpy())
            
            # 为前几个样本生成注意力热图 - 这部分需要梯度
            if batch_idx < 5:  # 只为前5个batch生成热图
                for i in range(min(4, inputs.size(0))):  # 每个batch最多4张图
                    # 创建需要梯度的输入副本
                    with torch.enable_grad():
                        input_image = inputs[i:i+1].clone().detach().requires_grad_(True)
                        
                        # 获取预测概率最高的类别
                        pred_probs = torch.sigmoid(outputs[i])
                        pred_classes = (pred_probs > 0.5).nonzero().squeeze()
                        
                        if pred_classes.dim() == 0:  # 如果只有一个预测类别
                            pred_classes = pred_classes.unsqueeze(0)
                        
                        # 为每个预测的类别生成CAM
                        for class_idx in pred_classes:
                            # 确保class_idx是标量整数
                            class_idx = class_idx.item()
                            
                            try:
                                # 生成CAM
                                cam = grad_cam.generate_cam(input_image, target_class=class_idx)
                                
                                # 将输入图像转换为numpy数组并反归一化
                                img = input_image.squeeze().detach().cpu().numpy().transpose(1, 2, 0)
                                mean = np.array([0.485, 0.456, 0.406])
                                std = np.array([0.229, 0.224, 0.225])
                                img = std * img + mean
                                img = np.clip(img, 0, 1)
                                img = (img * 255).astype(np.uint8)
                                
                                # 叠加热图
                                overlay = grad_cam.overlay_cam(img, cam)
                                
                                # 保存图像
                                save_dir = 'attention_maps'
                                os.makedirs(save_dir, exist_ok=True)
                                cv2.imwrite(
                                    f'{save_dir}/batch{batch_idx}_img{i}_class{class_idx}.jpg',
                                    cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR)
                                )
                            except Exception as e:
                                print(f"生成热图时出错: {e}")
    
    # 计算测试指标
    test_metrics_detailed = calculate_metrics(
        np.array(test_true), np.array(test_pred)
    )
    
    print('\nTest Results:')
    print(f'Average - Loss: {np.mean(test_losses):.4f}, '
          f'Precision: {test_metrics_detailed["average"]["precision"]:.4f}, '
          f'Recall: {test_metrics_detailed["average"]["recall"]:.4f}, '
          f'F1: {test_metrics_detailed["average"]["f1"]:.4f}, '
          f'Accuracy: {test_metrics_detailed["average"]["accuracy"]:.4f}')
    
    print('\nPer-class metrics:')
    for i in range(len(test_metrics_detailed["per_class"]["precision"])):
        print(f'Class {i+1} - '
              f'Precision: {test_metrics_detailed["per_class"]["precision"][i]:.4f}, '
              f'Recall: {test_metrics_detailed["per_class"]["recall"][i]:.4f}, '
              f'F1: {test_metrics_detailed["per_class"]["f1"][i]:.4f}, '
              f'Accuracy: {test_metrics_detailed["per_class"]["accuracy"][i]:.4f}')
    
    return test_metrics_detailed

# 绘制训练过程中的指标变化
def plot_metrics(train_history, val_history):
    metrics = ['loss', 'precision', 'recall', 'f1', 'accuracy']
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    axes = axes.ravel()
    
    for idx, metric in enumerate(metrics):
        if idx < len(axes):
            train_values = [x[metric] for x in train_history]
            val_values = [x[metric] for x in val_history]
            
            axes[idx].plot(train_values, label='Train')
            axes[idx].plot(val_values, label='Validation')
            axes[idx].set_title(metric.capitalize())
            axes[idx].set_xlabel('Epoch')
            axes[idx].set_ylabel(metric.capitalize())
            axes[idx].legend()
    
    plt.tight_layout()
    plt.show()

def main():
    # 处理命令行参数
    import sys
    mode = "train"  # 默认为训练模式
    if len(sys.argv) > 1:
        mode = sys.argv[1]  # 接受test作为参数

    # 设置设备
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f'Using device: {device}')
    
    # 数据集参数
    img_dir = 'C:/Code/Fc25_07/Training_data'
    label_dir = 'C:/Code/Fc25_07/fuchuang_uestc/total_data.csv'
    batch_size = 24
    
    # 数据预处理
    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                         std=[0.229, 0.224, 0.225])
    ])
    
    # 创建数据集
    dataset = ODIR_Dataset(img_dir=img_dir, label_dir=label_dir, transform=transform, resampling_rate=0.2)
    
    # 划分数据集 (8:1:1)
    total_size = len(dataset)
    train_size = int(0.8 * total_size)
    val_size = int(0.1 * total_size)
    test_size = total_size - train_size - val_size
    
    train_dataset, val_dataset, test_dataset = random_split(
        dataset, [train_size, val_size, test_size]
    )
    
    # 创建数据加载器
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size)
    test_loader = DataLoader(test_dataset, batch_size=batch_size)
    


    backbone = models.densenet121(weights=models.DenseNet121_Weights).features
    model = CTranModel(num_labels=8,device=device, backbone_model=backbone, use_lmt=True).to(device=device)
    # model = models.shufflenet_v2_x0_5(weights=models.ShuffleNet_V2_X0_5_Weights)
    # model.fc = nn.Linear(1024,8)
    # model.to(device)
    
    # 定义损失函数和优化器
    criterion = MultiLabelFocalLoss(alpha=1, gamma=2)
    # criterion = nn.BCEWithLogitsLoss()
    optimizer = optim.Adam(model.parameters(), lr=0.0001)
    
    # 根据模式执行不同操作
    if mode == "test":
        print("运行测试模式...")
        # 加载最佳模型
        try:
            model.load_state_dict(torch.load('best_model_06.pth'))
            print("模型加载成功！")
            # 测试模型
            test_model(model, test_loader, criterion, device)
        except Exception as e:
            print(f"加载模型或测试时出错: {e}")
    else:
        # 训练参数
        num_epochs = 100
        patience = 6  # 早停耐心值
        
        # 训练模型
        best_model_state, train_history, val_history = train_model(
            model, train_loader, val_loader, criterion, optimizer,
            device, num_epochs, patience
        )
        
        # 加载最佳模型
        model.load_state_dict(best_model_state)
        
        # 测试模型
        test_model(model, test_loader, criterion, device)
        
        # 绘制训练过程中的指标变化
        plot_metrics(train_history, val_history)
        
        # 保存最佳模型
        torch.save(best_model_state, 'best_model.pth')

if __name__ == '__main__':
    main()