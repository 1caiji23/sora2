#!/usr/bin/env python3
"""
打包脚本：将水印去除项目打包成exe文件
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

def install_dependencies():
    """安装必要的依赖包"""
    print("正在安装依赖包...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

def create_pyinstaller_spec():
    """创建PyInstaller spec文件"""
    spec_content = """# -*- mode: python ; coding: utf-8 -*-

import sys
from pathlib import Path

block_cipher = None

# 添加数据文件
def get_data_files():
    data_files = []
    
    # 添加images目录
    images_dir = Path('images')
    if images_dir.exists():
        for img_file in images_dir.glob('*.png'):
            data_files.append((str(img_file), 'images'))
    
    # 添加big-lama目录
    big_lama_dir = Path('big-lama')
    if big_lama_dir.exists():
        # 添加配置文件
        config_file = big_lama_dir / 'config.yaml'
        if config_file.exists():
            data_files.append((str(config_file), 'big-lama'))
        
        # 添加模型文件
        models_dir = big_lama_dir / 'models'
        if models_dir.exists():
            for model_file in models_dir.glob('*.ckpt'):
                data_files.append((str(model_file), 'big-lama/models'))
    
    return data_files

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=get_data_files(),
    hiddenimports=[
        'torch',
        'torchvision',
        'cv2',
        'numpy',
        'PIL',
        'PIL.Image',
        'model',
        'inference',
        'train'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='sora2_watermark_remover',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
"""
    
    with open('sora2.spec', 'w', encoding='utf-8') as f:
        f.write(spec_content)
    print("PyInstaller spec文件创建完成")

def build_exe():
    """使用PyInstaller打包exe"""
    print("开始打包exe文件...")
    
    # 使用spec文件打包
    subprocess.check_call([sys.executable, "-m", "PyInstaller", "sora2.spec", "--clean"])
    
    print("exe打包完成！")

def create_distribution():
    """创建发布包"""
    print("创建发布包...")
    
    dist_dir = Path('dist')
    release_dir = Path('sora2_release')
    
    # 创建发布目录
    if release_dir.exists():
        shutil.rmtree(release_dir)
    release_dir.mkdir(exist_ok=True)
    
    # 复制exe文件
    exe_file = dist_dir / 'sora2_watermark_remover.exe'
    if exe_file.exists():
        shutil.copy2(exe_file, release_dir / 'sora2_watermark_remover.exe')
    
    # 复制必要的资源文件
    resources_to_copy = [
        'images',
        'big-lama',
        'README.md'
    ]
    
    for resource in resources_to_copy:
        if Path(resource).exists():
            if Path(resource).is_dir():
                shutil.copytree(resource, release_dir / resource)
            else:
                shutil.copy2(resource, release_dir / resource)
    
    # 创建使用说明
    readme_content = """# Sora2 水印去除工具

## 使用说明

1. 双击运行 `sora2_watermark_remover.exe`
2. 在命令行界面中，按照提示操作
3. 支持两种模式：
   - 训练模式：训练新的水印检测模型
   - 推理模式：使用现有模型去除水印

## 文件结构

- `images/` - 示例图片目录
- `big-lama/` - 模型配置和权重文件
- `README.md` - 详细说明文档

## 命令行参数

```bash
# 推理模式（默认）
sora2_watermark_remover.exe --mode inference --image images/1.png

# 训练模式
sora2_watermark_remover.exe --mode train
```
"""
    
    with open(release_dir / '使用说明.txt', 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    print(f"发布包已创建在: {release_dir}")

def main():
    """主函数"""
    print("=== Sora2 水印去除工具打包程序 ===")
    
    try:
        # 1. 安装依赖
        install_dependencies()
        
        # 2. 创建spec文件
        create_pyinstaller_spec()
        
        # 3. 打包exe
        build_exe()
        
        # 4. 创建发布包
        create_distribution()
        
        print("\n=== 打包完成！ ===")
        print("发布包位于: sora2_release/")
        print("主要文件:")
        print("  - sora2_watermark_remover.exe (主程序)")
        print("  - images/ (示例图片)")
        print("  - big-lama/ (模型文件)")
        print("  - 使用说明.txt (使用说明)")
        
    except Exception as e:
        print(f"打包过程中出现错误: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()