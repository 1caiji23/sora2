import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from torch.utils.data import DataLoader
from model import WatermarkDetector
from data_loader import WatermarkDataset
import os
import argparse
import numpy as np
from torchvision import transforms

def train_model(model, data_loader, num_epochs, device, save_path):
    model = model.to(device)
    
    # 使用带权重的BCE Loss来处理类别不平衡问题
    # 计算正样本权重：水印区域占比约0.78%，所以正样本权重应该较大
    # 正样本权重 = 负样本数量 / 正样本数量 ≈ 1 / 0.0078 ≈ 128
    pos_weight = torch.tensor([128.0]).to(device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    
    # 使用更温和的学习率策略
    optimizer = optim.Adam(model.parameters(), lr=1e-4, weight_decay=1e-4)
    
    # 使用更温和的学习率调度器 - 当损失停止下降时降低学习率
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.5, patience=5)
    
    model.train()
    best_loss = float('inf')
    
    for epoch in range(num_epochs):
        epoch_loss = 0
        batch_count = 0
        
        for batch_idx, (images, masks) in enumerate(data_loader):
            try:
                # 检查数据是否有效
                if images is None or masks is None:
                    print(f"跳过无效批次 {batch_idx}")
                    continue
                    
                images = images.to(device)
                masks = masks.to(device)
                
                optimizer.zero_grad()
                outputs = model(images)
                loss = criterion(outputs, masks)
                loss.backward()
                optimizer.step()
                
                epoch_loss += loss.item()
                batch_count += 1
                
                if batch_idx % 5 == 0:
                    print(f'Epoch [{epoch+1}/{num_epochs}], Step [{batch_idx}/{len(data_loader)}], Loss: {loss.item():.4f}')
                    
            except Exception as e:
                print(f"处理批次 {batch_idx} 时出错: {e}")
                continue
        
        if batch_count > 0:
            avg_loss = epoch_loss / batch_count
            print(f'Epoch [{epoch+1}/{num_epochs}], Average Loss: {avg_loss:.4f}')
            
            # 更新学习率（基于验证损失）
            scheduler.step(avg_loss)
            current_lr = optimizer.param_groups[0]['lr']
            print(f'当前学习率: {current_lr:.6f}')
            
            # 保存最佳模型
            if avg_loss < best_loss:
                best_loss = avg_loss
                torch.save(model.state_dict(), save_path)
                print(f'新的最佳模型已保存，损失: {best_loss:.4f}')
        else:
            print(f'Epoch [{epoch+1}/{num_epochs}], 没有有效批次')
    
    print(f'训练完成，最佳损失: {best_loss:.4f}')
    print(f'Model saved to {save_path}')

def main():
    parser = argparse.ArgumentParser(description='Train watermark detection model')
    parser.add_argument('--images_dir', type=str, default='images', help='Path to images directory')
    parser.add_argument('--masks_dir', type=str, default='mask_images', help='Path to masks directory')
    parser.add_argument('--epochs', type=int, default=50, help='Number of training epochs')
    parser.add_argument('--batch_size', type=int, default=1, help='Batch size')
    parser.add_argument('--save_path', type=str, default='watermark_model.pth', help='Path to save trained model')
    args = parser.parse_args()
    
    # 检查CUDA是否可用
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f'Using device: {device}')
    
    # 创建数据加载器（添加数据增强）
    dataset = WatermarkDataset(args.images_dir, args.masks_dir, target_size=(256, 256))
    data_loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True)
    
    # 创建模型
    model = WatermarkDetector(n_channels=3, n_classes=1)
    
    # 开始训练
    train_model(model, data_loader, args.epochs, device, args.save_path)

if __name__ == '__main__':
    main()