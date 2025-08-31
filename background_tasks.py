#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
后台任务管理器
解决 Flask 应用上下文问题
"""

import threading
import queue
import time
from functools import wraps
from typing import Callable, Any, Dict


class BackgroundTaskManager:
    """后台任务管理器"""
    
    def __init__(self, app):
        self.app = app
        self.task_queue = queue.Queue()
        self.workers = []
        self.running = False
        self.max_workers = 3
        
    def start(self):
        """启动后台任务管理器"""
        if self.running:
            return
            
        self.running = True
        
        # 启动工作线程
        for i in range(self.max_workers):
            worker = threading.Thread(target=self._worker_loop, name=f"Worker-{i}")
            worker.daemon = True
            worker.start()
            self.workers.append(worker)
            
        print(f"✅ 后台任务管理器已启动，{self.max_workers} 个工作线程")
    
    def stop(self):
        """停止后台任务管理器"""
        self.running = False
        
        # 等待所有任务完成
        self.task_queue.join()
        
        # 等待工作线程结束
        for worker in self.workers:
            worker.join(timeout=5)
            
        print("🛑 后台任务管理器已停止")
    
    def _worker_loop(self):
        """工作线程主循环"""
        while self.running:
            try:
                # 从队列获取任务
                task = self.task_queue.get(timeout=1)
                if task is None:
                    break
                    
                try:
                    # 执行任务
                    self._execute_task(task)
                except Exception as e:
                    print(f"❌ 任务执行失败: {e}")
                    import traceback
                    traceback.print_exc()
                finally:
                    # 标记任务完成
                    self.task_queue.task_done()
                    
            except queue.Empty:
                continue
            except Exception as e:
                print(f"❌ 工作线程异常: {e}")
                break
    
    def _execute_task(self, task):
        """执行任务"""
        func, args, kwargs = task
        
        # 在应用上下文中执行任务
        with self.app.app_context():
            try:
                result = func(*args, **kwargs)
                print(f"✅ 任务执行成功: {func.__name__}")
                return result
            except Exception as e:
                print(f"❌ 任务执行失败: {func.__name__} - {e}")
                raise
    
    def submit_task(self, func: Callable, *args, **kwargs):
        """提交后台任务"""
        if not self.running:
            self.start()
            
        task = (func, args, kwargs)
        self.task_queue.put(task)
        print(f"📝 任务已提交: {func.__name__}")
    
    def wait_for_completion(self, timeout=None):
        """等待所有任务完成"""
        try:
            self.task_queue.join()
            print("✅ 所有后台任务已完成")
        except Exception as e:
            print(f"⚠️ 等待任务完成时出错: {e}")


def with_app_context(app):
    """装饰器：确保函数在应用上下文中执行"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            with app.app_context():
                return func(*args, **kwargs)
        return wrapper
    return decorator


# 全局任务管理器实例
task_manager = None

def init_task_manager(app):
    """初始化任务管理器"""
    global task_manager
    task_manager = BackgroundTaskManager(app)
    task_manager.start()
    return task_manager

def get_task_manager():
    """获取任务管理器实例"""
    return task_manager

def submit_background_task(func, *args, **kwargs):
    """提交后台任务"""
    if task_manager:
        task_manager.submit_task(func, *args, **kwargs)
    else:
        print("⚠️ 任务管理器未初始化，无法提交任务")


# 示例任务函数
@with_app_context
def example_background_task(data):
    """示例后台任务"""
    print(f"🎵 执行后台任务: {data}")
    time.sleep(2)  # 模拟耗时操作
    print(f"✅ 后台任务完成: {data}")
    return f"任务结果: {data}"


if __name__ == "__main__":
    # 测试代码
    from flask import Flask
    
    app = Flask(__name__)
    
    # 初始化任务管理器
    init_task_manager(app)
    
    # 提交测试任务
    submit_background_task(example_background_task, "测试数据")
    
    # 等待任务完成
    time.sleep(5)
    
    # 停止任务管理器
    task_manager.stop()
