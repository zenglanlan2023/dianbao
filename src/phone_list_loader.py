#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
电话列表加载器模块
Phone List Loader Module

负责从文本文件读取和验证电话号码列表
Responsible for reading and validating phone number lists from text files
"""

import os
from typing import List, Optional
import re


class PhoneListLoader:
    """
    电话列表加载器类
    Phone List Loader Class
    
    从txt文件中读取电话号码列表，并提供验证功能
    Reads phone number lists from txt files and provides validation
    """
    
    def __init__(self):
        """初始化加载器 / Initialize loader"""
        self._phone_list: List[str] = []
    
    @staticmethod
    def validate_phone_number(phone: str) -> bool:
        """
        验证电话号码格式
        Validate phone number format
        
        接受以下格式 / Accepts the following formats:
        - 纯数字 / Pure digits: 1234567890
        - 带连字符 / With hyphens: 123-456-7890
        - 带空格 / With spaces: 123 456 7890
        - 带括号 / With parentheses: (123) 456-7890
        - 带加号 / With plus: +1234567890
        
        Args:
            phone: 待验证的电话号码字符串 / Phone number string to validate
            
        Returns:
            如果格式有效返回True，否则返回False / True if valid, False otherwise
        """
        if not phone or not isinstance(phone, str):
            return False
        
        # 移除空白字符 / Remove whitespace
        phone = phone.strip()
        
        # 空字符串无效 / Empty string is invalid
        if not phone:
            return False
        
        # 电话号码正则表达式模式 / Phone number regex pattern
        # 允许: 数字、空格、连字符、括号、加号
        # Allows: digits, spaces, hyphens, parentheses, plus sign
        pattern = r'^[\d\s\-\(\)\+]+$'
        
        if not re.match(pattern, phone):
            return False
        
        # 提取所有数字 / Extract all digits
        digits = re.sub(r'\D', '', phone)
        
        # 至少需要7位数字（最短的有效电话号码）
        # At least 7 digits required (shortest valid phone number)
        if len(digits) < 7:
            return False
        
        # 最多20位数字（考虑国际号码）
        # Maximum 20 digits (considering international numbers)
        if len(digits) > 20:
            return False
        
        return True
    
    def load_from_file(self, file_path: str) -> List[str]:
        """
        从文件加载电话号码列表
        Load phone number list from file
        
        读取txt文件，每行一个电话号码，自动过滤空行和无效号码
        Reads txt file with one phone number per line, filters empty lines and invalid numbers
        
        Args:
            file_path: 文件路径 / File path
            
        Returns:
            有效电话号码列表 / List of valid phone numbers
            
        Raises:
            FileNotFoundError: 文件不存在 / File does not exist
            PermissionError: 没有读取权限 / No read permission
            IOError: 其他IO错误 / Other IO errors
        """
        # 检查文件是否存在 / Check if file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在 / File not found: {file_path}")
        
        # 检查是否是文件 / Check if it's a file
        if not os.path.isfile(file_path):
            raise IOError(f"路径不是文件 / Path is not a file: {file_path}")
        
        # 尝试读取文件 / Try to read file
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except PermissionError:
            raise PermissionError(f"没有读取权限 / No read permission: {file_path}")
        except UnicodeDecodeError:
            # 如果UTF-8失败，尝试其他编码 / If UTF-8 fails, try other encodings
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    lines = f.readlines()
            except Exception as e:
                raise IOError(f"文件编码错误 / File encoding error: {e}")
        except Exception as e:
            raise IOError(f"读取文件失败 / Failed to read file: {e}")
        
        # 解析电话号码 / Parse phone numbers
        phone_list = []
        for line_num, line in enumerate(lines, start=1):
            # 移除首尾空白 / Strip whitespace
            phone = line.strip()
            
            # 跳过空行 / Skip empty lines
            if not phone:
                continue
            
            # 验证电话号码 / Validate phone number
            if self.validate_phone_number(phone):
                phone_list.append(phone)
            else:
                # 记录无效号码（可选：可以添加日志）
                # Log invalid number (optional: can add logging)
                print(f"警告: 第{line_num}行包含无效电话号码，已跳过: {phone}")
                print(f"Warning: Line {line_num} contains invalid phone number, skipped: {phone}")
        
        # 保存到实例变量 / Save to instance variable
        self._phone_list = phone_list
        
        return phone_list
    
    @property
    def phone_list(self) -> List[str]:
        """
        获取当前加载的电话号码列表
        Get currently loaded phone number list
        
        Returns:
            电话号码列表 / Phone number list
        """
        return self._phone_list.copy()
    
    def clear(self):
        """
        清空电话号码列表
        Clear phone number list
        """
        self._phone_list = []
