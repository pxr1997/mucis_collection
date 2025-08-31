#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask音乐播放器测试脚本
"""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

class TestMusicPlayer(unittest.TestCase):
    """音乐播放器测试类"""
    
    def setUp(self):
        """测试前准备"""
        # 创建临时数据库
        self.db_fd, self.db_path = tempfile.mkstemp()
        
        # 导入应用
        os.environ['FLASK_ENV'] = 'testing'
        from app import app, db
        
        app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{self.db_path}'
        app.config['TESTING'] = True
        
        self.app = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()
        
        # 创建数据库表
        db.create_all()
    
    def tearDown(self):
        """测试后清理"""
        self.app_context.pop()
        os.close(self.db_fd)
        os.unlink(self.db_path)
    
    def test_home_page(self):
        """测试首页"""
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('音乐播放器', response.data.decode('utf-8'))
    
    def test_register_page(self):
        """测试注册页面"""
        response = self.app.get('/register')
        self.assertEqual(response.status_code, 200)
        self.assertIn('用户注册', response.data.decode('utf-8'))
    
    def test_login_page(self):
        """测试登录页面"""
        response = self.app.get('/login')
        self.assertEqual(response.status_code, 200)
        self.assertIn('用户登录', response.data.decode('utf-8'))
    
    def test_dashboard_redirect(self):
        """测试未登录访问仪表板会重定向"""
        response = self.app.get('/dashboard', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        # 应该重定向到登录页面
        self.assertIn('用户登录', response.data.decode('utf-8'))

def main():
    """主函数"""
    print("🧪 开始测试Flask音乐播放器...")
    
    # 运行测试
    unittest.main(verbosity=2, exit=False)
    
    print("\n✅ 测试完成！")
    print("如果所有测试都通过，说明应用基本功能正常。")

if __name__ == '__main__':
    main()
