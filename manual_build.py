#!/usr/bin/env python3
"""
手动打包脚本 - 简化版本
"""

import os
import subprocess
import sys

def main():
    print("=== Sora2 水印去除工具打包程序 ===")
    
    # 检查PyInstaller是否已安装
    try:
        import PyInstaller
        print("✓ PyInstaller 已安装")
    except ImportError:
        print("安装 PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    # 创建打包命令
    print("开始打包...")
    
    # 使用最简单的PyInstaller命令
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "main.py",
        "--name=sora2_watermark_remover",
        "--onefile",
        "--console"
    ]
    
    try:
        subprocess.check_call(cmd)
        print("✓ 打包成功！")
    except subprocess.CalledProcessError as e:
        print(f"✗ 打包失败: {e}")
        print("\n尝试替代方案...")
        
        # 尝试不使用--onefile选项
        cmd2 = [
            sys.executable, "-m", "PyInstaller",
            "main.py",
            "--name=sora2_watermark_remover",
            "--console"
        ]
        
        try:
            subprocess.check_call(cmd2)
            print("✓ 打包成功（非单文件模式）")
        except subprocess.CalledProcessError as e2:
            print(f"✗ 打包失败: {e2}")
            return
    
    # 创建发布包
    print("\n创建发布包...")
    
    # 创建发布目录
    release_dir = "sora2_release"
    if not os.path.exists(release_dir):
        os.makedirs(release_dir)
    
    # 复制exe文件
    if os.path.exists("dist/sora2_watermark_remover.exe"):
        import shutil
        shutil.copy2("dist/sora2_watermark_remover.exe", release_dir)
        print("✓ 复制exe文件")
    
    # 复制必要的资源文件
    resources = ["images", "big-lama"]
    for resource in resources:
        if os.path.exists(resource):
            if os.path.isdir(resource):
                shutil.copytree(resource, os.path.join(release_dir, resource), dirs_exist_ok=True)
                print(f"✓ 复制 {resource} 文件夹")
            else:
                shutil.copy2(resource, release_dir)
                print(f"✓ 复制 {resource} 文件")
    
    # 创建使用说明
    readme_content = """# Sora2 水印去除工具

## 使用方法

### 方式1：使用exe文件
1. 双击运行 `sora2_watermark_remover.exe`
2. 在命令行中输入命令

### 方式2：使用Python脚本
1. 确保安装了Python和依赖包
2. 运行命令：`python main.py --mode inference --image images/1.png`

## 命令行参数

```bash
# 去除水印（推理模式）
sora2_watermark_remover.exe --mode inference --image images/1.png

# 训练模型
sora2_watermark_remover.exe --mode train

# 使用Python脚本
python main.py --mode inference --image images/1.png
```

## 文件说明

- `images/` - 示例图片目录
- `big-lama/` - 模型配置和权重文件
- `sora2_watermark_remover.exe` - 主程序

## 依赖要求

如果使用Python脚本，需要安装以下包：
```bash
pip install torch torchvision opencv-python numpy pillow
```
"""
    
    with open(os.path.join(release_dir, "使用说明.txt"), "w", encoding="utf-8") as f:
        f.write(readme_content)
    
    print("✓ 创建使用说明")
    
    print(f"\n=== 打包完成 ===")
    print(f"发布包位置: {release_dir}/")
    print("包含文件:")
    for item in os.listdir(release_dir):
        print(f"  - {item}")
    
    print("\n注意：如果exe文件无法运行，请使用Python脚本方式运行。")

if __name__ == "__main__":
    main()