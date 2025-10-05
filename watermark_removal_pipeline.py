import torch
import torch.nn.functional as F
import cv2
import numpy as np
import os
import sys
import argparse
from model import WatermarkDetector

# 简化版本，主要使用OpenCV修复算法
# 如果需要使用LaMa模型，可以后续添加

def load_watermark_model(model_path, device):
    """加载水印检测模型"""
    model = WatermarkDetector(n_channels=3, n_classes=1)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model = model.to(device)
    model.eval()
    return model

def load_lama_model(lama_model_path, device):
    """加载LaMa模型（简化版本）"""
    print(f"LaMa模型路径: {lama_model_path}")
    if not os.path.exists(lama_model_path):
        print("LaMa模型目录不存在，将使用OpenCV修复算法")
        return None
    
    # 检查模型文件
    checkpoint_files = [f for f in os.listdir(lama_model_path) if f.endswith('.ckpt')]
    if not checkpoint_files:
        print("未找到LaMa模型检查点文件，将使用OpenCV修复算法")
        return None
    
    print(f"找到LaMa模型检查点: {checkpoint_files[0]}")
    print("注意：需要安装pytorch-lightning和omegaconf来使用LaMa模型")
    print("当前使用OpenCV修复算法作为替代方案")
    return None

def preprocess_image_for_watermark(image_path):
    """为水印检测预处理图像"""
    # 读取图像
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError(f"无法读取图像: {image_path}")
    
    original_image = image.copy()
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # 调整图像大小为模型输入尺寸
    h, w = image.shape[:2]
    if h > 512 or w > 512:
        scale = min(512/h, 512/w)
        new_h, new_w = int(h*scale), int(w*scale)
        image = cv2.resize(image, (new_w, new_h))
    
    # 归一化
    image = image.astype(np.float32) / 255.0
    
    # 转换为通道优先
    image = np.transpose(image, (2, 0, 1))
    
    # 添加批次维度
    image = np.expand_dims(image, axis=0)
    
    # 转换为张量
    image = torch.from_numpy(image)
    
    return image, original_image

def preprocess_image_for_lama(image, mask):
    """为LaMa模型预处理图像和掩码（简化版本）"""
    # 确保图像和掩码尺寸一致
    if image.shape[:2] != mask.shape[:2]:
        mask = cv2.resize(mask, (image.shape[1], image.shape[0]))
    
    # 转换为RGB
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # 归一化并转换为张量
    image_tensor = torch.from_numpy(image_rgb.transpose(2, 0, 1)).float() / 255.0
    mask_tensor = torch.from_numpy(mask).float() / 255.0
    
    # 添加批次维度
    image_tensor = image_tensor.unsqueeze(0)
    mask_tensor = mask_tensor.unsqueeze(0).unsqueeze(0)
    
    # 合并图像和掩码
    input_tensor = torch.cat([image_tensor, mask_tensor], dim=1)
    
    return input_tensor

