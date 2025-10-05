import torch
import torch.nn.functional as F
import cv2
import numpy as np
import os
import sys
import argparse
import tempfile
from pathlib import Path
from model import WatermarkDetector

def load_watermark_model(model_path, device):
    """加载水印检测模型"""
    model = WatermarkDetector(n_channels=3, n_classes=1)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model = model.to(device)
    model.eval()
    return model

def preprocess_frame_for_watermark(frame):
    """为水印检测预处理帧"""
    original_frame = frame.copy()
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # 调整帧大小为模型输入尺寸
    h, w = frame.shape[:2]
    if h > 512 or w > 512:
        scale = min(512/h, 512/w)
        new_h, new_w = int(h*scale), int(w*scale)
        frame = cv2.resize(frame, (new_w, new_h))
    
    # 归一化
    frame = frame.astype(np.float32) / 255.0
    
    # 转换为通道优先
    frame = np.transpose(frame, (2, 0, 1))
    
    # 添加批次维度
    frame = np.expand_dims(frame, axis=0)
    
    # 转换为张量
    frame = torch.from_numpy(frame)
    
    return frame, original_frame

def detect_watermark_in_frame(watermark_model, frame_tensor, original_frame, device, default_mode=False, frame_count=0, fps=30):
    """在单帧中检测水印位置"""
    
    if default_mode:
        # 默认模式：使用合并后的掩码
        merged_mask_path = os.path.join('mask_images', 'merged_mask.png')
        
        # 检查合并掩码是否存在
        if os.path.exists(merged_mask_path):
            # 加载合并掩码
            merged_mask = cv2.imread(merged_mask_path, cv2.IMREAD_GRAYSCALE)
            if merged_mask is not None:
                # 调整掩码大小以匹配原始帧
                mask_resized = cv2.resize(merged_mask, (original_frame.shape[1], original_frame.shape[0]))
                
                # 创建模拟的概率图（全为0.5）
                probability_map_resized = np.ones(original_frame.shape[:2], dtype=np.float32) * 0.5
                
                print(f"默认模式 - 帧 {frame_count}: 使用合并掩码 (merged_mask.png)")
                
                return mask_resized, probability_map_resized
        
        # 如果合并掩码不存在，回退到使用三个单独掩码
        mask_files = ['1.png', '3.png', '34.png']
        
        # 创建空的掩码
        combined_mask = np.zeros(original_frame.shape[:2], dtype=np.uint8)
        
        # 加载并合并所有存在的掩码文件
        existing_masks = []
        for mask_file in mask_files:
            mask_path = os.path.join('mask_images', mask_file)
            if os.path.exists(mask_path):
                mask = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE)
                if mask is not None:
                    # 调整掩码大小以匹配原始帧
                    mask_resized = cv2.resize(mask, (original_frame.shape[1], original_frame.shape[0]))
                    # 使用bitwise_or合并掩码
                    combined_mask = cv2.bitwise_or(combined_mask, mask_resized)
                    existing_masks.append(mask_file)
        
        if len(existing_masks) == 0:
            print(f"警告：所有掩码文件都不存在，使用空白掩码")
            blank_mask = np.zeros(original_frame.shape[:2], dtype=np.uint8)
            probability_map_resized = np.zeros(original_frame.shape[:2], dtype=np.float32)
            return blank_mask, probability_map_resized
        
        # 创建模拟的概率图（全为0.5）
        probability_map_resized = np.ones(original_frame.shape[:2], dtype=np.float32) * 0.5
        
        print(f"默认模式 - 帧 {frame_count}: 使用 {len(existing_masks)} 个单独掩码: {', '.join(existing_masks)}")
        
        return combined_mask, probability_map_resized
    
    else:
        # 正常模式：使用模型检测水印
        with torch.no_grad():
            frame_tensor = frame_tensor.to(device)
            output = watermark_model(frame_tensor)
            
            # 转换为概率图
            mask = output.squeeze().cpu().numpy()
            probability_map = 1 / (1 + np.exp(-mask))
            
            # 调整回原始帧尺寸
            probability_map_resized = cv2.resize(probability_map, (original_frame.shape[1], original_frame.shape[0]))
            
            # 找到概率最高的位置
            max_prob = np.max(probability_map_resized)
            max_coords = np.unravel_index(np.argmax(probability_map_resized), probability_map_resized.shape)
            
            # 计算矩形大小（图像面积的0.90%）
            image_area = original_frame.shape[0] * original_frame.shape[1]
            rect_area = int(image_area * 0.0090)  # 0.90%
            
            # 计算长方形尺寸（宽高比约为3.5:1）
            aspect_ratio = 3.5
            rect_height = int(np.sqrt(rect_area / aspect_ratio))
            rect_width = int(rect_height * aspect_ratio)
            
            # 调整位置：向左偏移
            y_center, x_center = max_coords
            x_offset = -rect_width // 4
            x_center_adjusted = max(0, min(original_frame.shape[1] - 1, x_center + x_offset))
            
            # 确保矩形在图像范围内
            y_start = max(0, y_center - rect_height // 2)
            y_end = min(original_frame.shape[0], y_start + rect_height)
            x_start = max(0, x_center_adjusted - rect_width // 2)
            x_end = min(original_frame.shape[1], x_start + rect_width)
            
            # 创建二值掩码
            binary_mask = np.zeros(original_frame.shape[:2], dtype=np.uint8)
            binary_mask[y_start:y_end, x_start:x_end] = 255
            
            return binary_mask, probability_map_resized

def remove_watermark_from_frame(frame, mask):
    """从单帧中去除水印"""
    # 优化修复算法：使用多种修复技术组合
    
    # 方法1：使用OpenCV的INPAINT_TELEA算法（适合小区域修复）
    inpaint_radius = 5  # 增加修复半径
    result_telea = cv2.inpaint(frame, mask, inpaint_radius, cv2.INPAINT_TELEA)
    
    # 方法2：使用OpenCV的INPAINT_NS算法（适合大区域修复）
    result_ns = cv2.inpaint(frame, mask, inpaint_radius, cv2.INPAINT_NS)
    
    # 方法3：使用高斯模糊平滑边缘
    # 对掩码进行膨胀，扩大修复区域
    kernel = np.ones((3, 3), np.uint8)
    dilated_mask = cv2.dilate(mask, kernel, iterations=1)
    
    # 对原始图像进行高斯模糊
    blurred_frame = cv2.GaussianBlur(frame, (5, 5), 0)
    
    # 将模糊后的图像应用到掩码区域
    result_blur = frame.copy()
    result_blur[dilated_mask > 0] = blurred_frame[dilated_mask > 0]
    
    # 方法4：使用中值滤波去除噪声
    result_median = cv2.medianBlur(frame, 3)
    
    # 组合多种修复结果
    # 使用加权平均组合不同的修复方法
    alpha = 0.6  # TELEA算法的权重
    beta = 0.3   # NS算法的权重
    gamma = 0.1  # 模糊算法的权重
    
    # 将掩码转换为浮点型用于混合
    mask_float = mask.astype(np.float32) / 255.0
    mask_float = np.expand_dims(mask_float, axis=2)
    
    # 创建混合结果
    result = frame.copy().astype(np.float32)
    
    # 在掩码区域应用混合修复
    result = result * (1 - mask_float) + \
             (alpha * result_telea.astype(np.float32) + 
              beta * result_ns.astype(np.float32) + 
              gamma * result_blur.astype(np.float32)) * mask_float
    
    # 对修复区域进行后处理
    # 使用导向滤波平滑过渡边缘
    result = result.astype(np.uint8)
    
    # 对修复区域进行轻微的锐化，提高清晰度
    kernel_sharpen = np.array([[-1,-1,-1],
                               [-1, 9,-1],
                               [-1,-1,-1]])
    sharpened = cv2.filter2D(result, -1, kernel_sharpen)
    
    # 只在修复区域应用锐化
    final_result = result.copy()
    final_result[mask > 0] = sharpened[mask > 0]
    
    return final_result

def process_video_frames(video_path, watermark_model, device, output_dir, process_every_n=1, default_mode=False):
    """处理视频的所有帧"""
    # 打开视频文件
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"无法打开视频文件: {video_path}")
        return None
    
    # 获取视频信息
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print(f"视频信息:")
    print(f"  帧率: {fps:.2f} FPS")
    print(f"  总帧数: {total_frames}")
    print(f"  分辨率: {width}x{height}")
    print(f"  处理间隔: 每{process_every_n}帧处理1帧")
    print(f"  模式: {'默认模式（使用合并掩码）' if default_mode else '正常模式（使用模型检测）'}")
    
    # 创建临时目录保存处理后的帧
    temp_dir = Path(tempfile.mkdtemp(prefix="video_frames_"))
    processed_frames_dir = temp_dir / "processed"
    processed_frames_dir.mkdir(exist_ok=True)
    
    frame_count = 0
    processed_count = 0
    
    print("开始处理视频帧...")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        frame_count += 1
        
        # 跳过不需要处理的帧
        if frame_count % process_every_n != 0:
            continue
            
        # 预处理帧
        frame_tensor, original_frame = preprocess_frame_for_watermark(frame)
        
        # 检测水印
        mask, probability_map = detect_watermark_in_frame(
            watermark_model, frame_tensor, original_frame, device, 
            default_mode, frame_count, fps
        )
        
        # 去除水印
        processed_frame = remove_watermark_from_frame(original_frame, mask)
        
        # 保存处理后的帧
        output_frame_path = processed_frames_dir / f"frame_{frame_count:06d}.png"
        cv2.imwrite(str(output_frame_path), processed_frame)
        
        processed_count += 1
        
        # 显示进度
        if frame_count % 10 == 0:
            print(f"正在处理第 {frame_count}/{total_frames} 帧 ({frame_count/total_frames*100:.1f}%)")
        
        if frame_count % 100 == 0:
            print(f"已处理 {frame_count}/{total_frames} 帧 ({frame_count/total_frames*100:.1f}%)")
    
    cap.release()
    
    print(f"视频帧处理完成！共处理 {processed_count} 帧")
    print(f"临时文件保存在: {temp_dir}")
    
    return {
        'temp_dir': temp_dir,
        'processed_frames_dir': processed_frames_dir,
        'fps': fps,
        'width': width,
        'height': height,
        'total_frames': total_frames,
        'processed_count': processed_count
    }

def create_video_from_frames(frames_info, output_path):
    """从处理后的帧创建视频"""
    if not frames_info:
        print("错误：没有帧信息")
        return False
    
    processed_frames_dir = frames_info['processed_frames_dir']
    fps = frames_info['fps']
    width = frames_info['width']
    height = frames_info['height']
    
    # 获取所有处理后的帧文件
    frame_files = sorted(processed_frames_dir.glob("frame_*.png"))
    
    if not frame_files:
        print("错误：没有找到处理后的帧文件")
        return False
    
    # 创建视频写入器
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    print(f"正在创建视频: {output_path}")
    print(f"帧率: {fps} FPS")
    print(f"分辨率: {width}x{height}")
    print(f"总帧数: {len(frame_files)}")
    
    # 写入所有帧
    for i, frame_file in enumerate(frame_files):
        frame = cv2.imread(str(frame_file))
        out.write(frame)
        
        if (i + 1) % 100 == 0:
            print(f"已写入 {i + 1}/{len(frame_files)} 帧")
    
    out.release()
    print(f"视频创建完成: {output_path}")
    return True

def cleanup_temp_files(frames_info):
    """清理临时文件"""
    if frames_info and 'temp_dir' in frames_info:
        temp_dir = frames_info['temp_dir']
        import shutil
        try:
            shutil.rmtree(temp_dir)
            print(f"临时文件已清理: {temp_dir}")
        except Exception as e:
            print(f"清理临时文件时出错: {e}")

def main():
    parser = argparse.ArgumentParser(description='视频水印去除工具')
    parser.add_argument('--video', type=str, required=True, help='输入视频路径')
    parser.add_argument('--output', type=str, required=True, help='输出视频路径')
    parser.add_argument('--watermark_model', type=str, default='watermark_model.pth', help='水印检测模型路径')
    parser.add_argument('--frame_interval', type=int, default=1, help='处理间隔（每N帧处理1帧）')
    parser.add_argument('--default_mode', action='store_true', help='使用默认模式（预设掩码）')
    parser.add_argument('--keep_temp_files', action='store_true', help='保留临时文件')
    
    args = parser.parse_args()
    
    # 检查CUDA是否可用
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f'使用设备: {device}')
    
    # 检查视频文件是否存在
    if not os.path.exists(args.video):
        print(f"错误：视频文件未找到: {args.video}")
        return
    
    # 加载模型（仅在非默认模式下）
    watermark_model = None
    if not args.default_mode:
        if not os.path.exists(args.watermark_model):
            print(f"错误：水印检测模型文件未找到: {args.watermark_model}")
            print("请使用 --default_mode 参数使用默认模式")
            return
        
        print("加载水印检测模型...")
        watermark_model = load_watermark_model(args.watermark_model, device)
        print("使用正常模式：基于模型检测水印")
    else:
        # 默认模式下，创建一个空的模型对象（不会被使用）
        watermark_model = None
        print("使用默认模式：使用合并掩码进行快速处理")
        print("掩码文件: mask_images/merged_mask.png (由1.png, 3.png, 34.png合并而成)")
        print("合并掩码同时覆盖所有水印区域，处理速度更快")
    
    try:
        # 处理视频帧
        frames_info = process_video_frames(
            args.video, watermark_model, device, 
            args.output, args.frame_interval, args.default_mode
        )
        
        if not frames_info:
            print("视频帧处理失败")
            return
        
        # 创建输出视频
        if create_video_from_frames(frames_info, args.output):
            print("视频水印去除完成！")
        else:
            print("视频创建失败")
        
        # 清理临时文件
        if not args.keep_temp_files:
            cleanup_temp_files(frames_info)
        else:
            print(f"临时文件保留在: {frames_info['temp_dir']}")
            
    except Exception as e:
        print(f"处理过程中出错: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()