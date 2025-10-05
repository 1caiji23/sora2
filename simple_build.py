#!/usr/bin/env python3
"""
简化版打包脚本
"""

import os
import subprocess
import sys

def main():
    print("=== 开始打包 Sora2 水印去除工具 ===")
    
    # 安装PyInstaller
    print("1. 安装PyInstaller...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    # 使用PyInstaller打包
    print("2. 打包exe文件...")
    
    # 创建PyInstaller命令
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=sora2_watermark_remover",
        "--onefile",
        "--add-data=images;images",
        "--add-data=big-lama;big-lama",
        "--hidden-import=torch",
        "--hidden-import=torchvision", 
        "--hidden-import=cv2",
        "--hidden-import=numpy",
        "--hidden-import=PIL",
        "--hidden-import=PIL.Image",
        "--console",
        "main.py"
    ]
    
    subprocess.check_call(cmd)
    
    print("3. 打包完成！")
    print("exe文件位置: dist/sora2_watermark_remover.exe")
    
    # 创建使用说明
    print("4. 创建使用说明...")
    readme = """# Sora2 水印去除工具

## 使用方法

1. 双击运行 `sora2_watermark_remover.exe`
2. 在命令行中输入命令：

```bash
# 去除水印（使用示例图片）
sora2_watermark_remover.exe --mode inference --image images/1.png

# 训练模型
sora2_watermark_remover.exe --mode train
```

## 文件说明

- `images/` - 包含示例图片
- `big-lama/` - 包含模型配置和权重

注意：程序需要与images和big-lama文件夹在同一目录下运行。
"""
    
    with open("使用说明.txt", "w", encoding="utf-8") as f:
        f.write(readme)
    
    print("\n=== 打包完成 ===")
    print("请将以下文件一起分发：")
    print("- dist/sora2_watermark_remover.exe")
    print("- images/ 文件夹")
    print("- big-lama/ 文件夹")
    print("- 使用说明.txt")

if __name__ == "__main__":
    main()