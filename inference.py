import torch
import torch.nn.functional as F
import cv2
import numpy as np
import os
import argparse
from model import WatermarkDetector

def load_model(model_path, device):
    model = WatermarkDetector(n_channels=3, n_classes=1)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model = model.to(device)
    model.eval()
    return model

def preprocess_image(image_path):
    # 读取图像
    image = cv2.imread(image_path)
    original_image = image.copy()
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # 调整图像大小为模型输入尺寸 (如果需要)
    h, w = image.shape[:2]
    # 保持宽高比调整大小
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

def postprocess_mask(mask, original_shape):
    # 转换为numpy数组
    mask = mask.squeeze().cpu().numpy()
    
    # 应用sigmoid激活函数得到概率值
    probability_map = 1 / (1 + np.exp(-mask))
    
    # 调整回原始图像尺寸
    probability_map_resized = cv2.resize(probability_map, (original_shape[1], original_shape[0]))
    
    # 找到概率最高的位置
    max_prob = np.max(probability_map_resized)
    max_coords = np.unravel_index(np.argmax(probability_map_resized), probability_map_resized.shape)
    
    # 计算矩形大小（图像面积的0.82%，增加容错空间）
    image_area = original_shape[0] * original_shape[1]
    rect_area = int(image_area * 0.0090)  # 0.82%
    
    # 计算长方形尺寸（宽高比约为1.5:1）
    aspect_ratio = 3.5  # 宽高比
    rect_height = int(np.sqrt(rect_area / aspect_ratio))
    rect_width = int(rect_height * aspect_ratio)
    
    # 调整位置：向左偏移，修正向右偏移的问题
    y_center, x_center = max_coords
    # 向左偏移矩形宽度的1/4
    x_offset = -rect_width // 4
    x_center_adjusted = max(0, min(original_shape[1] - 1, x_center + x_offset))
    
    # 确保矩形在图像范围内
    y_start = max(0, y_center - rect_height // 2)
    y_end = min(original_shape[0], y_start + rect_height)
    x_start = max(0, x_center_adjusted - rect_width // 2)
    x_end = min(original_shape[1], x_start + rect_width)
    
    # 创建全黑的掩码图像
    binary_mask = np.zeros(original_shape[:2], dtype=np.uint8)
    
    # 在概率最高处绘制白色长方形
    binary_mask[y_start:y_end, x_start:x_end] = 255
    
    return binary_mask, probability_map_resized

def remove_watermark(original_image, mask):
    # 创建掩码的反转 (非水印区域)
    mask_inv = cv2.bitwise_not(mask)
    
    # 将原图与掩码反转相乘，得到去除水印的图像
    removed = cv2.bitwise_and(original_image, original_image, mask=mask_inv)
    
    # 可选：使用修复算法进一步改善结果
    # inpaint_radius = 3
    # removed = cv2.inpaint(removed, mask, inpaint_radius, cv2.INPAINT_TELEA)
    
    return removed

def inference(model, image_tensor, original_image, device):
    with torch.no_grad():
        image_tensor = image_tensor.to(device)
        output = model(image_tensor)
        binary_mask, probability_map = postprocess_mask(output, original_image.shape[:2])
        no_watermark = remove_watermark(original_image, binary_mask)
        
        # 计算概率统计信息
        avg_probability = np.mean(probability_map)
        max_probability = np.max(probability_map)
        min_probability = np.min(probability_map)
        
        # 计算高概率区域（>0.8）的比例
        high_prob_ratio = np.sum(probability_map > 0.8) / probability_map.size
        
        print(f"水印检测概率统计:")
        print(f"  平均概率: {avg_probability:.4f}")
        print(f"  最大概率: {max_probability:.4f}")
        print(f"  最小概率: {min_probability:.4f}")
        print(f"  高置信度区域比例 (>0.8): {high_prob_ratio:.4f}")
        
        return binary_mask, no_watermark, probability_map

def main():
    parser = argparse.ArgumentParser(description='Watermark detection and removal')
    parser.add_argument('--image', type=str, default='images/1.png', help='Path to input image')
    parser.add_argument('--model_path', type=str, default='watermark_model.pth', help='Path to trained model')
    parser.add_argument('--output_prefix', type=str, default='result', help='Prefix for output files')
    args = parser.parse_args()
    
    # 检查CUDA是否可用
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f'Using device: {device}')
    
    # 加载模型
    if not os.path.exists(args.model_path):
        print(f"Model file {args.model_path} not found. Please train the model first.")
        return
    
    model = load_model(args.model_path, device)
    
    # 预处理图像
    image_tensor, original_image = preprocess_image(args.image)
    
    # 执行推理
    mask, no_watermark, probability_map = inference(model, image_tensor, original_image, device)
    
    # 保存结果
    base_name = os.path.splitext(os.path.basename(args.image))[0]
    cv2.imwrite(f'{args.output_prefix}_{base_name}_original.png', original_image)
    cv2.imwrite(f'{args.output_prefix}_{base_name}_mask.png', mask)
    cv2.imwrite(f'{args.output_prefix}_{base_name}_no_watermark.png', no_watermark)
    
    # 生成概率热图
    probability_heatmap = (probability_map * 255).astype(np.uint8)
    probability_heatmap = cv2.applyColorMap(probability_heatmap, cv2.COLORMAP_JET)
    cv2.imwrite(f'{args.output_prefix}_{base_name}_probability.png', probability_heatmap)
    
    print(f'Results saved:')
    print(f'  Original image: {args.output_prefix}_{base_name}_original.png')
    print(f'  Predicted mask: {args.output_prefix}_{base_name}_mask.png')
    print(f'  Watermark removed: {args.output_prefix}_{base_name}_no_watermark.png')
    print(f'  Probability heatmap: {args.output_prefix}_{base_name}_probability.png')

if __name__ == '__main__':
    main()