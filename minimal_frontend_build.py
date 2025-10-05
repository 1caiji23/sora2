#!/usr/bin/env python3
"""
最小化前端项目打包脚本 - 避免复杂依赖问题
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

def build_exe():
    """构建exe文件 - 使用最简单的配置"""
    print("🚀 开始构建前端exe文件...")
    
    # 使用最简单的PyInstaller配置
    cmd = [
        'pyinstaller',
        '--name=sora2_frontend',
        '--onefile',
        '--console',
        '--add-data=ui;ui',
        '--add-data=big-lama;big-lama', 
        '--add-data=images;images',
        '--add-data=mask_images;mask_images',
        '--hidden-import=torch',
        '--hidden-import=torchvision',
        '--hidden-import=cv2',
        '--hidden-import=numpy',
        '--hidden-import=PIL',
        '--hidden-import=PIL.Image',
        '--hidden-import=http.server',
        '--hidden-import=socketserver',
        '--hidden-import=webbrowser',
        '--hidden-import=threading',
        '--hidden-import=json',
        '--hidden-import=tempfile',
        '--hidden-import=shutil',
        '--hidden-import=subprocess',
        '--hidden-import=cgi',
        '--hidden-import=pathlib',
        # 排除可能导致问题的包
        '--exclude-module=matplotlib',
        '--exclude-module=moviepy',
        'ui/server.py'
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
            
            # 尝试非单文件模式
            print("\n🔄 尝试非单文件模式...")
            cmd_no_onefile = cmd.copy()
            cmd_no_onefile.remove('--onefile')
            
            result2 = subprocess.run(cmd_no_onefile, capture_output=True, text=True, timeout=600)
            if result2.returncode == 0:
                print("✅ 非单文件模式构建成功")
                return True
            else:
                print("❌ 非单文件模式也失败")
                print("错误输出:", result2.stderr)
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
    
    # 复制exe文件或整个dist目录
    dist_dir = Path("dist")
    if dist_dir.exists():
        # 检查是单文件模式还是文件夹模式
        if (dist_dir / "sora2_frontend").exists():
            # 文件夹模式 - 复制整个文件夹
            shutil.copytree(dist_dir / "sora2_frontend", release_dir / "sora2_frontend")
            print("✅ 复制程序文件夹")
        else:
            # 单文件模式 - 复制exe文件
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
1. 如果打包为单文件模式：双击运行 `sora2_frontend.exe`
2. 如果打包为文件夹模式：进入 `sora2_frontend` 文件夹，双击运行 `sora2_frontend.exe`
3. 程序会自动启动浏览器打开前端界面
4. 如果浏览器没有自动打开，请手动访问: http://localhost:8000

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
    
    # 检查发布包内容
    for item in release_dir.iterdir():
        if item.is_file():
            print(f"  - {item.name} (文件)")
        else:
            print(f"  - {item.name}/ (文件夹)")
    
    print("\n🚀 使用方法:")
    print("  1. 进入发布包目录")
    print("  2. 根据打包模式选择启动方式")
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