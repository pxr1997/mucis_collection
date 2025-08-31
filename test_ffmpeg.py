#!/usr/bin/env python3
"""
测试 FFmpeg Python 功能
"""

import os
import sys
from pathlib import Path

# 添加当前目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ffmpeg_utils import FFmpegProcessor


def test_ffmpeg_basic():
    """测试基本 FFmpeg 功能"""
    print("🧪 测试基本 FFmpeg 功能")
    
    # 创建处理器实例
    processor = FFmpegProcessor()
    
    # 检查 FFmpeg 是否可用
    if not processor._check_ffmpeg():
        print("❌ FFmpeg 不可用，跳过测试")
        return False
    
    print("✅ FFmpeg 检查通过")
    return True


def test_audio_info_extraction():
    """测试音频信息提取"""
    print("\n🔍 测试音频信息提取")
    
    processor = FFmpegProcessor()
    
    # 查找音频文件进行测试
    audio_files = []
    audio_dir = Path("audio_files")
    
    if audio_dir.exists():
        for file_path in audio_dir.glob("*"):
            if file_path.suffix.lower() in ['.mp3', '.m4a', '.wav', '.ogg']:
                audio_files.append(file_path)
    
    if not audio_files:
        print("⚠️ 没有找到音频文件进行测试")
        return False
    
    # 测试第一个音频文件
    test_file = audio_files[0]
    print(f"📁 测试文件: {test_file}")
    
    try:
        info = processor.extract_audio_info(str(test_file))
        if info:
            print("✅ 音频信息提取成功:")
            print(f"   格式: {info['format']}")
            print(f"   时长: {info['duration']:.2f} 秒")
            print(f"   大小: {info['size'] / 1024 / 1024:.2f} MB")
            print(f"   比特率: {info['bitrate'] / 1000:.0f} kbps")
            
            if info['streams']:
                stream = info['streams'][0]
                print(f"   编码: {stream['codec']}")
                print(f"   采样率: {stream['sample_rate']} Hz")
                print(f"   声道: {stream['channels']}")
            
            return True
        else:
            print("❌ 音频信息提取失败")
            return False
            
    except Exception as e:
        print(f"❌ 音频信息提取异常: {e}")
        return False


def test_audio_conversion():
    """测试音频格式转换"""
    print("\n🔄 测试音频格式转换")
    
    processor = FFmpegProcessor()
    
    # 查找音频文件进行测试
    audio_files = []
    audio_dir = Path("audio_files")
    
    if audio_dir.exists():
        for file_path in audio_dir.glob("*"):
            if file_path.suffix.lower() in ['.mp3', '.m4a', '.wav', '.ogg']:
                audio_files.append(file_path)
    
    if not audio_files:
        print("⚠️ 没有找到音频文件进行测试")
        return False
    
    # 测试第一个音频文件
    test_file = audio_files[0]
    output_file = test_file.parent / f"converted_{test_file.stem}.mp3"
    
    print(f"📁 转换文件: {test_file} -> {output_file}")
    
    try:
        success = processor.convert_audio(
            str(test_file),
            str(output_file),
            'mp3',
            '192k',
            44100
        )
        
        if success and output_file.exists():
            print(f"✅ 音频转换成功: {output_file}")
            print(f"   文件大小: {output_file.stat().st_size / 1024 / 1024:.2f} MB")
            
            # 清理测试文件
            output_file.unlink()
            print("🧹 已清理测试输出文件")
            
            return True
        else:
            print("❌ 音频转换失败")
            return False
            
    except Exception as e:
        print(f"❌ 音频转换异常: {e}")
        return False


def test_audio_trimming():
    """测试音频裁剪"""
    print("\n✂️ 测试音频裁剪")
    
    processor = FFmpegProcessor()
    
    # 查找音频文件进行测试
    audio_files = []
    audio_dir = Path("audio_files")
    
    if audio_dir.exists():
        for file_path in audio_dir.glob("*"):
            if file_path.suffix.lower() in ['.mp3', '.m4a', '.wav', '.ogg']:
                audio_files.append(file_path)
    
    if not audio_files:
        print("⚠️ 没有找到音频文件进行测试")
        return False
    
    # 测试第一个音频文件
    test_file = audio_files[0]
    output_file = test_file.parent / f"trimmed_{test_file.stem}.mp3"
    
    print(f"📁 裁剪文件: {test_file} -> {output_file}")
    print(f"   裁剪: 从第 10 秒开始，持续 30 秒")
    
    try:
        success = processor.trim_audio(
            str(test_file),
            str(output_file),
            10.0,  # 开始时间
            30.0   # 持续时间
        )
        
        if success and output_file.exists():
            print(f"✅ 音频裁剪成功: {output_file}")
            print(f"   文件大小: {output_file.stat().st_size / 1024 / 1024:.2f} MB")
            
            # 清理测试文件
            output_file.unlink()
            print("🧹 已清理测试输出文件")
            
            return True
        else:
            print("❌ 音频裁剪失败")
            return False
            
    except Exception as e:
        print(f"❌ 音频裁剪异常: {e}")
        return False


def main():
    """主测试函数"""
    print("🎵 FFmpeg Python 功能测试")
    print("=" * 50)
    
    # 测试基本功能
    basic_ok = test_ffmpeg_basic()
    if not basic_ok:
        print("\n❌ 基本功能测试失败，停止后续测试")
        return
    
    # 测试音频信息提取
    info_ok = test_audio_info_extraction()
    
    # 测试音频转换
    conversion_ok = test_audio_conversion()
    
    # 测试音频裁剪
    trimming_ok = test_audio_trimming()
    
    # 总结
    print("\n" + "=" * 50)
    print("📊 测试结果总结:")
    print(f"   基本功能: {'✅ 通过' if basic_ok else '❌ 失败'}")
    print(f"   信息提取: {'✅ 通过' if info_ok else '❌ 失败'}")
    print(f"   格式转换: {'✅ 通过' if conversion_ok else '❌ 失败'}")
    print(f"   音频裁剪: {'✅ 通过' if trimming_ok else '❌ 失败'}")
    
    success_count = sum([basic_ok, info_ok, conversion_ok, trimming_ok])
    total_count = 4
    
    print(f"\n🎯 总体成功率: {success_count}/{total_count} ({success_count/total_count*100:.1f}%)")
    
    if success_count == total_count:
        print("🎉 所有测试通过！FFmpeg Python 功能正常")
    else:
        print("⚠️ 部分测试失败，请检查 FFmpeg 安装和配置")


if __name__ == "__main__":
    main()




