import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
import pandas as pd
import os
import cv2
import numpy as np
from torchvision import transforms
from torchvision.datasets.folder import default_loader
from PIL import Image
import matplotlib.pyplot as plt


class ODIR_Dataset(Dataset):
    def __init__(self, img_dir, label_dir, transform=None, use_resampling=True, resampling_rate=0.15, augmentation_level=5):
        super().__init__()
        self.img_dir = img_dir
        self.label_dir = label_dir
        self.df = pd.read_csv(filepath_or_buffer=label_dir)
        self.label_cols = self.df.columns[5:13]  # 定义标签列
        self.labels = torch.tensor(self.df.iloc[:, 5:13].values, dtype=torch.float32)
        self.transform = transform
        
        # 重采样设置
        self.use_resampling = use_resampling
        self.original_length = len(self.df)
        if use_resampling:
            from resampling import lp_ros_resampling, get_augmentation_transforms
            # 对标签数据进行重采样
            self.indices = lp_ros_resampling(self.labels.numpy(), resampling_rate=resampling_rate)
            # 设置数据增强转换
            self.augmentation_transform = get_augmentation_transforms(augmentation_level)
            # 记录重采样后的总长度
            self.total_length = len(self.indices)
        else:
            self.indices = np.arange(self.original_length)
            self.augmentation_transform = None
            self.total_length = self.original_length


    def preprocess_fundus_image(self, image):
        # 转换PIL图像为OpenCV格式
        img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        # 转换为灰度图用于检测眼球区域
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 使用Otsu's二值化检测眼球区域
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # 找到最大轮廓（眼球区域）
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            max_contour = max(contours, key=cv2.contourArea)
            x, y, w, h = cv2.boundingRect(max_contour)
            
            # 裁剪眼球区域
            cropped = img[y:y+h, x:x+w]
            
            # 应用双边滤波进行去噪
            denoised = cv2.bilateralFilter(cropped, d=9, sigmaColor=75, sigmaSpace=75)
            
            # 创建并应用CLAHE增强
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            lab = cv2.cvtColor(denoised, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            l_clahe = clahe.apply(l)
            enhanced = cv2.merge([l_clahe, a, b])
            enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
            
            # 转回PIL格式
            enhanced_pil = Image.fromarray(cv2.cvtColor(enhanced, cv2.COLOR_BGR2RGB))
            return enhanced_pil
        return image

    def __getitem__(self, index):
        # 计算重采样索引
        resampled_index = self.indices[index] if self.use_resampling else index
        
        # 获取图像路径 (这里没问题，使用了df.iloc)
        left_img_name = self.df.iloc[resampled_index]['Left-Fundus']
        right_img_name = self.df.iloc[resampled_index]['Right-Fundus']
        left_img_path = os.path.join(self.img_dir, left_img_name)
        right_img_path = os.path.join(self.img_dir, right_img_name)
        
        # 加载并预处理图像
        left_image = default_loader(left_img_path)
        right_image = default_loader(right_img_path)
        
        # 应用预处理
        left_processed = self.preprocess_fundus_image(left_image)
        right_processed = self.preprocess_fundus_image(right_image)
        
        # 调整图像大小以确保一致性
        target_size = (224, 224)  # 可以根据需要调整
        left_processed = left_processed.resize(target_size)
        right_processed = right_processed.resize(target_size)
        
        # 水平拼接左右眼图像
        combined_image = Image.new('RGB', (target_size[0]*2, target_size[1]))
        combined_image.paste(left_processed, (0, 0))
        combined_image.paste(right_processed, (target_size[0], 0))
        
        # 应用数据增强（仅对重采样的样本）
        if self.use_resampling and self.augmentation_transform is not None and index >= self.original_length:
            combined_image = self.augmentation_transform(combined_image)
        
        # 应用基础转换
        if self.transform is not None:
            combined_image = self.transform(combined_image)
        
        # 获取标签
        label = self.df.iloc[resampled_index][self.label_cols].values.astype(np.float32)
        
        return combined_image, label
    
    def __len__(self):
        return self.total_length
    
    def visualize_sample(self, index):
        """可视化指定索引的样本图像和标签"""
        # 获取对应索引的病人ID
        # 计算重采样索引
        resampled_index = self.indices[index] if self.use_resampling else index
        
        patient_id = self.df.iloc[index]['ID']
        
        # 获取左右眼图像路径
        left_img_name = self.df.iloc[resampled_index]['Left-Fundus']
        right_img_name = self.df.iloc[resampled_index]['Right-Fundus']
        left_img_path = os.path.join(self.img_dir, left_img_name)
        right_img_path = os.path.join(self.img_dir, right_img_name)
        
        # 加载并预处理图像
        left_image = default_loader(left_img_path)
        right_image = default_loader(right_img_path)
        
        # 应用预处理
        left_processed = self.preprocess_fundus_image(left_image)
        right_processed = self.preprocess_fundus_image(right_image)
        
        # 调整图像大小以确保一致性
        target_size = (224, 224)  # 可以根据需要调整
        left_processed = left_processed.resize(target_size)
        right_processed = right_processed.resize(target_size)
        
        # 水平拼接左右眼图像
        combined_image = Image.new('RGB', (target_size[0]*2, target_size[1]))
        combined_image.paste(left_processed, (0, 0))
        combined_image.paste(right_processed, (target_size[0], 0))
        
        # 应用其他转换
        if self.transform is not None:
            combined_image = self.transform(combined_image)
            
        # 获取标签
        label = self.df.iloc[resampled_index][self.label_cols].values.astype(np.float32)
        
        # 将combined_image赋值给image变量
        image = combined_image
        
        # 如果图像经过了transform，需要转换回PIL格式
        if isinstance(image, torch.Tensor):
            # 首先进行反归一化处理
            mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
            std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
            image = image * std + mean
            # 将值裁剪到[0,1]范围内
            image = torch.clamp(image, 0, 1)
            # 将tensor转换回PIL图像
            if image.dim() == 3:
                image = transforms.ToPILImage()(image)
        
        # 创建图形
        plt.figure(figsize=(12, 6))
        
        # 显示图像
        plt.imshow(image)
        plt.axis('off')
        
        # 获取标签名称（根据数据集的标签顺序）
        label_names = ['N', 'D', 'G', 'C', 'A', 'H', 'M', 'O']
        label_values = label if isinstance(label, np.ndarray) else label.numpy()
        
        # 在图像下方添加标签信息
        label_text = '标签: ' + ', '.join([f'{name}({value:.2f})' 
                                        for name, value in zip(label_names, label_values)])
        plt.title(label_text, pad=20)
        
        plt.tight_layout()
        plt.show()

