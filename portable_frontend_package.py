#!/usr/bin/env python3
"""
便携式前端项目打包脚本 - 创建可直接运行的便携包
"""

import os
import sys
import shutil
import zipfile
from pathlib import Path

def create_portable_package():
    """创建便携式应用包"""
    print("🎯 创建便携式前端应用包")
    print("=" * 50)
    
    # 创建便携包目录
    portable_dir = Path("sora2_portable")
    if portable_dir.exists():
        shutil.rmtree(portable_dir)
    portable_dir.mkdir()
    
    print("📁 创建便携包目录...")
    
    # 复制Python解释器（如果存在）
    python_exe = Path(sys.executable)
    if python_exe.exists():
        shutil.copy2(python_exe, portable_dir / "python.exe")
        print("✅ 复制Python解释器")
    
    # 复制必要的Python包
    python_lib_dir = portable_dir / "Lib"
    python_lib_dir.mkdir()
    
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
            print(f"✅ 复制文件: {src} -> {dest}")
    
    # 创建启动脚本
    create_startup_scripts(portable_dir)
    
    # 创建使用说明
    create_readme(portable_dir)
    
    # 创建压缩包
    create_zip_package(portable_dir)
    
    print("\n🎉 便携包创建完成！")
    print(f"📁 便携包位置: {portable_dir.absolute()}")
    print("📦 压缩包位置: sora2_portable.zip")
    
    return portable_dir

def create_startup_scripts(portable_dir):
    """创建启动脚本"""
    print("📝 创建启动脚本...")
    
    # Windows批处理脚本
    bat_content = """@echo off
chcp 65001 >nul
title sora2 前端去水印工具

echo ========================================
echo    sora2 前端去水印工具
echo ========================================
echo.

echo 🚀 启动前端服务器...
echo 📁 服务目录: %~dp0ui
echo 🌐 访问地址: http://localhost:8000
echo 📄 主页面: http://localhost:8000/anime_video_dewatermark_v3_2.html
echo.

if exist "python.exe" (
    python.exe ui/server.py
) else (
    echo ❌ 未找到Python解释器，请确保已安装Python
    echo 📋 请安装Python 3.11+ 并重新运行此脚本
    pause
    exit /b 1
)

pause
"""
    
    bat_file = portable_dir / "启动前端.bat"
    with open(bat_file, 'w', encoding='utf-8') as f:
        f.write(bat_content)
    print("✅ 创建Windows启动脚本")
    
    # Python启动脚本
    py_content = """#!/usr/bin/env python3
"""
import os
import sys
import webbrowser
import time
from pathlib import Path

# 添加当前目录到Python路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

print("🎯 sora2 前端去水印工具")
print("=" * 50)

# 检查Python版本
if sys.version_info < (3, 11):
    print("❌ 需要Python 3.11或更高版本")
    print("📋 当前Python版本:", sys.version)
    input("按Enter键退出...")
    sys.exit(1)

# 启动服务器
try:
    os.chdir(current_dir / "ui")
    
    # 导入并启动服务器
    import http.server
    import socketserver
    import threading
    
    PORT = 8000
    
    # 检查端口是否可用
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("", PORT))
    except OSError:
        PORT += 1
    
    # 启动服务器线程
    def start_server():
        with socketserver.TCPServer(("", PORT), http.server.SimpleHTTPRequestHandler) as httpd:
            print(f"🌐 服务器已启动: http://localhost:{PORT}")
            print(f"📄 主页面: http://localhost:{PORT}/anime_video_dewatermark_v3_2.html")
            print("⏹️  按 Ctrl+C 停止服务器")
            httpd.serve_forever()
    
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    
    # 打开浏览器
    time.sleep(2)
    webbrowser.open(f"http://localhost:{PORT}/anime_video_dewatermark_v3_2.html")
    
    print("✅ 浏览器已自动打开")
    print("💡 如果浏览器没有打开，请手动访问上述地址")
    
    # 保持程序运行
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
        
except Exception as e:
    print(f"❌ 启动服务器时出错: {e}")
    input("按Enter键退出...")
