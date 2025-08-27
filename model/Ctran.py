import torch
from torchvision import models
import torch.nn as nn
from pdb import set_trace as stop
from transformer_layers import SelfAttnLayer
from model.utils import custom_replace, weights_init
from model.position_enc import PositionEmbeddingSine, positionalencoding2d
import numpy as np

 

class CTranModel(nn.Module):
    def __init__(self,num_labels,use_lmt,device, backbone_model, pos_emb=False,layers=3,heads=4,dropout=0.6, int_loss=0, no_x_features=False, grad_cam=False):
        super(CTranModel, self).__init__()
        self.use_lmt = use_lmt
        
        self.no_x_features = no_x_features

        self.backbone = backbone_model

        hidden = 1024
        

        self.downsample = False
        if self.downsample:
            self.conv_downsample = torch.nn.Conv2d(hidden,hidden,(1,1))
        
        # Label Embeddings
        self.label_input = torch.Tensor(np.arange(num_labels)).view(1,-1).long()
        self.label_lt = torch.nn.Embedding(num_labels, hidden, padding_idx=None)

        # State Embeddings
        self.known_label_lt = torch.nn.Embedding(3, hidden, padding_idx=0)

        # Position Embeddings (for image features)
        self.use_pos_enc = pos_emb
        if self.use_pos_enc:
            # self.position_encoding = PositionEmbeddingSine(int(hidden/2), normalize=True)
            self.position_encoding = positionalencoding2d(hidden, 18, 18).unsqueeze(0)

        # Transformer
        self.self_attn_layers = nn.ModuleList([SelfAttnLayer(hidden,heads,dropout) for _ in range(layers)])

        # Classifier
        # Output is of size num_labels because we want a separate classifier for each label
        self.output_linear = torch.nn.Linear(hidden, num_labels)

        # Other
        self.LayerNorm = nn.LayerNorm(hidden)
        self.dropout = nn.Dropout(dropout)
        self.grad_cam = grad_cam
        self.hidden = hidden

        # Init all except pretrained backbone
        self.label_lt.apply(weights_init)
        self.known_label_lt.apply(weights_init)
        self.LayerNorm.apply(weights_init)
        self.self_attn_layers.apply(weights_init)
        self.output_linear.apply(weights_init)

        #device
        self.device = device

    def forward(self,images,mask=None,grad_cam=False):
        const_label_input = self.label_input.repeat(images.size(0),1).to(self.device)
        init_label_embeddings = self.label_lt(const_label_input)
        
        # 处理mask参数
        batch_size = images.size(0)
        num_labels = const_label_input.size(1)
        
        if self.use_lmt:
            if mask is None:
                # 如果没有提供mask，则根据模式生成
                mask = torch.zeros(batch_size, num_labels).to(self.device)
                
                if self.training:
                    # 训练模式：为每个样本生成25%-100%的预测标签
                    for i in range(batch_size):
                        predict_ratio = torch.empty(1).uniform_(0.25, 1.0).item()
                        num_predict = int(num_labels * predict_ratio)
                        predict_indices = torch.randperm(num_labels)[:num_predict]
                        mask[i, predict_indices] = 1  # 1表示需要预测的标签

        features = self.backbone(images)
        #print('features', features.shape)
        
        if self.downsample:
            features = self.conv_downsample(features)
        if self.use_pos_enc:
            pos_encoding = self.position_encoding(features,torch.zeros(features.size(0), 18, 18, dtype=torch.bool).to(self.device))
            features = features + pos_encoding

        # 保存未展平的特征图用于GradCAM
        original_features = features
        
        features = features.view(features.size(0),features.size(1),-1).permute(0,2,1)
        #print('features after weird stuff', features.shape)

        if self.use_lmt:
            # Convert mask values to positive integers for nn.Embedding
            label_feat_vec = custom_replace(mask,0,1,2).long()
            torch.set_printoptions(threshold=10_000)
            # print('original mask: ', mask)
            # print('replaced mask: ', label_feat_vec)

            # Get state embeddings
            state_embeddings = self.known_label_lt(label_feat_vec)
            # print('state_embeddings:', state_embeddings[0, 0])
            # print('label_embeddings:', init_label_embeddings[0, 0])

            # Add state embeddings to label embeddings
            init_label_embeddings += state_embeddings

            # print('masked label_embeddings', init_label_embeddings[0, 0])
        
        if self.no_x_features:
            embeddings = init_label_embeddings 
        else:
            # Concat image and label embeddings
            embeddings = torch.cat((features,init_label_embeddings),1)

        #print('embeddings', embeddings.shape)
        # Feed image and label embeddings through Transformer
        embeddings = self.LayerNorm(embeddings)        
        attns = []
        for layer in self.self_attn_layers:
            embeddings, attn = layer(embeddings, mask=None)
            attns += attn.detach().unsqueeze(0).data

        # Readout each label embedding using a linear layer
        label_embeddings = embeddings[:,-init_label_embeddings.size(1):,:]
        #print('forward label embeddings', label_embeddings.shape)
        output = self.output_linear(label_embeddings)
        #print('forward output linear', output.shape)
        diag_mask = torch.eye(output.size(1)).unsqueeze(0).repeat(output.size(0),1,1).to(self.device)
        #print('diag mask', diag_mask.shape)
        #print(output*diag_mask)
        output = (output*diag_mask).sum(-1)
        #print(output)
        #print('forward output shape:', output.shape)

        # 添加健康类标签约束
        # 如果第一位（健康类）预测值大于0.5，则其他位置应该为0
        health_mask = (output[:, 0] > 0.5).unsqueeze(1)
        output = torch.where(health_mask, 
                           torch.cat([output[:, 0:1], torch.zeros_like(output[:, 1:])], dim=1),
                           output)

        # 返回输出和特征图，用于GradCAM
        if grad_cam:
            return output, original_features
        
        return output



def count_parameters(model):
    return sum(p.numel() for p in model.parameters())

if __name__ == "__main__":
    device = "cuda:0"
    # backbone = models.resnet101(weights=models.ResNet101_Weights)
    # backbone = nn.Sequential(
    #     backbone.conv1,
    #     backbone.bn1,
    #     backbone.relu,
    #     backbone.maxpool,
    #     backbone.layer1,
    #     backbone.layer2,
    #     backbone.layer3,
    #     backbone.layer4
    # )

    backbone = models.densenet121(weights=models.DenseNet121_Weights).features
    # backbone = nn.Sequential(
    #     backbone.conv1,
    #     backbone.bn1,
    #     backbone.relu,
    #     backbone.maxpool,
    #     backbone.layer1,
    #     backbone.layer2,
    #     backbone.layer3,
    #     backbone.layer4
    # )
    def get_parameter_number(model):
        total_num = sum(p.numel() for p in model.parameters())
        trainable_num = sum(p.numel() for p in model.parameters() if p.requires_grad)
        return {'Total': total_num, 'Trainable': trainable_num}

    model = CTranModel(num_labels=8,device=device, backbone_model=backbone, use_lmt=True).to(device=device)
    inputs = torch.rand(1, 3, 224, 448).to(device)
    out = model(inputs)
    print(out)
    print(out[0].size())
    # print(model)
    print(get_parameter_number(model))
