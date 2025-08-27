import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import transforms, models
from datasets.ODIR_Dataset import ODIR_Dataset
from model.Ctran import CTranModel
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from tqdm import tqdm
import pandas as pd
import os
from sklearn.metrics import confusion_matrix, roc_curve, auc, precision_recall_curve
from scipy.special import expit

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

def evaluate_model(model, data_loader, criterion, device, dataset_name="未知数据集"):
    model.eval()
    all_losses = []
    all_true = []
    all_pred = []
    all_pred_raw = []
    
    print(f"正在评估 {dataset_name}...")
    with torch.no_grad():
        for inputs, labels in tqdm(data_loader):
            inputs, labels = inputs.to(device), labels.to(device)
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            
            all_losses.append(loss.item())
            all_true.extend(labels.cpu().numpy())
            all_pred_raw.extend(outputs.cpu().numpy())
            all_pred.extend((torch.sigmoid(outputs) > 0.5).cpu().numpy())
    
    all_true = np.array(all_true)
    all_pred = np.array(all_pred)
    all_pred_raw = expit(np.array(all_pred_raw))
    
    n_labels = all_true.shape[1]
    
    results = {
        "dataset": dataset_name,
        "loss": np.mean(all_losses),
        "per_class": {
            "precision": [],
            "recall": [],
            "f1": [],
            "accuracy": [],
            "specificity": [],
            "auc": []
        },
        "average": {}
    }
    
    class_names = ['健康(N)', '糖尿病(D)', '青光眼(G)', '白内障(C)', 
                  '黄斑变性(A)', '高血压(H)', '近视(M)', '其他(O)']
    
    for i in range(n_labels):
        TP = np.sum((all_true[:, i] == 1) & (all_pred[:, i] == 1))
        TN = np.sum((all_true[:, i] == 0) & (all_pred[:, i] == 0))
        FP = np.sum((all_true[:, i] == 0) & (all_pred[:, i] == 1))
        FN = np.sum((all_true[:, i] == 1) & (all_pred[:, i] == 0))
        
        precision = TP / (TP + FP) if (TP + FP) > 0 else 0
        recall = TP / (TP + FN) if (TP + FN) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        accuracy = (TP + TN) / (TP + TN + FP + FN)
        specificity = TN / (TN + FP) if (TN + FP) > 0 else 0
        
        try:
            fpr, tpr, _ = roc_curve(all_true[:, i], all_pred_raw[:, i])
            roc_auc = auc(fpr, tpr)
        except:
            roc_auc = 0
        
        results["per_class"]["precision"].append(precision)
        results["per_class"]["recall"].append(recall)
        results["per_class"]["f1"].append(f1)
        results["per_class"]["accuracy"].append(accuracy)
        results["per_class"]["specificity"].append(specificity)
        results["per_class"]["auc"].append(roc_auc)
    
    for metric in ["precision", "recall", "f1", "accuracy", "specificity", "auc"]:
        results["average"][metric] = np.mean(results["per_class"][metric])
    
    print(f"\n{dataset_name} 评估结果:")
    print(f"平均损失: {results['loss']:.4f}")
    print(f"平均指标 - 精确率: {results['average']['precision']:.4f}, "
          f"召回率: {results['average']['recall']:.4f}, "
          f"F1: {results['average']['f1']:.4f}, "
          f"准确率: {results['average']['accuracy']:.4f}, "
          f"特异度: {results['average']['specificity']:.4f}, "
          f"AUC: {results['average']['auc']:.4f}")
    
    print("\n每个类别的指标:")
    for i in range(n_labels):
        print(f"{class_names[i]} - "
              f"精确率: {results['per_class']['precision'][i]:.4f}, "
              f"召回率: {results['per_class']['recall'][i]:.4f}, "
              f"F1: {results['per_class']['f1'][i]:.4f}, "
              f"准确率: {results['per_class']['accuracy'][i]:.4f}, "
              f"特异度: {results['per_class']['specificity'][i]:.4f}, "
              f"AUC: {results['per_class']['auc'][i]:.4f}")
    
    plot_confusion_matrices(all_true, all_pred, class_names, dataset_name)
    plot_roc_curves(all_true, all_pred_raw, class_names, dataset_name)
    plot_pr_curves(all_true, all_pred_raw, class_names, dataset_name)
    
    return results

