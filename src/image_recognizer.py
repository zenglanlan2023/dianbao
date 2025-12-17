#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图像识别器模块
Image Recognizer Module

负责在屏幕上查找目标图像并返回位置坐标
Responsible for finding target images on screen and returning position coordinates
"""

import os
import time
from typing import Optional, Tuple, Dict
import pyscreeze


class ImageRecognizer:
    """
    图像识别器类
    Image Recognizer Class
    
    使用pyautogui在屏幕上查找目标图像，支持重试机制和超时处理
    Uses pyautogui to find target images on screen with retry mechanism and timeout handling
    """
    
    def __init__(self, image_paths: Dict[str, str], confidence: float = 0.8):
        """
        初始化图像识别器
        Initialize image recognizer
        
        Args:
            image_paths: 图像路径字典，键为图像标识符（如'image1'），值为文件路径
                        Dictionary of image paths, key is identifier (e.g. 'image1'), value is file path
            confidence: 图像匹配置信度阈值 (0.0-1.0) / Image matching confidence threshold (0.0-1.0)
        
        Raises:
            FileNotFoundError: 如果任何图像文件不存在 / If any image file does not exist
            ValueError: 如果置信度不在有效范围内 / If confidence is not in valid range
        """
        # 验证置信度范围 / Validate confidence range
        if not 0.0 <= confidence <= 1.0:
            raise ValueError(f"置信度必须在0.0到1.0之间 / Confidence must be between 0.0 and 1.0: {confidence}")
        
        self.confidence = confidence
        self.image_paths = {}
        
        # 验证所有图像文件存在 / Validate all image files exist
        for key, path in image_paths.items():
            if not os.path.exists(path):
                raise FileNotFoundError(f"图像文件不存在 / Image file not found: {path}")
            if not os.path.isfile(path):
                raise FileNotFoundError(f"路径不是文件 / Path is not a file: {path}")
            self.image_paths[key] = path
    
    def find_image(self, image_key: str, confidence: Optional[float] = None) -> Optional[Tuple[int, int]]:
        """
        在屏幕上查找指定图像
        Find specified image on screen
        
        Args:
            image_key: 图像标识符（必须在初始化时提供的image_paths中）
                      Image identifier (must be in image_paths provided during initialization)
            confidence: 可选的置信度阈值，如果不提供则使用初始化时的值
                       Optional confidence threshold, uses initialization value if not provided
        
        Returns:
            如果找到图像，返回图像中心坐标 (x, y)；否则返回 None
            If image found, returns center coordinates (x, y); otherwise returns None
        """
        # 检查图像键是否存在 / Check if image key exists
        if image_key not in self.image_paths:
            raise KeyError(f"未知的图像标识符 / Unknown image identifier: {image_key}")
        
        # 使用提供的置信度或默认值 / Use provided confidence or default
        conf = confidence if confidence is not None else self.confidence
        
        # 获取图像路径 / Get image path
        image_path = self.image_paths[image_key]
        
        try:
            # 在屏幕上查找图像 / Locate image on screen
            location = pyscreeze.locateOnScreen(image_path, confidence=conf)
            
            if location is not None:
                # 返回图像中心坐标 / Return center coordinates
                center_x = location.left + location.width // 2
                center_y = location.top + location.height // 2
                return (int(center_x), int(center_y))
            else:
                return None
                
        except pyscreeze.ImageNotFoundException:
            # 图像未找到 / Image not found
            return None
        except Exception as e:
            # 其他错误（如屏幕截图失败） / Other errors (e.g. screenshot failure)
            print(f"图像识别错误 / Image recognition error: {e}")
            return None
    
    def wait_for_image(
        self, 
        image_key: str, 
        timeout: int = 10, 
        retry_interval: float = 0.5,
        confidence: Optional[float] = None
    ) -> Optional[Tuple[int, int]]:
        """
        等待图像出现在屏幕上，支持重试机制
        Wait for image to appear on screen with retry mechanism
        
        Args:
            image_key: 图像标识符 / Image identifier
            timeout: 超时时间（秒） / Timeout in seconds
            retry_interval: 重试间隔（秒） / Retry interval in seconds
            confidence: 可选的置信度阈值 / Optional confidence threshold
        
        Returns:
            如果在超时前找到图像，返回图像中心坐标 (x, y)；否则返回 None
            If image found before timeout, returns center coordinates (x, y); otherwise returns None
        """
        # 验证参数 / Validate parameters
        if timeout <= 0:
            raise ValueError(f"超时时间必须大于0 / Timeout must be greater than 0: {timeout}")
        if retry_interval <= 0:
            raise ValueError(f"重试间隔必须大于0 / Retry interval must be greater than 0: {retry_interval}")
        
        # 记录开始时间 / Record start time
        start_time = time.time()
        retry_count = 0
        
        while True:
            # 尝试查找图像 / Try to find image
            location = self.find_image(image_key, confidence)
            
            if location is not None:
                # 找到图像 / Image found
                return location
            
            # 检查是否超时 / Check if timeout
            elapsed_time = time.time() - start_time
            if elapsed_time >= timeout:
                # 超时 / Timeout
                return None
            
            # 等待后重试 / Wait before retry
            retry_count += 1
            time.sleep(retry_interval)
    
    def get_image_path(self, image_key: str) -> str:
        """
        获取图像文件路径
        Get image file path
        
        Args:
            image_key: 图像标识符 / Image identifier
        
        Returns:
            图像文件路径 / Image file path
        
        Raises:
            KeyError: 如果图像标识符不存在 / If image identifier does not exist
        """
        if image_key not in self.image_paths:
            raise KeyError(f"未知的图像标识符 / Unknown image identifier: {image_key}")
        return self.image_paths[image_key]
    
    def update_confidence(self, confidence: float):
        """
        更新默认置信度阈值
        Update default confidence threshold
        
        Args:
            confidence: 新的置信度阈值 (0.0-1.0) / New confidence threshold (0.0-1.0)
        
        Raises:
            ValueError: 如果置信度不在有效范围内 / If confidence is not in valid range
        """
        if not 0.0 <= confidence <= 1.0:
            raise ValueError(f"置信度必须在0.0到1.0之间 / Confidence must be between 0.0 and 1.0: {confidence}")
        self.confidence = confidence
