#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化的FFmpeg项目内安装脚本
"""

import os
import platform
import zipfile
import requests
from pathlib import Path

def download_ffmpeg():
    """下载并安装FFmpeg到项目目录"""
    
    # 项目配置
    project_root = Path(__file__).parent
    ffmpeg_dir = project_root / "ffmpeg"
    ffmpeg_bin = ffmpeg_dir / "bin"
    
    # 创建目录
    ffmpeg_bin.mkdir(parents=True, exist_ok=True)
    
    # Windows系统
    if platform.system() == "Windows":
        url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
        filename = "ffmpeg-windows.zip"
        
        print("正在下载Windows版FFmpeg...")
        response = requests.get(url)
        
        with open(filename, 'wb') as f:
            f.write(response.content)
        
        print("正在解压...")
        with zipfile.ZipFile(filename, 'r') as zip_ref:
            zip_ref.extractall(ffmpeg_dir)
        
        # 查找并复制可执行文件
        for root, dirs, files in os.walk(ffmpeg_dir):
            for file in files:
                if file.lower() in ['ffmpeg.exe', 'ffprobe.exe']:
                    src = Path(root) / file
                    dst = ffmpeg_bin / file
                    import shutil
                    shutil.copy2(src, dst)
                    print(f"已复制: {file}")
        
        # 清理下载文件
        os.remove(filename)
        
        print(f"✅ FFmpeg安装完成！")
        print(f"位置: {ffmpeg_bin}")
        return True
    
    else:
        print("目前只支持Windows系统")
        print("Linux/macOS用户请使用系统包管理器安装FFmpeg")
        return False

if __name__ == "__main__":
    download_ffmpeg()


