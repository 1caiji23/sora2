#!/usr/bin/env python3
"""
GitHub仓库上传脚本
使用此脚本将sora2项目上传到GitHub
"""

import os
import sys
import subprocess
from pathlib import Path

def run_command(cmd, cwd=None):
    """运行命令并返回结果"""
    print(f"执行命令: {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"命令执行失败: {result.stderr}")
        return False
    print(f"命令执行成功: {result.stdout}")
    return True

def create_gitignore():
    """创建.gitignore文件"""
    gitignore_content = """# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# Virtual Environment
venv/
env/
ENV/
env.bak/
venv.bak/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# 项目特定
*.exe
*.zip
sora2_portable/
sora2_release/
test_output.mp4
*.pth
*.ckpt
*.log
"""
    
    with open(".gitignore", "w", encoding="utf-8") as f:
        f.write(gitignore_content)
    print("已创建.gitignore文件")

def create_readme():
    """创建README.md文件"""
    readme_content = """# sora2 - 视频去水印工具

一个基于深度学习的视频去水印工具，支持动漫风格的前端界面。

## 功能特点

- 🎨 **动漫风格前端界面**：美观的Web界面，支持拖拽上传
- 🎬 **视频去水印**：使用深度学习模型去除视频水印
- 🔊 **音频处理**：自动提取和合并音频
- 📊 **实时进度**：处理进度实时显示
- 💾 **结果下载**：支持自定义保存路径

## 系统要求

- Python 3.11+
- Windows 10/11 64位
- 8GB以上内存
- CUDA支持（可选，用于GPU加速）

## 安装说明

1. 克隆仓库
```bash
git clone https://github.com/yourusername/sora2.git
cd sora2
```

2. 安装依赖
```bash
pip install -r requirements.txt
```

3. 启动前端服务
```bash
python ui/server.py
```

4. 打开浏览器访问 http://localhost:8000

## 使用方法

1. 启动前端服务器
2. 在浏览器中打开 http://localhost:8000
3. 上传需要去水印的视频文件
4. 等待处理完成
5. 下载处理后的视频

## 项目结构

```
sora2/
├── ui/                   # 前端界面文件
│   ├── anime_video_dewatermark_v3_2.html  # 主页面
│   ├── anime_theme.css   # 样式文件
│   └── server.py         # 前端服务器
├── big-lama/             # 模型文件
├── images/               # 图片资源
├── mask_images/          # 遮罩图片
├── main.py               # 主程序
├── inference.py          # 推理代码
├── video_watermark_removal.py  # 视频处理
└── requirements.txt      # 依赖列表
```

## 便携版使用

项目包含便携版，可以直接运行：

1. 解压 `sora2_portable.zip`
2. 进入 `sora2_portable` 目录
3. 双击 `start_frontend.bat`
4. 等待浏览器自动打开

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！

## 联系方式

如有问题，请提交Issue或联系开发者。
"""
    
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme_content)
    print("已创建README.md文件")

def main():
    """主函数"""
    print("=== GitHub仓库上传脚本 ===")
    print()
    
    # 检查是否在项目根目录
    if not os.path.exists("ui") or not os.path.exists("main.py"):
        print("错误：请在项目根目录运行此脚本")
        return False
    
    # 创建.gitignore文件
    create_gitignore()
    
    # 创建README.md文件
    create_readme()
    
    # 初始化Git仓库
    if not os.path.exists(".git"):
        if not run_command("git init"):
            return False
    
    # 添加所有文件
    if not run_command("git add ."):
        return False
    
    # 提交更改
    if not run_command('git commit -m "Initial commit: Add sora2 video watermark removal tool"'):
        return False
    
    # 提示用户创建远程仓库
    print("\n=== 下一步操作 ===")
    print("1. 请访问 https://github.com")
    print("2. 登录您的GitHub账户")
    print("3. 点击右上角的 '+' 按钮，选择 'New repository'")
    print("4. 填写仓库信息：")
    print("   - Repository name: sora2")
    print("   - Description: 视频去水印工具")
    print("   - 选择 Public 或 Private")
    print("   - 勾选 'Add a README file'")
    print("5. 点击 'Create repository'")
    print()
    print("6. 创建成功后，复制仓库URL，然后运行以下命令：")
    print("   git remote add origin https://github.com/yourusername/sora2.git")
    print("   git branch -M main")
    print("   git push -u origin main")
    print()
    print("请将 'yourusername' 替换为您的GitHub用户名")
    
    return True

if __name__ == "__main__":
    success = main()
    if success:
        print("\n脚本执行成功！请按照上述步骤完成GitHub仓库创建和上传。")
    else:
        print("\n脚本执行失败！")
        sys.exit(1)