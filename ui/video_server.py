#!/usr/bin/env python3
"""
视频处理服务器 - 处理视频上传和水印去除
"""

import http.server
import socketserver
import os
import json
import tempfile
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import cgi
import sys

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

class VideoProcessingHandler(http.server.SimpleHTTPRequestHandler):
    """视频处理请求处理器"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(Path(__file__).parent), **kwargs)
    
    def do_POST(self):
        """处理POST请求"""
        if self.path == '/process_video':
            self.process_video()
        else:
            self.send_error(404, "File not found")
    
    def process_video(self):
        """处理视频上传和水印去除"""
        try:
            # 解析multipart/form-data
            content_type = self.headers.get('Content-Type', '')
            if not content_type.startswith('multipart/form-data'):
                self.send_error(400, "Invalid content type")
                return
            
            # 解析表单数据
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={'REQUEST_METHOD': 'POST', 'CONTENT_TYPE': content_type}
            )
            
            # 获取上传的视频文件
            if 'video' not in form:
                self.send_error(400, "No video file uploaded")
                return
            
            video_field = form['video']
            if not video_field.file or not video_field.filename:
                self.send_error(400, "Invalid video file")
                return
            
            # 创建临时目录
            temp_dir = Path(tempfile.mkdtemp(prefix="video_upload_"))
            input_video_path = temp_dir / "input_video.mp4"
            output_video_path = temp_dir / "output_video.mp4"
            
            # 保存上传的视频文件
            with open(input_video_path, 'wb') as f:
                while True:
                    chunk = video_field.file.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
            
            # 提取音频
            audio_path = temp_dir / "audio.aac"
            self.extract_audio(input_video_path, audio_path)
            
            # 处理视频（去除水印）
            if self.process_video_watermark(input_video_path, output_video_path):
                # 合并音频和视频
                final_video_path = temp_dir / "final_video.mp4"
                if self.merge_audio_video(output_video_path, audio_path, final_video_path):
                    # 返回处理后的视频
                    self.send_video_response(final_video_path)
                else:
                    # 如果合并失败，返回无音频的视频
                    self.send_video_response(output_video_path)
            else:
                # 如果处理失败，返回原始视频
                self.send_video_response(input_video_path)
            
            # 清理临时文件
            shutil.rmtree(temp_dir)
            
        except Exception as e:
            print(f"处理视频时出错: {e}")
            self.send_error(500, f"Internal server error: {str(e)}")
    
    def extract_audio(self, video_path, audio_path):
        """提取视频中的音频"""
        try:
            cmd = [
                'ffmpeg', '-i', str(video_path), 
                '-vn', '-acodec', 'copy',
                '-y', str(audio_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if result.returncode != 0:
                print(f"提取音频失败: {result.stderr}")
                return False
            return True
        except Exception as e:
            print(f"提取音频时出错: {e}")
            return False
    
    def process_video_watermark(self, input_path, output_path):
        """调用视频水印去除程序"""
        try:
            # 调用视频处理脚本
            cmd = [
                'python', str(project_root / 'video_watermark_removal.py'),
                '--video', str(input_path),
                '--output', str(output_path),
                '--default_mode',
                '--frame_interval', '1'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
            if result.returncode != 0:
                print(f"视频处理失败: {result.stderr}")
                return False
            
            print("视频处理成功完成")
            return True
            
        except Exception as e:
            print(f"调用视频处理程序时出错: {e}")
            return False
    
    def merge_audio_video(self, video_path, audio_path, output_path):
        """合并音频和视频"""
        try:
            if not audio_path.exists():
                return False
                
            cmd = [
                'ffmpeg', '-i', str(video_path), '-i', str(audio_path),
                '-c:v', 'copy', '-c:a', 'aac', '-map', '0:v:0', '-map', '1:a:0',
                '-y', str(output_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if result.returncode != 0:
                print(f"合并音频视频失败: {result.stderr}")
                return False
            return True
        except Exception as e:
            print(f"合并音频视频时出错: {e}")
            return False
    
    def send_video_response(self, video_path):
        """发送视频文件响应"""
        try:
            # 读取视频文件
            with open(video_path, 'rb') as f:
                video_data = f.read()
            
            # 设置响应头
            self.send_response(200)
            self.send_header('Content-Type', 'video/mp4')
            self.send_header('Content-Length', str(len(video_data)))
            self.send_header('Content-Disposition', 'attachment; filename="processed_video.mp4"')
            self.end_headers()
            
            # 发送视频数据
            self.wfile.write(video_data)
            
        except Exception as e:
            print(f"发送视频响应时出错: {e}")
            self.send_error(500, "Error sending video response")
    
    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[Video Server] {format % args}")

def start_video_server(port=8001):
    """启动视频处理服务器"""
    
    # 切换到UI目录
    os.chdir(Path(__file__).parent)
    
    # 创建TCP服务器
    with socketserver.TCPServer(("", port), VideoProcessingHandler) as httpd:
        print(f"🎯 视频处理服务器已启动")
        print(f"📁 服务目录: {Path(__file__).parent}")
        print(f"🌐 访问地址: http://localhost:{port}")
        print("⏹️  按 Ctrl+C 停止服务器")
        print("-" * 50)
        
        try:
            # 启动服务器
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n🛑 视频服务器已停止")
        except Exception as e:
            print(f"❌ 视频服务器错误: {e}")

def check_port_available(port):
    """检查端口是否可用"""
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("", port))
            return True
    except OSError:
        return False

if __name__ == "__main__":
    # 设置端口
    PORT = 8001
    
    # 检查端口是否被占用
    if not check_port_available(PORT):
        print(f"⚠️  端口 {PORT} 已被占用，尝试使用端口 {PORT + 1}")
        PORT += 1
    
    # 启动服务器
    start_video_server(PORT)