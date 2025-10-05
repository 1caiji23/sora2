#!/usr/bin/env python3
"""
前端项目打包脚本 - 包含前端界面的完整exe打包
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def check_pyinstaller():
    """检查并安装PyInstaller"""
    try:
        import PyInstaller
        print("✅ PyInstaller 已安装")
        return True
    except ImportError:
        print("❌ PyInstaller 未安装，正在安装...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
            print("✅ PyInstaller 安装成功")
            return True
        except subprocess.CalledProcessError:
            print("❌ PyInstaller 安装失败")
            return False

def create_frontend_spec():
    """创建前端项目的spec文件"""
    spec_content = """# -*- mode: python ; coding: utf-8 -*-

import sys
from pathlib import Path

# 项目根目录
project_root = Path(__file__).parent

block_cipher = None

a = Analysis(
    ['ui/server.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        # 前端文件
        ('ui/anime_theme.css', 'ui'),
        ('ui/anime_video_dewatermark_v3_2.html', 'ui'),
        ('ui/index.html', 'ui'),
        ('ui/image（Tip）/1.jpg', 'ui/image（Tip）'),
        ('ui/image（Tip）/2.jpg', 'ui/image（Tip）'),
        
        # 后端模型和配置
        ('big-lama/config.yaml', 'big-lama'),
        ('big-lama/models/best.ckpt', 'big-lama/models'),
        
        # 图片资源
        ('images/', 'images'),
        ('mask_images/', 'mask_images'),
        
        # Python脚本
        ('main.py', '.'),
        ('inference.py', '.'),
        ('train.py', '.'),
        ('video_watermark_removal.py', '.'),
    ],
    hiddenimports=[
        'torch',
        'torchvision',
        'cv2',
        'numpy',
        'PIL',
        'PIL.Image',
        'http.server',
        'socketserver',
        'webbrowser',
        'threading',
        'json',
        'tempfile',
        'shutil',
        'subprocess',
        'cgi',
        'pathlib',
        'moviepy.editor',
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
    name='sora2_frontend',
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
    
    spec_file = Path("sora2_frontend.spec")
    with open(spec_file, 'w', encoding='utf-8') as f:
        f.write(spec_content)
    print(f"✅ 创建spec文件: {spec_file}")
    return spec_file

def build_exe():
    """构建exe文件"""
    print("🚀 开始构建前端exe文件...")
    
    # 创建spec文件
    spec_file = create_frontend_spec()
    
    # 使用PyInstaller构建
    cmd = [
        'pyinstaller',
        '--clean',
        '--noconfirm',
        str(spec_file)
    ]
    
    print(f"📦 执行打包命令: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode == 0:
            print("✅ exe文件构建成功")
            print(result.stdout)
            return True
        else:
            print("❌ exe文件构建失败")
            print("错误输出:", result.stderr)
            return False
    except subprocess.TimeoutExpired:
        print("❌ 打包过程超时")
        return False
    except Exception as e:
        print(f"❌ 打包过程出错: {e}")
        return False

def create_release_package():
    """创建发布包"""
    print("📦 创建发布包...")
    
    # 创建发布目录
    release_dir = Path("sora2_frontend_release")
    if release_dir.exists():
        shutil.rmtree(release_dir)
    release_dir.mkdir()
    
    # 复制exe文件
    dist_dir = Path("dist")
    if dist_dir.exists():
        exe_files = list(dist_dir.glob("*.exe"))
        if exe_files:
            for exe_file in exe_files:
                shutil.copy2(exe_file, release_dir)
                print(f"✅ 复制exe文件: {exe_file.name}")
    
    # 复制必要的资源文件
    resources_to_copy = [
        ('ui/', 'ui'),
        ('big-lama/', 'big-lama'),
        ('images/', 'images'),
        ('mask_images/', 'mask_images'),
    ]
    
    for src, dest in resources_to_copy:
        src_path = Path(src)
        dest_path = release_dir / dest
        if src_path.exists():
            if src_path.is_dir():
                shutil.copytree(src_path, dest_path, dirs_exist_ok=True)
            else:
                shutil.copy2(src_path, dest_path)
            print(f"✅ 复制资源文件: {src} -> {dest}")
    
    # 创建使用说明
    readme_content = """# sora2 前端去水印工具

## 使用说明

### 启动方式
1. 双击运行 `sora2_frontend.exe`
2. 程序会自动启动浏览器打开前端界面
3. 如果浏览器没有自动打开，请手动访问: http://localhost:8000

### 功能说明
- 支持视频上传和水印去除
- 自动提取和合并音频
- 实时进度显示
- 处理完成后可下载无水印视频

### 系统要求
- Windows 10/11 64位
- 需要安装 Visual C++ Redistributable
- 建议8GB以上内存

### 注意事项
- 首次启动可能需要较长时间加载模型
- 视频处理时间取决于视频大小和电脑性能
- 请确保有足够的磁盘空间存储临时文件

### 故障排除
如果程序无法启动，请尝试：
1. 以管理员身份运行
2. 关闭杀毒软件后重试
3. 检查是否安装了必要的运行库

## 技术支持
如有问题请联系开发者
"""
    
    readme_file = release_dir / "使用说明.txt"
    with open(readme_file, 'w', encoding='utf-8') as f:
        f.write(readme_content)
    print("✅ 创建使用说明文件")
    
    return release_dir

def main():
    """主函数"""
    print("🎯 sora2 前端项目打包工具")
    print("=" * 50)
    
    # 检查PyInstaller
    if not check_pyinstaller():
        print("❌ 无法继续打包，请手动安装PyInstaller")
        return False
    
    # 构建exe
    if not build_exe():
        print("❌ exe构建失败")
        return False
    
    # 创建发布包
    release_dir = create_release_package()
    
    print("\n🎉 打包完成！")
    print(f"📁 发布包位置: {release_dir.absolute()}")
    print("\n📋 发布包包含:")
    print("  - sora2_frontend.exe (主程序)")
    print("  - ui/ (前端界面文件)")
    print("  - big-lama/ (模型文件)")
    print("  - images/ (图片资源)")
    print("  - mask_images/ (掩码图片)")
    print("  - 使用说明.txt")
    print("\n🚀 使用方法:")
    print("  1. 双击运行 sora2_frontend.exe")
    print("  2. 程序会自动打开浏览器")
    print("  3. 上传视频并开始处理")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        if success:
            print("\n✅ 打包流程完成！")
        else:
            print("\n❌ 打包流程失败")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n⏹️ 用户中断打包")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 打包过程中出现错误: {e}")
        sys.exit(1)