def plot_confusion_matrices(y_true, y_pred, class_names, dataset_name):
    n_labels = y_true.shape[1]
    save_dir = f"results/{dataset_name}/confusion_matrices"
    os.makedirs(save_dir, exist_ok=True)
    
    for i in range(n_labels):
        cm = confusion_matrix(y_true[:, i], y_pred[:, i])
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", 
                   xticklabels=["负例", "正例"], 
                   yticklabels=["负例", "正例"])
        plt.title(f"{class_names[i]} 混淆矩阵")
        plt.xlabel("预测值")
        plt.ylabel("真实值")
        plt.tight_layout()
        plt.savefig(f"{save_dir}/{class_names[i]}.png")
        plt.close()

def plot_roc_curves(y_true, y_pred_proba, class_names, dataset_name):
    n_labels = y_true.shape[1]
    save_dir = f"results/{dataset_name}/roc_curves"
    os.makedirs(save_dir, exist_ok=True)
    
    plt.figure(figsize=(10, 8))
    for i in range(n_labels):
        fpr, tpr, _ = roc_curve(y_true[:, i], y_pred_proba[:, i])
        roc_auc = auc(fpr, tpr)
        plt.plot(fpr, tpr, lw=2, 
                label=f"{class_names[i]} (AUC = {roc_auc:.2f})")
    
    plt.plot([0, 1], [0, 1], 'k--', lw=2)
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel('假正例率 (1-特异度)')
    plt.ylabel('真正例率 (敏感度)')
    plt.title(f'{dataset_name} - ROC曲线')
    plt.legend(loc="lower right")
    plt.savefig(f"{save_dir}/all_classes.png")
    plt.close()

def plot_pr_curves(y_true, y_pred_proba, class_names, dataset_name):
    n_labels = y_true.shape[1]
    save_dir = f"results/{dataset_name}/pr_curves"
    os.makedirs(save_dir, exist_ok=True)
    
    plt.figure(figsize=(10, 8))
    for i in range(n_labels):
        precision, recall, _ = precision_recall_curve(y_true[:, i], y_pred_proba[:, i])
        pr_auc = auc(recall, precision)
        plt.plot(recall, precision, lw=2, 
                label=f"{class_names[i]} (AUC = {pr_auc:.2f})")
    
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel('召回率')
    plt.ylabel('精确率')
    plt.title(f'{dataset_name} - PR曲线')
    plt.legend(loc="lower left")
    plt.savefig(f"{save_dir}/all_classes.png")
    plt.close()

def export_results_to_csv(results, filename="evaluation_results.csv"):
    data = []
    for dataset_name, dataset_results in results.items():
        for i in range(len(dataset_results["per_class"]["precision"])):
            data.append({
                "数据集": dataset_name,
                "类别": i,
                "精确率": dataset_results["per_class"]["precision"][i],
                "召回率": dataset_results["per_class"]["recall"][i],
                "F1": dataset_results["per_class"]["f1"][i],
                "准确率": dataset_results["per_class"]["accuracy"][i],
                "特异度": dataset_results["per_class"]["specificity"][i],
                "AUC": dataset_results["per_class"]["auc"][i]
            })
        
        data.append({
            "数据集": f"{dataset_name}_平均",
            "类别": "平均",
            "精确率": dataset_results["average"]["precision"],
            "召回率": dataset_results["average"]["recall"],
            "F1": dataset_results["average"]["f1"],
            "准确率": dataset_results["average"]["accuracy"],
            "特异度": dataset_results["average"]["specificity"],
            "AUC": dataset_results["average"]["auc"]
        })
    
    df = pd.DataFrame(data)
    df.to_csv(filename, index=False, encoding="utf-8-sig")
    print(f"结果已保存到 {filename}")

def main():
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f'使用设备: {device}')
    
    img_dir = 'Training_data'
    label_dir = 'fuchuang_uestc/total_data.csv'
    batch_size = 1
    model_path = 'fuchuang_uestc/best_model_06.pth'
    
    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                         std=[0.229, 0.224, 0.225])
    ])
    
    full_dataset = ODIR_Dataset(img_dir=img_dir, label_dir=label_dir, transform=transform, use_resampling=False)
    
    backbone = models.densenet121(weights=models.DenseNet121_Weights).features
    model = CTranModel(num_labels=8, device=device, backbone_model=backbone, use_lmt=True).to(device)
    
    try:
        model.load_state_dict(torch.load(model_path))
        print(f"模型已成功从 {model_path} 加载")
    except Exception as e:
        print(f"加载模型时出错: {e}")
        return
    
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
    
    criterion = MultiLabelFocalLoss(alpha=1, gamma=2)
    
    full_loader = DataLoader(full_dataset, batch_size=batch_size)
    
    results = {}
    results["ODIR数据集"] = evaluate_model(model, full_loader, criterion, device, "原始数据集")
    
    export_results_to_csv(results)

if __name__ == "__main__":
    main()