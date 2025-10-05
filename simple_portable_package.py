#!/usr/bin/env python3
"""
简单便携式前端项目打包脚本
"""

import os
import sys
import shutil
import zipfile
from pathlib import Path

def create_portable_package():
    """创建便携式应用包"""
    print("Creating portable frontend application package...")
    print("=" * 50)
    
    # 创建便携包目录
    portable_dir = Path("sora2_portable")
    if portable_dir.exists():
        shutil.rmtree(portable_dir)
    portable_dir.mkdir()
    
    print("Creating portable directory...")
    
    # 复制项目文件
    files_to_copy = [
        # 前端文件
        ('ui/', 'ui'),
        # 后端模型和配置
        ('big-lama/', 'big-lama'),
        # 图片资源
        ('images/', 'images'),
        ('mask_images/', 'mask_images'),
        # Python脚本
        ('main.py', '.'),
        ('inference.py', '.'),
        ('train.py', '.'),
        ('video_watermark_removal.py', '.'),
    ]
    
    for src, dest in files_to_copy:
        src_path = Path(src)
        dest_path = portable_dir / dest
        if src_path.exists():
            if src_path.is_dir():
                shutil.copytree(src_path, dest_path, dirs_exist_ok=True)
            else:
                shutil.copy2(src_path, dest_path)
            print(f"Copied: {src} -> {dest}")
    
    # 创建启动脚本
    create_startup_scripts(portable_dir)
    
    # 创建使用说明
    create_readme(portable_dir)
    
    print("\nPortable package created successfully!")
    print(f"Location: {portable_dir.absolute()}")
    
    return portable_dir

def create_startup_scripts(portable_dir):
    """创建启动脚本"""
    print("Creating startup scripts...")
    
    # Windows批处理脚本
    bat_content = """@echo off
chcp 65001 >nul
title sora2 Frontend Watermark Remover

echo ========================================
echo    sora2 Frontend Watermark Remover
echo ========================================
echo.

echo Starting frontend server...
echo Service directory: %~dp0ui
echo Access URL: http://localhost:8000
echo Main page: http://localhost:8000/anime_video_dewatermark_v3_2.html
echo.

python ui/server.py

pause
"""
    
    bat_file = portable_dir / "start_frontend.bat"
    with open(bat_file, 'w', encoding='utf-8') as f:
        f.write(bat_content)
    print("Created Windows batch script")

def create_readme(portable_dir):
    """创建使用说明"""
    print("Creating README...")
    
    readme_content = """# sora2 Frontend Watermark Remover - Portable Version

## Usage Instructions

### System Requirements
- Windows 10/11 64-bit
- Python 3.11 or higher
- 8GB RAM recommended

### How to Start
1. Extract all files to a folder
2. Double-click 'start_frontend.bat'
3. Wait for the server to start
4. Browser will automatically open the frontend interface
5. If browser doesn't open, manually visit: http://localhost:8000

### Features
- Video upload and watermark removal
- Automatic audio extraction and merging
- Real-time progress display
- Download processed video without watermark

### File Structure
```
sora2_portable/
├── start_frontend.bat     # Windows startup script
├── ui/                    # Frontend interface files
├── big-lama/              # Model files
├── images/                # Image resources
├── mask_images/           # Mask images
└── README.txt            # This file
```

### Notes
- First startup may take longer to load models
- Processing time depends on video size and computer performance
- Make sure you have enough disk space for temporary files

### Troubleshooting

#### Problem 1: Cannot start server
- Check if port 8000 is occupied
- Try running as administrator
- Check firewall settings

#### Problem 2: Browser doesn't open automatically
- Manually visit: http://localhost:8000
- Check browser compatibility

#### Problem 3: Video processing fails
- Check if video format is supported (recommend MP4)
- Ensure enough disk space
- Check network connection

### Technical Support
Contact developer if you have any issues.
"""
    
    readme_file = portable_dir / "README.txt"
    with open(readme_file, 'w', encoding='utf-8') as f:
        f.write(readme_content)
    print("Created README file")

def create_zip_package(portable_dir):
    """创建压缩包"""
    print("Creating ZIP package...")
    
    zip_filename = "sora2_portable.zip"
    
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(portable_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, portable_dir.parent)
                zipf.write(file_path, arcname)
    
    print(f"Created ZIP package: {zip_filename}")

def main():
    """主函数"""
    try:
        portable_dir = create_portable_package()
        create_zip_package(portable_dir)
        
        print("\nPortable application package created successfully!")
        print("\nPackage contents:")
        
        # 显示打包内容
        for item in portable_dir.iterdir():
            if item.is_file():
                size = item.stat().st_size
                print(f"  File: {item.name} ({size:,} bytes)")
            else:
                file_count = len(list(item.rglob('*')))
                print(f"  Folder: {item.name}/ ({file_count} files)")
        
        print("\nHow to use:")
        print("  1. Extract sora2_portable.zip")
        print("  2. Enter sora2_portable folder")
        print("  3. Double-click 'start_frontend.bat'")
        print("  4. Wait for browser to open automatically")
        
        print("\nTips:")
        print("  - Make sure Python 3.11+ is installed")
        print("  - First startup may take some time to load models")
        
        return True
        
    except Exception as e:
        print(f"Error creating portable package: {e}")
        return False

if __name__ == "__main__":
    success = main()
    if success:
        print("\nPackage creation completed successfully!")
    else:
        print("\nPackage creation failed!")
        sys.exit(1)