def detect_watermark(watermark_model, image_tensor, original_image, device):
    """使用水印检测模型检测水印位置"""
    with torch.no_grad():
        image_tensor = image_tensor.to(device)
        output = watermark_model(image_tensor)
        
        # 转换为概率图
        mask = output.squeeze().cpu().numpy()
        probability_map = 1 / (1 + np.exp(-mask))
        
        # 调整回原始图像尺寸
        probability_map_resized = cv2.resize(probability_map, (original_image.shape[1], original_image.shape[0]))
        
        # 找到概率最高的位置
        max_prob = np.max(probability_map_resized)
        max_coords = np.unravel_index(np.argmax(probability_map_resized), probability_map_resized.shape)
        
        # 计算矩形大小（图像面积的0.90%）
        image_area = original_image.shape[0] * original_image.shape[1]
        rect_area = int(image_area * 0.0090)  # 0.90%
        
        # 计算长方形尺寸（宽高比约为3.5:1）
        aspect_ratio = 3.5
        rect_height = int(np.sqrt(rect_area / aspect_ratio))
        rect_width = int(rect_height * aspect_ratio)
        
        # 调整位置：向左偏移
        y_center, x_center = max_coords
        x_offset = -rect_width // 4
        x_center_adjusted = max(0, min(original_image.shape[1] - 1, x_center + x_offset))
        
        # 确保矩形在图像范围内
        y_start = max(0, y_center - rect_height // 2)
        y_end = min(original_image.shape[0], y_start + rect_height)
        x_start = max(0, x_center_adjusted - rect_width // 2)
        x_end = min(original_image.shape[1], x_start + rect_width)
        
        # 创建二值掩码
        binary_mask = np.zeros(original_image.shape[:2], dtype=np.uint8)
        binary_mask[y_start:y_end, x_start:x_end] = 255
        
        return binary_mask, probability_map_resized

def remove_watermark_with_lama(lama_model, image, mask, device):
    """使用LaMa模型去除水印"""
    if lama_model is None:
        # 如果LaMa模型不可用，使用OpenCV修复算法
        return remove_watermark_with_opencv(image, mask)
    
    try:
        # 预处理输入
        input_tensor = preprocess_image_for_lama(image, mask)
        input_tensor = input_tensor.to(device)
        
        # 推理
        with torch.no_grad():
            output = lama_model(input_tensor)
            
        # 后处理输出
        result = output.squeeze(0).cpu().numpy()
        result = np.transpose(result, (1, 2, 0))
        result = (result * 255).astype(np.uint8)
        result = cv2.cvtColor(result, cv2.COLOR_RGB2BGR)
        
        return result
        
    except Exception as e:
        print(f"LaMa模型推理失败: {e}")
        print("回退到OpenCV修复算法")
        return remove_watermark_with_opencv(image, mask)

def remove_watermark_with_opencv(image, mask):
    """使用OpenCV修复算法去除水印"""
    # 使用修复算法
    inpaint_radius = 3
    result = cv2.inpaint(image, mask, inpaint_radius, cv2.INPAINT_TELEA)
    return result

def main():
    parser = argparse.ArgumentParser(description='完整的水印检测和去除流程')
    parser.add_argument('--image', type=str, required=True, help='输入图像路径')
    parser.add_argument('--watermark_model', type=str, default='watermark_model.pth', help='水印检测模型路径')
    parser.add_argument('--lama_model', type=str, default='big-lama/models', help='LaMa模型目录路径')
    parser.add_argument('--output', type=str, default='result', help='输出文件前缀')
    args = parser.parse_args()
    
    # 检查CUDA是否可用
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f'使用设备: {device}')
    
    # 检查模型文件
    if not os.path.exists(args.watermark_model):
        print(f"水印检测模型文件未找到: {args.watermark_model}")
        return
    
    if not os.path.exists(args.lama_model):
        print(f"LaMa模型目录未找到: {args.lama_model}")
        print("将使用OpenCV修复算法")
    
    # 加载模型
    print("加载水印检测模型...")
    watermark_model = load_watermark_model(args.watermark_model, device)
    
    print("加载LaMa模型...")
    lama_model = load_lama_model(args.lama_model, device)
    
    # 预处理图像
    print("预处理图像...")
    image_tensor, original_image = preprocess_image_for_watermark(args.image)
    
    # 检测水印
    print("检测水印位置...")
    mask, probability_map = detect_watermark(watermark_model, image_tensor, original_image, device)
    
    # 计算概率统计
    avg_probability = np.mean(probability_map)
    max_probability = np.max(probability_map)
    min_probability = np.min(probability_map)
    high_prob_ratio = np.sum(probability_map > 0.8) / probability_map.size
    
    print(f"水印检测概率统计:")
    print(f"  平均概率: {avg_probability:.4f}")
    print(f"  最大概率: {max_probability:.4f}")
    print(f"  最小概率: {min_probability:.4f}")
    print(f"  高置信度区域比例 (>0.8): {high_prob_ratio:.4f}")
    
    # 去除水印
    print("去除水印...")
    if lama_model is not None:
        print("使用LaMa模型进行修复...")
        result_image = remove_watermark_with_lama(lama_model, original_image, mask, device)
    else:
        print("使用OpenCV修复算法...")
        result_image = remove_watermark_with_opencv(original_image, mask)
    
    # 保存结果
    base_name = os.path.splitext(os.path.basename(args.image))[0]
    
    cv2.imwrite(f'{args.output}_{base_name}_original.png', original_image)
    cv2.imwrite(f'{args.output}_{base_name}_mask.png', mask)
    cv2.imwrite(f'{args.output}_{base_name}_removed.png', result_image)
    
    # 生成概率热图
    probability_heatmap = (probability_map * 255).astype(np.uint8)
    probability_heatmap = cv2.applyColorMap(probability_heatmap, cv2.COLORMAP_JET)
    cv2.imwrite(f'{args.output}_{base_name}_probability.png', probability_heatmap)
    
    print(f"结果已保存:")
    print(f"  原始图像: {args.output}_{base_name}_original.png")
    print(f"  检测掩码: {args.output}_{base_name}_mask.png")
    print(f"  修复图像: {args.output}_{base_name}_removed.png")
    print(f"  概率热图: {args.output}_{base_name}_probability.png")

if __name__ == '__main__':
    main()