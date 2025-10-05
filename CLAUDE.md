# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

这是一个基于深度学习的水印检测与去除系统，支持图像和视频处理。项目使用UNet架构训练模型来检测水印区域，并提供多种方法去除水印。

## 核心功能

1. **图像水印检测与去除** - 使用训练好的深度学习模型检测图像中的水印区域并去除
2. **视频水印去除** - 支持两种模式：默认模式（使用预设掩码）和模型模式（使用深度学习检测）
3. **Web前端界面** - 提供现代化的Web界面用于上传和处理视频
4. **合并掩码技术** - 通过合并多个掩码提高处理速度

## 项目结构

```
sora2/
├── images/              # 原始图像目录
├── mask_images/         # 对应的水印掩码图像目录
├── main.py              # 主程序入口
├── model.py             # UNet模型定义
├── train.py             # 训练脚本
├── inference.py         # 图像推理脚本
├── video_watermark_removal.py # 视频水印去除主程序
├── watermark_removal_pipeline.py # 完整水印处理流水线
├── pyproject.toml       # 项目配置文件
├── watermark_model.pth  # 训练好的模型文件
├── ui/                  # Web前端界面
└── README.md            # 说明文档
```

## 常用命令

### 环境设置
```bash
# 安装依赖
pip install opencv-python numpy torch torchvision matplotlib scikit-learn pillow
```

### 模型训练
```bash
# 训练水印检测模型
python main.py --mode train
```

### 图像推理处理
```bash
# 对默认图像进行推理处理
python main.py --mode inference

# 对指定图像进行推理处理
python main.py --mode inference --image path/to/your/image.png
```

### 视频水印去除
```bash
# 默认模式（快速处理）
python video_watermark_removal.py --video path/to/video.mp4 --output output.mp4 --default_mode

# 模型模式（精确检测）
python video_watermark_removal.py --video path/to/video.mp4 --output output.mp4
```

### 启动Web前端界面
```bash
# 进入UI目录并启动服务器
cd ui
python server.py
```

## 架构说明

### 核心组件

1. **WatermarkDetector (model.py)** - 基于UNet的水印检测模型
2. **训练流程 (train.py)** - 使用带权重的BCE Loss训练模型
3. **推理流程 (inference.py)** - 图像水印检测和去除
4. **视频处理 (video_watermark_removal.py)** - 视频帧级水印去除
5. **Web界面 (ui/)** - 基于HTTP服务器的前端界面

### 处理流程

1. **训练阶段** - 使用images/目录下的图像和mask_images/目录下的对应掩码训练UNet模型
2. **推理阶段** - 加载训练好的模型，对输入图像进行水印检测和去除
3. **视频处理** - 逐帧处理视频，检测并去除水印，最后合并音频生成输出视频

### 模型特点

- 使用UNet架构进行图像分割
- 采用带权重的BCE Loss解决类别不平衡问题
- 支持GPU加速计算
- 使用ReduceLROnPlateau调度器动态调整学习率