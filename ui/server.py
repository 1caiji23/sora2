#!/usr/bin/env python3
"""
前端界面服务器 - 支持视频处理
"""

import os
import http.server
import socketserver
import webbrowser
import threading
import time
import json
import tempfile
import shutil
import subprocess
from pathlib import Path
import cgi
import sys
try:
    from moviepy.editor import VideoFileClip
except ImportError:
    VideoFileClip = None

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """自定义HTTP请求处理器"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(Path(__file__).parent), **kwargs)
    
    def do_POST(self):
        """处理POST请求"""
        if self.path == '/process_video':
            self.process_video()
        else:
            super().do_POST()
    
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
            
            print(f"视频上传完成: {input_video_path}")
            
            # 提取音频
            audio_path = temp_dir / "audio.aac"
            audio_extracted = self.extract_audio(input_video_path, audio_path)
            
            # 处理视频（去除水印）
            if self.process_video_watermark(input_video_path, output_video_path):
                print(f"视频水印去除完成: {output_video_path}")
                
                # 合并音频和视频
                final_video_path = temp_dir / "final_video.mp4"
                if audio_extracted and self.merge_audio_video(output_video_path, audio_path, final_video_path):
                    print(f"音视频合并完成: {final_video_path}")
                    # 返回处理后的视频
                    self.send_video_response(final_video_path)
                else:
                    print("音视频合并失败，返回无音频的视频")
                    # 如果合并失败，返回无音频的视频
                    self.send_video_response(output_video_path)
            else:
                print("视频水印去除失败，返回原始视频")
                # 如果处理失败，返回原始视频
                self.send_video_response(input_video_path)
            
            # 清理临时文件（延迟清理，给用户足够时间下载）
            def cleanup_later():
                time.sleep(300)  # 5分钟后清理
                try:
                    shutil.rmtree(temp_dir)
                    print(f"临时文件已清理: {temp_dir}")
                except Exception as e:
                    print(f"清理临时文件失败: {e}")
            
            # 在后台线程中延迟清理
            cleanup_thread = threading.Thread(target=cleanup_later)
            cleanup_thread.daemon = True
            cleanup_thread.start()
            
            print(f"临时文件将在5分钟后清理: {temp_dir}")
            
        except Exception as e:
            print(f"处理视频时出错: {e}")
            import traceback
            traceback.print_exc()
            self.send_error(500, f"Internal server error: {str(e)}")
    
    def extract_audio(self, video_path, audio_path):
        """从视频中提取音频"""
        try:
            print(f"开始提取音频: {video_path} -> {audio_path}")
            
            # 检查输入视频文件是否存在
            if not video_path.exists():
                print(f"错误：视频文件不存在: {video_path}")
                return False
            
            # 优先使用moviepy提取音频
            if VideoFileClip is not None:
                try:
                    video = VideoFileClip(str(video_path))
                    
                    # 检查视频是否有音频
                    if video.audio is None:
                        print(f"警告：视频没有音频轨道: {video_path}")
                        video.close()
                        return False
                    
                    # 提取音频
                    audio = video.audio
                    audio.write_audiofile(str(audio_path), verbose=False, logger=None)
                    audio.close()
                    video.close()
                    
                    if os.path.exists(audio_path):
                        print("使用moviepy提取音频成功")
                        return True
                    else:
                        print("moviepy音频提取失败，尝试使用ffmpeg")
                except Exception as e:
                    print(f"moviepy音频提取失败: {e}，尝试使用ffmpeg")
            
            # 备用方案：使用ffmpeg提取音频
            try:
                cmd = [
                    'ffmpeg', '-i', str(video_path), 
                    '-vn', '-acodec', 'copy',
                    '-y', str(audio_path)
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                if result.returncode != 0:
                    print(f"使用ffmpeg直接复制音频失败: {result.stderr}")
                    
                    # 尝试使用ffmpeg重新编码音频
                    try:
                        cmd = [
                            'ffmpeg', '-i', str(video_path), 
                            '-vn', '-acodec', 'aac',
                            '-y', str(audio_path)
                        ]
                        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                        if result.returncode != 0:
                            print(f"使用ffmpeg重新编码音频也失败: {result.stderr}")
                            return False
                        print("使用ffmpeg重新编码音频成功")
                        return True
                    except Exception as e2:
                        print(f"使用ffmpeg重新编码音频时出错: {e2}")
                        return False
                
                print("使用ffmpeg直接复制音频成功")
                return True
            except FileNotFoundError:
                print("警告: ffmpeg未安装，跳过音频提取")
                return False
        except Exception as e:
            print(f"提取音频时出错: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def process_video_watermark(self, input_path, output_path):
        """调用视频水印去除程序"""
        try:
            print(f"开始处理视频水印去除: {input_path} -> {output_path}")
            
            # 检查输入文件是否存在
            if not input_path.exists():
                print(f"错误：输入视频文件不存在: {input_path}")
                return False
            
            # 构建视频水印去除脚本的路径
            watermark_script = project_root / 'video_watermark_removal.py'
            
            # 检查脚本是否存在
            if not watermark_script.exists():
                print(f"错误：视频水印去除脚本不存在: {watermark_script}")
                return False
            
            # 调用视频处理脚本
            cmd = [
                sys.executable, str(watermark_script),
                '--video', str(input_path),
                '--output', str(output_path),
                '--default_mode',
                '--frame_interval', '1'
            ]
            
            print(f"执行命令: {' '.join(cmd)}")
            print(f"工作目录: {project_root}")
            
            # 使用subprocess.Popen来实时获取输出，并设置工作目录为项目根目录
            process = subprocess.Popen(
                cmd, 
                stdout=subprocess.PIPE, 
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                cwd=project_root  # 设置工作目录为项目根目录
            )
            
            # 实时打印输出
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    print(output.strip())
            
            # 获取返回码
            return_code = process.poll()
            
            if return_code != 0:
                print(f"视频处理失败，返回码: {return_code}")
                return False
            
            # 检查输出文件是否存在且不为空
            if not output_path.exists():
                print(f"错误：输出视频文件不存在: {output_path}")
                return False
            
            file_size = output_path.stat().st_size
            if file_size == 0:
                print(f"错误：输出视频文件为空: {output_path}")
                return False
            
            print(f"视频处理成功完成，输出文件大小: {file_size} 字节")
            return True
            
        except Exception as e:
            print(f"调用视频处理程序时出错: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def merge_audio_video(self, video_path, audio_path, output_path):
        """合并音频和视频"""
        try:
            print(f"开始合并音频和视频: {video_path} + {audio_path} -> {output_path}")
            
            # 检查输入文件是否存在
            if not video_path.exists():
                print(f"错误：视频文件不存在: {video_path}")
                return False
            
            if not audio_path.exists():
                print(f"错误：音频文件不存在: {audio_path}")
                return False
            
            # 检查音频文件大小
            audio_size = audio_path.stat().st_size
            if audio_size == 0:
                print(f"警告：音频文件为空: {audio_path}，跳过音频合并")
                return False
            
            # 优先使用moviepy合并音视频
            if VideoFileClip is not None:
                try:
                    video_clip = VideoFileClip(str(video_path))
                    audio_clip = VideoFileClip(str(audio_path))
                    
                    # 确保音频长度与视频匹配
                    if audio_clip.duration > video_clip.duration:
                        audio_clip = audio_clip.subclip(0, video_clip.duration)
                    
                    final_clip = video_clip.set_audio(audio_clip)
                    final_clip.write_videofile(str(output_path), verbose=False, logger=None)
                    
                    video_clip.close()
                    audio_clip.close()
                    final_clip.close()
                    
                    if os.path.exists(output_path):
                        print("moviepy音视频合并成功")
                        return True
                    else:
                        print("moviepy音视频合并失败，尝试使用ffmpeg")
                except Exception as e:
                    print(f"moviepy音视频合并失败: {e}，尝试使用ffmpeg")
            
            # 备用方案：使用ffmpeg合并音视频
            cmd = [
                'ffmpeg', '-i', str(video_path), '-i', str(audio_path),
                '-c:v', 'copy', '-c:a', 'aac', '-map', '0:v:0', '-map', '1:a:0',
                '-y', str(output_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if result.returncode != 0:
                print(f"合并音频视频失败: {result.stderr}")
                return False
            print(f"使用ffmpeg合并音频和视频成功: {output_path}")
            return True
        except Exception as e:
            print(f"合并音频视频时出错: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def send_video_response(self, video_path):
        """发送视频文件响应"""
        try:
            # 检查视频文件是否存在
            if not video_path.exists():
                print(f"错误：视频文件不存在: {video_path}")
                self.send_error(404, "视频文件不存在")
                return
            
            # 检查文件大小
            file_size = video_path.stat().st_size
            if file_size == 0:
                print(f"错误：视频文件为空: {video_path}")
                self.send_error(500, "视频文件为空")
                return
            
            print(f"发送视频文件: {video_path}, 大小: {file_size} 字节")
            
            # 读取视频文件
            with open(video_path, 'rb') as f:
                video_data = f.read()
            
            # 设置响应头 - 修改为内联显示而不是下载
            self.send_response(200)
            self.send_header('Content-Type', 'video/mp4')
            self.send_header('Content-Length', str(len(video_data)))
            self.send_header('Content-Disposition', 'inline; filename=\"processed_video.mp4\"')
            self.send_header('Accept-Ranges', 'bytes')
            self.end_headers()
            
            # 发送视频数据
            self.wfile.write(video_data)
            
        except Exception as e:
            print(f"发送视频响应时出错: {e}")
            import traceback
            traceback.print_exc()
            self.send_error(500, "Error sending video response")
    
    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[HTTP Server] {format % args}")

def start_server(port=8000):
    """启动HTTP服务器"""
    
    # 切换到UI目录
    os.chdir(Path(__file__).parent)
    
    # 创建TCP服务器
    with socketserver.TCPServer(("", port), CustomHTTPRequestHandler) as httpd:
        print(f"🎯 前端服务器已启动")
        print(f"📁 服务目录: {Path(__file__).parent}")
        print(f"🌐 访问地址: http://localhost:{port}")
        print(f"📄 主页面: http://localhost:{port}/anime_video_dewatermark_v3_2.html")
        print("⏹️  按 Ctrl+C 停止服务器")
        print("-" * 50)
        
        # 自动打开浏览器
        def open_browser():
            time.sleep(1)  # 等待服务器启动
            webbrowser.open(f"http://localhost:{port}/anime_video_dewatermark_v3_2.html")
        
        threading.Thread(target=open_browser, daemon=True).start()
        
        try:
            # 启动服务器
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n🛑 服务器已停止")
        except Exception as e:
            print(f"❌ 服务器错误: {e}")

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
    PORT = 8000
    
    # 检查端口是否被占用
    if not check_port_available(PORT):
        print(f"⚠️  端口 {PORT} 已被占用，尝试使用端口 {PORT + 1}")
        PORT += 1
    
    # 启动服务器
    start_server(PORT)