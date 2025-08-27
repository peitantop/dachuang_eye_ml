import torch
import torch.nn as nn

def custom_replace(tensor, on_zero, on_non_zero, on_unknown):
    """
    自定义替换函数，用于处理标签状态
    on_zero: 当值为0时的替换值
    on_non_zero: 当值为非0时的替换值  
    on_unknown: 当值为未知状态时的替换值
    """
    result = tensor.clone()
    result = torch.where(tensor == 0, torch.tensor(on_zero), result)
    result = torch.where(tensor == 1, torch.tensor(on_non_zero), result)
    result = torch.where(tensor == 2, torch.tensor(on_unknown), result)
    return result

def weights_init(m):
    """
    权重初始化函数，用于初始化神经网络层的权重
    """
    if isinstance(m, nn.Conv2d):
        nn.init.kaiming_normal_(m.weight, mode='fan_out', nonlinearity='relu')
        if m.bias is not None:
            nn.init.constant_(m.bias, 0)
    elif isinstance(m, nn.BatchNorm2d):
        nn.init.constant_(m.weight, 1)
        nn.init.constant_(m.bias, 0)
    elif isinstance(m, nn.Linear):
        nn.init.normal_(m.weight, 0, 0.01)
        if m.bias is not None:
            nn.init.constant_(m.bias, 0)
    elif isinstance(m, nn.Embedding):
        nn.init.normal_(m.weight, 0, 0.01)
    elif isinstance(m, nn.LayerNorm):
        nn.init.constant_(m.weight, 1)
        nn.init.constant_(m.bias, 0)
