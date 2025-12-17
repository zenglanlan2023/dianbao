#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自动化执行器模块
Automation Executor Module

负责执行具体的鼠标和键盘操作
Responsible for executing specific mouse and keyboard operations
"""

import time
from typing import Optional
import pydirectinput
import pyscreeze


class AutomationExecutor:
    """
    自动化执行器类
    Automation Executor Class
    
    执行鼠标点击、键盘输入等自动化操作，支持操作延迟配置
    Executes mouse clicks, keyboard input and other automation operations with configurable delays
    """
    
    def __init__(self, operation_delay: float = 0.5, input_delay: float = 0.1):
        """
        初始化自动化执行器
        Initialize automation executor
        
        Args:
            operation_delay: 操作后的延迟时间（秒），用于等待界面响应
                           Delay after operations (seconds) to wait for UI response
            input_delay: 输入字符间的延迟时间（秒），模拟真实输入速度
                        Delay between input characters (seconds) to simulate real typing speed
        
        Raises:
            ValueError: 如果延迟时间为负数 / If delay times are negative
        """
        if operation_delay < 0:
            raise ValueError(f"操作延迟不能为负数 / Operation delay cannot be negative: {operation_delay}")
        if input_delay < 0:
            raise ValueError(f"输入延迟不能为负数 / Input delay cannot be negative: {input_delay}")
        
        self.operation_delay = operation_delay
        self.input_delay = input_delay
        
        # 设置pydirectinput的安全特性 / Set pydirectinput safety features
        # 失败安全：移动鼠标到屏幕角落可以中断操作
        # Fail-safe: moving mouse to screen corner can interrupt operations
        pydirectinput.FAILSAFE = True
        
        # 设置默认暂停时间（每次pydirectinput调用后的延迟）
        # Set default pause time (delay after each pydirectinput call)
        pydirectinput.PAUSE = 0.1
    
    def click_at(self, x: int, y: int, delay: Optional[float] = None):
        """
        在指定坐标执行鼠标点击
        Execute mouse click at specified coordinates
        
        Args:
            x: 屏幕X坐标 / Screen X coordinate
            y: 屏幕Y坐标 / Screen Y coordinate
            delay: 可选的自定义延迟时间，如果不提供则使用默认operation_delay
                  Optional custom delay time, uses default operation_delay if not provided
        
        Raises:
            ValueError: 如果坐标超出屏幕范围 / If coordinates are out of screen bounds
        """
        # 获取屏幕尺寸 / Get screen size
        screen_width, screen_height = pydirectinput.size()
        
        # 验证坐标范围 / Validate coordinate range
        if not (0 <= x < screen_width):
            raise ValueError(f"X坐标超出屏幕范围 / X coordinate out of screen bounds: {x} (screen width: {screen_width})")
        if not (0 <= y < screen_height):
            raise ValueError(f"Y坐标超出屏幕范围 / Y coordinate out of screen bounds: {y} (screen height: {screen_height})")
        
        try:
            # 移动鼠标到目标位置 / Move mouse to target position
            pydirectinput.moveTo(x, y, duration=0.2)
            
            # 执行点击 / Perform click
            pydirectinput.click(x, y)
            
            # 等待操作完成 / Wait for operation to complete
            wait_time = delay if delay is not None else self.operation_delay
            if wait_time > 0:
                time.sleep(wait_time)
                
        except pydirectinput.FailSafeException:
            # 用户触发了失败安全机制 / User triggered fail-safe mechanism
            raise pydirectinput.FailSafeException("操作被用户中断（鼠标移至屏幕角落） / Operation interrupted by user (mouse moved to screen corner)")
        except Exception as e:
            raise RuntimeError(f"点击操作失败 / Click operation failed: {e}")
    
    def input_text(self, text: str, delay: Optional[float] = None):
        """
        执行键盘文本输入
        Execute keyboard text input
        
        对于纯数字使用直接按键输入，其他文本使用剪贴板粘贴
        For pure numbers use direct key press, for other text use clipboard paste
        
        Args:
            text: 要输入的文本 / Text to input
            delay: 可选的自定义延迟（暂不使用，保留接口兼容性）
                  Optional custom delay (not used, kept for interface compatibility)
        
        Raises:
            ValueError: 如果文本为空 / If text is empty
        """
        if not text:
            raise ValueError("输入文本不能为空 / Input text cannot be empty")
        
        try:
            # 检查是否为纯数字（包括+号）
            # Check if it's pure numbers (including + sign)
            if text.replace('+', '').isdigit():
                # 方法1：对于纯数字，使用直接按键输入（更可靠）
                # Method 1: For pure numbers, use direct key press (more reliable)
                for char in text:
                    if char == '+':
                        # 输入加号需要按shift+等号键
                        # To input plus sign, need to press shift+equals
                        pydirectinput.keyDown('shift')
                        time.sleep(0.02)
                        pydirectinput.press('=')
                        time.sleep(0.02)
                        pydirectinput.keyUp('shift')
                    else:
                        # 直接按数字键
                        # Directly press number key
                        pydirectinput.press(char)
                    
                    # 字符间延迟
                    # Delay between characters
                    time.sleep(self.input_delay)
            else:
                # 方法2：对于其他文本（中文、符号等），使用剪贴板粘贴
                # Method 2: For other text (Chinese, symbols, etc.), use clipboard paste
                import pyperclip
                
                # 将文本复制到剪贴板
                # Copy text to clipboard
                pyperclip.copy(text)
                
                # 短暂延迟确保剪贴板更新
                # Short delay to ensure clipboard is updated
                time.sleep(0.05)
                
                # 使用Ctrl+V粘贴
                # Use Ctrl+V to paste
                pydirectinput.keyDown('ctrl')
                time.sleep(0.05)
                pydirectinput.press('v')
                time.sleep(0.05)
                pydirectinput.keyUp('ctrl')
            
            # 等待输入完成 / Wait for input to complete
            if self.operation_delay > 0:
                time.sleep(self.operation_delay)
                
        except pydirectinput.FailSafeException:
            raise pydirectinput.FailSafeException("操作被用户中断（鼠标移至屏幕角落） / Operation interrupted by user (mouse moved to screen corner)")
        except Exception as e:
            raise RuntimeError(f"文本输入失败 / Text input failed: {e}")
    
    def press_key(self, key: str, delay: Optional[float] = None):
        """
        按下指定按键
        Press specified key
        
        Args:
            key: 按键名称（如'enter', 'esc', 'backspace'等）
                Key name (e.g. 'enter', 'esc', 'backspace', etc.)
            delay: 可选的自定义延迟时间，如果不提供则使用较短的默认延迟
                  Optional custom delay time, uses shorter default delay if not provided
        
        执行按键操作
        Executes key press operation
        """
        try:
            # 按下指定按键 / Press specified key
            pydirectinput.press(key)
            
            # 对于按键操作使用较短的延迟（0.05秒），除非明确指定
            # Use shorter delay (0.05s) for key operations unless explicitly specified
            wait_time = delay if delay is not None else 0.05
            if wait_time > 0:
                time.sleep(wait_time)
                
        except pydirectinput.FailSafeException:
            raise pydirectinput.FailSafeException("操作被用户中断（鼠标移至屏幕角落） / Operation interrupted by user (mouse moved to screen corner)")
        except Exception as e:
            raise RuntimeError(f"按键操作失败 / Key press operation failed: {e}")
    
    def press_enter(self):
        """
        按下回车键
        Press Enter key
        
        执行回车键操作，常用于提交表单或确认输入
        Executes Enter key press, commonly used for form submission or input confirmation
        """
        self.press_key('enter')
    
    def delete_by_selection(self, count: int = 1, delay: Optional[float] = None):
        """
        通过选择文本的方式删除字符（更可靠的方法）
        Delete characters by selecting text (more reliable method)
        
        使用 Shift+Left 选择字符，然后按 Backspace 删除
        Uses Shift+Left to select characters, then Backspace to delete
        
        Args:
            count: 要删除的字符数量 / Number of characters to delete
            delay: 每次操作后的延迟（秒）/ Delay after each operation (seconds)
        
        Raises:
            ValueError: 如果count小于0 / If count is less than 0
        """
        if count < 0:
            raise ValueError(f"删除字符数量不能为负数 / Character count cannot be negative: {count}")
        
        if count == 0:
            return
        
        try:
            char_delay = delay if delay is not None else 0.1
            
            # 使用 Shift+Left 选择指定数量的字符
            # Use Shift+Left to select specified number of characters
            for i in range(count):
                pydirectinput.keyDown('shift')
                time.sleep(0.02)
                pydirectinput.press('left')
                time.sleep(0.02)
                pydirectinput.keyUp('shift')
                time.sleep(0.05)  # 短暂延迟确保选择生效
            
            # 短暂延迟确保选择完成
            # Short delay to ensure selection is complete
            time.sleep(0.1)
            
            # 按 Backspace 删除选中的文本
            # Press Backspace to delete selected text
            pydirectinput.press('backspace')
            
            # 等待删除完成
            # Wait for deletion to complete
            if char_delay > 0:
                time.sleep(char_delay)
                
        except pydirectinput.FailSafeException:
            raise pydirectinput.FailSafeException("操作被用户中断（鼠标移至屏幕角落） / Operation interrupted by user (mouse moved to screen corner)")
        except Exception as e:
            raise RuntimeError(f"删除字符失败 / Character deletion failed: {e}")
    
    def clear_input_field(self, delay: Optional[float] = None):
        """
        清空输入框（使用全选+删除的方式）
        Clear input field (using select all + delete method)
        
        使用 Ctrl+A 全选，然后按 Delete 或 Backspace 清空
        Uses Ctrl+A to select all, then Delete or Backspace to clear
        
        Args:
            delay: 操作后的延迟（秒）/ Delay after operation (seconds)
        """
        try:
            char_delay = delay if delay is not None else 0.2
            
            # 方法1: Ctrl+A 全选
            # Method 1: Ctrl+A to select all
            pydirectinput.keyDown('ctrl')
            time.sleep(0.05)
            pydirectinput.press('a')
            time.sleep(0.05)
            pydirectinput.keyUp('ctrl')
            time.sleep(0.1)
            
            # 按 Delete 删除
            # Press Delete to remove
            pydirectinput.press('delete')
            time.sleep(0.1)
            
            # 如果 Delete 不起作用，尝试 Backspace
            # If Delete doesn't work, try Backspace
            pydirectinput.press('backspace')
            
            # 等待删除完成
            # Wait for deletion to complete
            if char_delay > 0:
                time.sleep(char_delay)
                
        except pydirectinput.FailSafeException:
            raise pydirectinput.FailSafeException("操作被用户中断（鼠标移至屏幕角落） / Operation interrupted by user (mouse moved to screen corner)")
        except Exception as e:
            raise RuntimeError(f"清空输入框失败 / Clear input field failed: {e}")
    
    def triple_click_and_delete(self, x: int, y: int, delay: Optional[float] = None):
        """
        三击选中输入框内容并删除
        Triple click to select input field content and delete
        
        在指定位置三击鼠标选中所有文本，然后删除
        Triple click at specified position to select all text, then delete
        
        Args:
            x: 点击的X坐标 / X coordinate to click
            y: 点击的Y坐标 / Y coordinate to click
            delay: 操作后的延迟（秒）/ Delay after operation (seconds)
        """
        try:
            char_delay = delay if delay is not None else 0.2
            
            # 移动到指定位置
            # Move to specified position
            pydirectinput.moveTo(x, y, duration=0.2)
            time.sleep(0.1)
            
            # 三击选中所有文本
            # Triple click to select all text
            pydirectinput.click(x, y, clicks=3, interval=0.1)
            time.sleep(0.2)
            
            # 尝试多种删除方式
            # Try multiple deletion methods
            pydirectinput.press('delete')
            time.sleep(0.05)
            pydirectinput.press('backspace')
            
            # 等待删除完成
            # Wait for deletion to complete
            if char_delay > 0:
                time.sleep(char_delay)
                
        except pydirectinput.FailSafeException:
            raise pydirectinput.FailSafeException("操作被用户中断（鼠标移至屏幕角落） / Operation interrupted by user (mouse moved to screen corner)")
        except Exception as e:
            raise RuntimeError(f"三击删除失败 / Triple click delete failed: {e}")
    
    def select_all_and_replace(self, x: int, y: int, new_text: str, delay: Optional[float] = None):
        """
        选中所有文本并替换为新内容（适用于移动应用/特殊输入框）
        Select all text and replace with new content (for mobile apps/special input fields)
        
        三击选中所有文本，然后直接输入新内容替换（不需要删除键）
        Triple click to select all text, then directly input new content to replace (no delete key needed)
        
        Args:
            x: 点击的X坐标 / X coordinate to click
            y: 点击的Y坐标 / Y coordinate to click
            new_text: 要替换的新文本 / New text to replace with
            delay: 操作后的延迟（秒）/ Delay after operation (seconds)
        """
        try:
            char_delay = delay if delay is not None else 0.3
            
            # 移动到指定位置
            # Move to specified position
            pydirectinput.moveTo(x, y, duration=0.2)
            time.sleep(0.1)
            
            # 三击选中所有文本
            # Triple click to select all text
            pydirectinput.click(x, y, clicks=3, interval=0.1)
            time.sleep(0.3)  # 等待选中完成
            
            # 直接输入新文本（会自动替换选中的内容）
            # Directly input new text (will automatically replace selected content)
            self.input_text(new_text, delay=char_delay)
            
        except pydirectinput.FailSafeException:
            raise pydirectinput.FailSafeException("操作被用户中断（鼠标移至屏幕角落） / Operation interrupted by user (mouse moved to screen corner)")
        except Exception as e:
            raise RuntimeError(f"选中并替换失败 / Select and replace failed: {e}")
    
    def click_virtual_keyboard_delete(self, delete_button_x: int, delete_button_y: int, count: int = 1, delay: Optional[float] = None):
        """
        点击虚拟键盘上的删除按钮（适用于手机模拟器）
        Click delete button on virtual keyboard (for mobile emulators)
        
        通过鼠标点击虚拟键盘上的删除按钮来删除字符
        Delete characters by clicking the delete button on virtual keyboard
        
        Args:
            delete_button_x: 删除按钮的X坐标 / X coordinate of delete button
            delete_button_y: 删除按钮的Y坐标 / Y coordinate of delete button
            count: 要删除的字符数量（点击次数）/ Number of characters to delete (click count)
            delay: 每次点击后的延迟（秒）/ Delay after each click (seconds)
        """
        try:
            char_delay = delay if delay is not None else 0.1
            
            for i in range(count):
                # 点击删除按钮
                # Click delete button
                pydirectinput.click(delete_button_x, delete_button_y)
                
                # 等待删除生效
                # Wait for deletion to take effect
                if char_delay > 0:
                    time.sleep(char_delay)
                    
        except pydirectinput.FailSafeException:
            raise pydirectinput.FailSafeException("操作被用户中断（鼠标移至屏幕角落） / Operation interrupted by user (mouse moved to screen corner)")
        except Exception as e:
            raise RuntimeError(f"点击虚拟键盘删除按钮失败 / Click virtual keyboard delete button failed: {e}")
    
    def delete_characters(self, count: int = 5, delay: Optional[float] = None):
        """
        删除指定数量的字符（使用两种冗余方法）
        Delete specified number of characters (using two redundant methods)
        
        使用两种方法确保删除操作成功：
        Uses two methods to ensure deletion succeeds:
        1. 方法1：按Backspace键删除 / Method 1: Press Backspace key
        2. 方法2：全选后删除（作为备份）/ Method 2: Select all and delete (as backup)
        
        Args:
            count: 要删除的字符数量 / Number of characters to delete
            delay: 每次删除后的延迟（秒）/ Delay after each deletion (seconds)
        
        Raises:
            ValueError: 如果count小于0 / If count is less than 0
        """
        if count < 0:
            raise ValueError(f"删除字符数量不能为负数 / Character count cannot be negative: {count}")
        
        if count == 0:
            return
        
        try:
            char_delay = delay if delay is not None else 0.1
            
            # 方法1：逐个按Backspace键删除
            # Method 1: Delete by pressing Backspace key one by one
            for i in range(count):
                # 尝试使用backspace键
                # Try using backspace key
                try:
                    pydirectinput.press('backspace')
                    if char_delay > 0:
                        time.sleep(char_delay)
                except Exception as e:
                    # 如果backspace失败，尝试使用delete键
                    # If backspace fails, try delete key
                    try:
                        # 先按左箭头移动光标到字符前面
                        # First press left arrow to move cursor before character
                        pydirectinput.press('left')
                        time.sleep(0.05)
                        # 然后按delete键删除
                        # Then press delete key
                        pydirectinput.press('delete')
                        if char_delay > 0:
                            time.sleep(char_delay)
                    except Exception as e2:
                        # 如果两种方法都失败，记录但继续
                        # If both methods fail, log but continue
                        print(f"警告: 删除第{i+1}个字符失败 / Warning: Failed to delete character {i+1}: {e2}")
            
            # 方法2（冗余）：使用Ctrl+A全选后删除（作为备份确认）
            # Method 2 (Redundant): Select all with Ctrl+A and delete (as backup confirmation)
            # 这个方法会在前面的删除可能不完全时起作用
            # This method works when previous deletion might be incomplete
            
            # 短暂延迟
            # Short delay
            time.sleep(0.1)
            
            # 尝试全选并删除（如果输入框中还有内容）
            # Try to select all and delete (if there's still content in input field)
            try:
                # 全选
                # Select all
                pydirectinput.keyDown('ctrl')
                time.sleep(0.02)
                pydirectinput.press('a')
                time.sleep(0.02)
                pydirectinput.keyUp('ctrl')
                time.sleep(0.05)
                
                # 删除选中内容
                # Delete selected content
                pydirectinput.press('backspace')
                time.sleep(0.1)
            except Exception as e:
                # 全选删除失败不影响主流程，因为方法1可能已经成功
                # Select-all-delete failure doesn't affect main flow, as method 1 might have succeeded
                pass
            
            # 等待操作完成 / Wait for operation to complete
            if self.operation_delay > 0:
                time.sleep(self.operation_delay)
                
        except pydirectinput.FailSafeException:
            raise pydirectinput.FailSafeException("操作被用户中断（鼠标移至屏幕角落） / Operation interrupted by user (mouse moved to screen corner)")
        except Exception as e:
            raise RuntimeError(f"删除字符失败 / Character deletion failed: {e}")
    
    def update_delays(self, operation_delay: Optional[float] = None, input_delay: Optional[float] = None):
        """
        更新延迟配置
        Update delay configuration
        
        Args:
            operation_delay: 新的操作延迟时间（秒） / New operation delay time (seconds)
            input_delay: 新的输入延迟时间（秒） / New input delay time (seconds)
        
        Raises:
            ValueError: 如果延迟时间为负数 / If delay times are negative
        """
        if operation_delay is not None:
            if operation_delay < 0:
                raise ValueError(f"操作延迟不能为负数 / Operation delay cannot be negative: {operation_delay}")
            self.operation_delay = operation_delay
        
        if input_delay is not None:
            if input_delay < 0:
                raise ValueError(f"输入延迟不能为负数 / Input delay cannot be negative: {input_delay}")
            self.input_delay = input_delay