"""
    
    py_file = portable_dir / "start_frontend.py"
    with open(py_file, 'w', encoding='utf-8') as f:
        f.write(py_content)
    print("✅ 创建Python启动脚本")

def create_readme(portable_dir):
    """创建使用说明"""
    print("📖 创建使用说明...")
    
    readme_content = """# sora2 便携式前端去水印工具

## 使用说明

### 系统要求
- Windows 10/11 64位系统
- 需要安装 Python 3.11 或更高版本(如果使用Python启动方式)
- 建议8GB以上内存

### 启动方式（二选一）

#### 方式一：使用批处理文件（推荐）
1. 双击运行 `启动前端.bat`
2. 程序会自动启动前端服务器
3. 浏览器会自动打开前端界面
4. 如果浏览器没有自动打开，请手动访问: http://localhost:8000

#### 方式二：使用Python脚本
1. 确保已安装 Python 3.11+
2. 双击运行 `start_frontend.py` 或使用命令: `python start_frontend.py`
3. 程序会自动启动前端服务器和浏览器

### 功能说明
- 📽️ 支持视频上传和水印去除
- 🎵 自动提取和合并音频
- 📊 实时进度显示
- 💾 处理完成后可下载无水印视频

### 文件结构
```
sora2_portable/
├── 启动前端.bat          # Windows启动脚本
├── start_frontend.py     # Python启动脚本
├── ui/                   # 前端界面文件
├── big-lama/             # 模型文件
├── images/               # 图片资源
├── mask_images/          # 掩码图片
└── 使用说明.txt          # 本文件
```

### 注意事项
- ⚠️ 首次启动可能需要较长时间加载模型
- ⏱️ 视频处理时间取决于视频大小和电脑性能
- 💾 请确保有足够的磁盘空间存储临时文件
- 🔒 如果被杀毒软件拦截，请添加白名单

### 故障排除

#### 问题1：无法启动服务器
- 检查端口8000是否被占用
- 尝试以管理员身份运行
- 检查防火墙设置

#### 问题2：浏览器没有自动打开
- 手动访问: http://localhost:8000
- 检查浏览器是否支持

#### 问题3：视频处理失败
- 检查视频文件格式是否支持（推荐MP4格式）
- 确保有足够的磁盘空间
- 检查网络连接（如果需要下载依赖）

### 技术支持
如有问题请联系开发者

## 更新日志
- v1.0: 初始版本发布
- 支持视频水印去除功能
- 提供便携式打包方案
"""
    
    readme_file = portable_dir / "使用说明.txt"
    with open(readme_file, 'w', encoding='utf-8') as f:
        f.write(readme_content)
    print("✅ 创建使用说明文件")

def create_zip_package(portable_dir):
    """创建压缩包"""
    print("📦 创建压缩包...")
    
    zip_filename = "sora2_portable.zip"
    
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(portable_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, portable_dir.parent)
                zipf.write(file_path, arcname)
    
    print(f"✅ 创建压缩包: {zip_filename}")

def main():
    """主函数"""
    try:
        portable_dir = create_portable_package()
        
        print("\n🎉 便携式应用包创建完成！")
        print("\n📋 打包内容:")
        
        # 显示打包内容
        for item in portable_dir.iterdir():
            if item.is_file():
                size = item.stat().st_size
                print(f"  📄 {item.name} ({size:,} bytes)")
            else:
                file_count = len(list(item.rglob('*')))
                print(f"  📁 {item.name}/ ({file_count} 个文件)")
        
        print("\n🚀 使用方法:")
        print("  1. 解压 sora2_portable.zip")
        print("  2. 进入 sora2_portable 文件夹")
        print("  3. 双击运行 '启动前端.bat'")
        print("  4. 等待浏览器自动打开前端界面")
        
        print("\n💡 提示:")
        print("  - 如果使用Python启动方式，需要先安装Python 3.11+")
        print("  - 批处理文件方式更简单，推荐使用")
        print("  - 首次启动可能需要一些时间加载模型")
        
        return True
        
    except Exception as e:
        print(f"❌ 创建便携包时出错: {e}")
        return False

if __name__ == "__main__":
    success = main()
    if success:
        print("\n✅ 打包流程完成！")
    else:
        print("\n❌ 打包流程失败")
        sys.exit(1)