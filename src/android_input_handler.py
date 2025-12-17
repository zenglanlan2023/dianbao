#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Android 输入处理器 - 专门处理 Android 模拟器输入
Android Input Handler - Specialized for Android emulator input
"""

import time
import pydirectinput
import pyperclip
from typing import Optional


class AndroidInputHandler:
    """
    Android 输入处理器
    专门用于处理 Android 模拟器的输入和删除操作
    """
    
    def __init__(self, delete_button_pos: tuple = None):
        """
        初始化 Android 输入处理器
        
        Args:
            delete_button_pos: 虚拟键盘删除按钮的坐标 (x, y)
                             如果不提供，需要后续设置
        """
        self.delete_button_pos = delete_button_pos
        
        # 设置 pydirectinput
        pydirectinput.FAILSAFE = True
        pydirectinput.PAUSE = 0.1
    
    def set_delete_button_position(self, x: int, y: int):
        """
        设置虚拟键盘删除按钮的位置
        
        Args:
            x: 删除按钮的X坐标
            y: 删除按钮的Y坐标
        """
        self.delete_button_pos = (x, y)
        print(f"✓ 已设置删除按钮位置: ({x}, {y})")
    
    def input_text(self, text: str, delay: float = 0.3):
        """
        输入文本（纯数字用直接按键，其他用剪贴板粘贴）
        
        Args:
            text: 要输入的文本
            delay: 输入后的延迟时间
        """
        try:
            # 检查是否为纯数字（包括+号）
            if text.replace('+', '').isdigit():
                # 对于纯数字，使用直接按键输入（更可靠）
                for char in text:
                    if char == '+':
                        # 输入加号需要按shift+等号键
                        pydirectinput.keyDown('shift')
                        time.sleep(0.02)
                        pydirectinput.press('=')
                        time.sleep(0.02)
                        pydirectinput.keyUp('shift')
                    else:
                        # 直接按数字键
                        pydirectinput.press(char)
                    
                    # 字符间延迟
                    time.sleep(0.1)
            else:
                # 对于其他文本，使用剪贴板粘贴
                pyperclip.copy(text)
                time.sleep(0.05)
                
                # 使用 PyDirectInput 按 Ctrl+V
                pydirectinput.keyDown('ctrl')
                time.sleep(0.05)
                pydirectinput.press('v')
                time.sleep(0.05)
                pydirectinput.keyUp('ctrl')
            
            if delay > 0:
                time.sleep(delay)
                
            return True
            
        except Exception as e:
            print(f"❌ 输入失败: {e}")
            return False
    
    def delete_by_backspace(self, count: int = 1, delay: float = 0.15):
        """
        使用 backspace 键删除字符
        
        Args:
            count: 要删除的字符数量
            delay: 每次按键后的延迟
        
        Returns:
            bool: 是否成功
        """
        try:
            for i in range(count):
                pydirectinput.press('backspace')
                
                if delay > 0:
                    time.sleep(delay)
            
            return True
            
        except Exception as e:
            print(f"❌ 删除失败: {e}")
            return False
    
    def clear_and_input(self, input_field_pos: tuple, new_text: str, delete_count: int = 20):
        """
        清空输入框并输入新文本
        
        通过点击输入框，然后使用 backspace 清空，最后输入新文本
        
        Args:
            input_field_pos: 输入框的坐标 (x, y)
            new_text: 要输入的新文本
            delete_count: backspace 按键次数（确保清空）
        
        Returns:
            bool: 是否成功
        """
        try:
            # 1. 点击输入框
            x, y = input_field_pos
            pydirectinput.click(x, y)
            time.sleep(0.3)
            
            # 2. 使用 backspace 清空
            self.delete_by_backspace(count=delete_count, delay=0.1)
            time.sleep(0.2)
            
            # 3. 输入新文本
            self.input_text(new_text)
            
            return True
            
        except Exception as e:
            print(f"❌ 清空并输入失败: {e}")
            return False
    
    def triple_click_and_replace(self, input_field_pos: tuple, new_text: str):
        """
        三击选中并替换文本（使用 PyDirectInput + Ctrl+V 粘贴）
        
        Args:
            input_field_pos: 输入框的坐标 (x, y)
            new_text: 要输入的新文本
        
        Returns:
            bool: 是否成功
        """
        try:
            # 1. 三击选中所有文本
            x, y = input_field_pos
            
            for _ in range(3):
                pydirectinput.click(x, y)
                time.sleep(0.1)
            
            time.sleep(0.3)
            
            # 2. 将新文本复制到剪贴板
            pyperclip.copy(new_text)
            time.sleep(0.05)
            
            # 3. 使用 PyDirectInput 按 Ctrl+V 粘贴
            pydirectinput.keyDown('ctrl')
            time.sleep(0.05)
            pydirectinput.press('v')
            time.sleep(0.05)
            pydirectinput.keyUp('ctrl')
            
            time.sleep(0.2)
            
            return True
            
        except Exception as e:
            print(f"❌ 三击替换失败: {e}")
            return False
