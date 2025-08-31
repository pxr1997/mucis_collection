"""
FFmpeg Python 工具模块
使用 ffmpeg-python 包进行音频处理
"""

import ffmpeg
import os
import subprocess
from pathlib import Path
from typing import Optional, Tuple, Dict, Any


class FFmpegProcessor:
    """FFmpeg 音频处理器"""
    
    def __init__(self, ffmpeg_path: Optional[str] = None):
        """
        初始化 FFmpeg 处理器
        
        Args:
            ffmpeg_path: FFmpeg 可执行文件路径，如果为 None 则使用系统默认
        """
        self.ffmpeg_path = ffmpeg_path
        self._check_ffmpeg()
    
    def _check_ffmpeg(self) -> bool:
        """检查 FFmpeg 是否可用"""
        try:
            if self.ffmpeg_path:
                # 使用指定的 FFmpeg 路径
                result = subprocess.run([self.ffmpeg_path, '-version'], 
                                      capture_output=True, text=True, timeout=5)
            else:
                # 使用系统 FFmpeg
                result = subprocess.run(['ffmpeg', '-version'], 
                                      capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0:
                print(f"✅ FFmpeg 可用: {result.stdout.split()[2] if result.stdout else 'Unknown version'}")
                return True
            else:
                print(f"❌ FFmpeg 检查失败: {result.stderr}")
                return False
                
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            print(f"❌ FFmpeg 检查异常: {e}")
            return False
    
    def convert_audio(self, input_path: str, output_path: str, 
                      output_format: str = 'mp3', 
                      bitrate: str = '192k',
                      sample_rate: int = 44100) -> bool:
        """
        转换音频格式
        
        Args:
            input_path: 输入音频文件路径
            output_path: 输出音频文件路径
            output_format: 输出格式 (mp3, m4a, wav, ogg等)
            bitrate: 比特率 (如 '128k', '192k', '320k')
            sample_rate: 采样率 (Hz)
            
        Returns:
            bool: 转换是否成功
        """
        try:
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # 构建 FFmpeg 命令
            stream = ffmpeg.input(input_path)
            
            # 根据输出格式设置编码参数
            if output_format == 'mp3':
                stream = ffmpeg.output(stream, output_path,
                                     acodec='libmp3lame',
                                     ab=bitrate,
                                     ar=sample_rate)
            elif output_format == 'm4a':
                stream = ffmpeg.output(stream, output_path,
                                     acodec='aac',
                                     ab=bitrate,
                                     ar=sample_rate)
            elif output_format == 'wav':
                stream = ffmpeg.output(stream, output_path,
                                     acodec='pcm_s16le',
                                     ar=sample_rate)
            elif output_format == 'ogg':
                stream = ffmpeg.output(stream, output_path,
                                     acodec='libvorbis',
                                     ab=bitrate,
                                     ar=sample_rate)
            else:
                # 默认使用 MP3
                stream = ffmpeg.output(stream, output_path,
                                     acodec='libmp3lame',
                                     ab=bitrate,
                                     ar=sample_rate)
            
            # 执行转换
            if self.ffmpeg_path:
                ffmpeg.run(stream, cmd=self.ffmpeg_path, overwrite_output=True)
            else:
                ffmpeg.run(stream, overwrite_output=True)
            
            print(f"✅ 音频转换成功: {input_path} -> {output_path}")
            return True
            
        except Exception as e:
            print(f"❌ 音频转换失败: {e}")
            return False
    
    def extract_audio_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        提取音频文件信息
        
        Args:
            file_path: 音频文件路径
            
        Returns:
            Dict: 包含音频信息的字典，失败时返回 None
        """
        try:
            # 使用 ffprobe 获取音频信息
            probe_cmd = 'ffprobe' if not self.ffmpeg_path else os.path.join(
                os.path.dirname(self.ffmpeg_path), 'ffprobe.exe' if os.name == 'nt' else 'ffprobe'
            )
            
            # 获取基本信息
            result = subprocess.run([
                probe_cmd, '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', file_path
            ], capture_output=True, text=True, timeout=10)
            
            if result.returncode != 0:
                print(f"❌ 获取音频信息失败: {result.stderr}")
                return None
            
            import json
            info = json.loads(result.stdout)
            
            # 提取关键信息
            audio_info = {
                'format': info.get('format', {}).get('format_name', 'unknown'),
                'duration': float(info.get('format', {}).get('duration', 0)),
                'size': int(info.get('format', {}).get('size', 0)),
                'bitrate': int(info.get('format', {}).get('bit_rate', 0)),
                'streams': []
            }
            
            # 提取音频流信息
            for stream in info.get('streams', []):
                if stream.get('codec_type') == 'audio':
                    audio_info['streams'].append({
                        'codec': stream.get('codec_name', 'unknown'),
                        'sample_rate': int(stream.get('sample_rate', 0)),
                        'channels': int(stream.get('channels', 0)),
                        'bitrate': int(stream.get('bit_rate', 0))
                    })
            
            return audio_info
            
        except Exception as e:
            print(f"❌ 提取音频信息失败: {e}")
            return None
    
    def normalize_audio(self, input_path: str, output_path: str, 
                       target_level: float = -20.0) -> bool:
        """
        音频标准化（音量调节）
        
        Args:
            input_path: 输入音频文件路径
            output_path: 输出音频文件路径
            target_level: 目标音量级别 (dB)
            
        Returns:
            bool: 处理是否成功
        """
        try:
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # 构建 FFmpeg 命令进行音频标准化
            stream = ffmpeg.input(input_path)
            
            # 使用 loudnorm 滤镜进行音频标准化
            stream = ffmpeg.filter(stream, 'loudnorm', 
                                 i=f'{target_level}:{target_level}:1',
                                 lra=11, tp=-2.0)
            
            # 输出为 MP3 格式
            stream = ffmpeg.output(stream, output_path,
                                 acodec='libmp3lame',
                                 ab='192k',
                                 ar=44100)
            
            # 执行处理
            if self.ffmpeg_path:
                ffmpeg.run(stream, cmd=self.ffmpeg_path, overwrite_output=True)
            else:
                ffmpeg.run(stream, overwrite_output=True)
            
            print(f"✅ 音频标准化成功: {input_path} -> {output_path}")
            return True
            
        except Exception as e:
            print(f"❌ 音频标准化失败: {e}")
            return False
    
    def trim_audio(self, input_path: str, output_path: str, 
                   start_time: float, duration: float) -> bool:
        """
        裁剪音频
        
        Args:
            input_path: 输入音频文件路径
            output_path: 输出音频文件路径
            start_time: 开始时间（秒）
            duration: 持续时间（秒）
            
        Returns:
            bool: 处理是否成功
        """
        try:
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # 构建 FFmpeg 命令进行音频裁剪
            stream = ffmpeg.input(input_path, ss=start_time, t=duration)
            
            # 输出为 MP3 格式
            stream = ffmpeg.output(stream, output_path,
                                 acodec='libmp3lame',
                                 ab='192k',
                                 ar=44100)
            
            # 执行处理
            if self.ffmpeg_path:
                ffmpeg.run(stream, cmd=self.ffmpeg_path, overwrite_output=True)
            else:
                ffmpeg.run(stream, overwrite_output=True)
            
            print(f"✅ 音频裁剪成功: {input_path} -> {output_path}")
            return True
            
        except Exception as e:
            print(f"❌ 音频裁剪失败: {e}")
            return False


# 使用示例
def example_usage():
    """使用示例"""
    print("🎵 FFmpeg Python 使用示例")
    
    # 创建处理器实例
    processor = FFmpegProcessor()
    
    # 示例：转换音频格式
    # processor.convert_audio('input.m4a', 'output.mp3', 'mp3', '192k')
    
    # 示例：获取音频信息
    # info = processor.extract_audio_info('audio.mp3')
    # if info:
    #     print(f"音频信息: {info}")
    
    # 示例：音频标准化
    # processor.normalize_audio('input.mp3', 'normalized.mp3', -20.0)
    
    # 示例：音频裁剪
    # processor.trim_audio('input.mp3', 'trimmed.mp3', 10.0, 30.0)


if __name__ == "__main__":
    example_usage()
