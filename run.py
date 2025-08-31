#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask音乐播放器启动脚本
"""

import os
import sys

def main():
    """主函数"""
    print("🎵 Flask音乐播放器启动中...")
    
    # 检查依赖
    try:
        import flask
        import flask_sqlalchemy
        import flask_login
        import requests
        import bs4
        print("✅ 所有依赖已安装")
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请运行: pip install -r requirements.txt")
        return
    
    # 启动应用
    try:
        from app import app, init_db
        print("🚀 应用启动成功！")
        
        # 确保数据库已初始化
        print("🗄️ 检查数据库状态...")
        init_db()
        
        print("📱 请在浏览器中访问: http://localhost:5000")
        print("⏹️  按 Ctrl+C 停止应用")
        
        app.run(debug=True, host='0.0.0.0', port=5000)
        
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        return

if __name__ == '__main__':
    main()
