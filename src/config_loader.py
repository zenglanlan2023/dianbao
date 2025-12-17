#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置加载器模块
Configuration Loader Module

负责加载和验证配置文件
Responsible for loading and validating configuration files
"""

import json
import os
import copy
from typing import Dict, Any, Optional
from pathlib import Path


class ConfigLoader:
    """
    配置加载器类
    Configuration Loader Class
    
    加载配置文件并提供默认值和验证
    Loads configuration files with default values and validation
    """
    
    # 默认配置 / Default configuration
    DEFAULT_CONFIG = {
        "images": {
            "start_path": "images/start.png",
            "create_path": "images/create.png",
            "succ_path": "images/succ.png",
            "cancel_path": "images/cancel.png"
        },
        "recognition": {
            "confidence": 0.8,
            "max_retries": 3,
            "retry_interval": 1.0,
            "timeout": 10
        },
        "automation": {
            "operation_delay": 0.5,
            "input_delay": 0.1,
            "click_delay": 0.5
        },
        "click_offsets": {
            "sub_step_1": {
                "x": -124,
                "y": -487,
                "description": "输入电话序号的位置偏移 / Offset for phone index input"
            },
            "sub_step_2": {
                "x": -28,
                "y": -274,
                "description": "输入电话号码的位置偏移 / Offset for phone number input"
            },
            "sub_step_3": {
                "x": -126,
                "y": -193,
                "description": "第三个点击位置的偏移 / Offset for third click position"
            }
        },
        "failure_handling": {
            "max_consecutive_failures": 5,
            "skip_on_failure": True
        }
    }
    
    @staticmethod
    def load_config(config_path: str = "config/config.json") -> Dict[str, Any]:
        """
        加载配置文件
        Load configuration file
        
        如果配置文件不存在或加载失败，返回默认配置
        If config file does not exist or fails to load, returns default configuration
        
        Args:
            config_path: 配置文件路径 / Path to configuration file
        
        Returns:
            配置字典 / Configuration dictionary
        """
        # 尝试加载配置文件 / Try to load config file
        try:
            path = Path(config_path)
            
            if not path.exists():
                print(f"警告: 配置文件不存在，使用默认配置 / Warning: Config file not found, using defaults: {config_path}")
                return copy.deepcopy(ConfigLoader.DEFAULT_CONFIG)
            
            with open(path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # 验证配置 / Validate configuration
            validated_config = ConfigLoader.validate_config(config)
            
            print(f"✓ 配置加载成功 / Configuration loaded successfully: {config_path}")
            return validated_config
        
        except json.JSONDecodeError as e:
            print(f"错误: 配置文件格式错误，使用默认配置 / Error: Invalid config format, using defaults: {e}")
            return copy.deepcopy(ConfigLoader.DEFAULT_CONFIG)
        
        except Exception as e:
            print(f"错误: 加载配置文件失败，使用默认配置 / Error: Failed to load config, using defaults: {e}")
            return copy.deepcopy(ConfigLoader.DEFAULT_CONFIG)
    
    @staticmethod
    def validate_config(config: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证配置文件
        Validate configuration file
        
        检查配置项的有效性，对于缺失或无效的配置项使用默认值
        Checks validity of configuration items, uses default values for missing or invalid items
        
        Args:
            config: 待验证的配置字典 / Configuration dictionary to validate
        
        Returns:
            验证后的配置字典 / Validated configuration dictionary
        """
        # 从默认配置开始 / Start with default config
        validated = copy.deepcopy(ConfigLoader.DEFAULT_CONFIG)
        
        # 验证图像配置 / Validate image configuration
        if "images" in config and isinstance(config["images"], dict):
            images = config["images"]
            
            # 验证图像路径 / Validate image paths
            for key in ["start_path", "create_path", "succ_path", "cancel_path"]:
                if key in images and isinstance(images[key], str):
                    validated["images"][key] = images[key]
        
        # 验证识别配置 / Validate recognition configuration
        if "recognition" in config and isinstance(config["recognition"], dict):
            recognition = config["recognition"]
            
            # 验证置信度 / Validate confidence
            if "confidence" in recognition:
                confidence = recognition["confidence"]
                if isinstance(confidence, (int, float)) and 0.0 <= confidence <= 1.0:
                    validated["recognition"]["confidence"] = float(confidence)
                else:
                    print(f"警告: 无效的置信度值，使用默认值 / Warning: Invalid confidence value, using default: {confidence}")
            
            # 验证最大重试次数 / Validate max retries
            if "max_retries" in recognition:
                max_retries = recognition["max_retries"]
                if isinstance(max_retries, int) and max_retries >= 0:
                    validated["recognition"]["max_retries"] = max_retries
                else:
                    print(f"警告: 无效的最大重试次数，使用默认值 / Warning: Invalid max_retries, using default: {max_retries}")
            
            # 验证重试间隔 / Validate retry interval
            if "retry_interval" in recognition:
                retry_interval = recognition["retry_interval"]
                if isinstance(retry_interval, (int, float)) and retry_interval > 0:
                    validated["recognition"]["retry_interval"] = float(retry_interval)
                else:
                    print(f"警告: 无效的重试间隔，使用默认值 / Warning: Invalid retry_interval, using default: {retry_interval}")
            
            # 验证超时时间 / Validate timeout
            if "timeout" in recognition:
                timeout = recognition["timeout"]
                if isinstance(timeout, (int, float)) and timeout > 0:
                    validated["recognition"]["timeout"] = float(timeout)
                else:
                    print(f"警告: 无效的超时时间，使用默认值 / Warning: Invalid timeout, using default: {timeout}")
        
        # 验证自动化配置 / Validate automation configuration
        if "automation" in config and isinstance(config["automation"], dict):
            automation = config["automation"]
            
            # 验证操作延迟 / Validate operation delay
            if "operation_delay" in automation:
                operation_delay = automation["operation_delay"]
                if isinstance(operation_delay, (int, float)) and operation_delay >= 0:
                    validated["automation"]["operation_delay"] = float(operation_delay)
                else:
                    print(f"警告: 无效的操作延迟，使用默认值 / Warning: Invalid operation_delay, using default: {operation_delay}")
            
            # 验证输入延迟 / Validate input delay
            if "input_delay" in automation:
                input_delay = automation["input_delay"]
                if isinstance(input_delay, (int, float)) and input_delay >= 0:
                    validated["automation"]["input_delay"] = float(input_delay)
                else:
                    print(f"警告: 无效的输入延迟，使用默认值 / Warning: Invalid input_delay, using default: {input_delay}")
            
            # 验证点击延迟 / Validate click delay
            if "click_delay" in automation:
                click_delay = automation["click_delay"]
                if isinstance(click_delay, (int, float)) and click_delay >= 0:
                    validated["automation"]["click_delay"] = float(click_delay)
                else:
                    print(f"警告: 无效的点击延迟，使用默认值 / Warning: Invalid click_delay, using default: {click_delay}")
        
        # 验证点击偏移配置 / Validate click offsets configuration
        if "click_offsets" in config and isinstance(config["click_offsets"], dict):
            click_offsets = config["click_offsets"]
            
            # 验证每个分步的偏移量 / Validate offsets for each sub-step
            for step_key in ["sub_step_1", "sub_step_2", "sub_step_3"]:
                if step_key in click_offsets and isinstance(click_offsets[step_key], dict):
                    step_config = click_offsets[step_key]
                    
                    # 验证x偏移 / Validate x offset
                    if "x" in step_config and isinstance(step_config["x"], (int, float)):
                        validated["click_offsets"][step_key]["x"] = int(step_config["x"])
                    else:
                        print(f"警告: {step_key}的x偏移无效，使用默认值 / Warning: Invalid x offset for {step_key}, using default")
                    
                    # 验证y偏移 / Validate y offset
                    if "y" in step_config and isinstance(step_config["y"], (int, float)):
                        validated["click_offsets"][step_key]["y"] = int(step_config["y"])
                    else:
                        print(f"警告: {step_key}的y偏移无效，使用默认值 / Warning: Invalid y offset for {step_key}, using default")
                    
                    # 保留描述（如果有）/ Keep description if exists
                    if "description" in step_config:
                        validated["click_offsets"][step_key]["description"] = step_config["description"]
        
        # 验证失败处理配置 / Validate failure handling configuration
        if "failure_handling" in config and isinstance(config["failure_handling"], dict):
            failure_handling = config["failure_handling"]
            
            # 验证最大连续失败次数 / Validate max consecutive failures
            if "max_consecutive_failures" in failure_handling:
                max_consecutive_failures = failure_handling["max_consecutive_failures"]
                if isinstance(max_consecutive_failures, int) and max_consecutive_failures > 0:
                    validated["failure_handling"]["max_consecutive_failures"] = max_consecutive_failures
                else:
                    print(f"警告: 无效的最大连续失败次数，使用默认值 / Warning: Invalid max_consecutive_failures, using default: {max_consecutive_failures}")
            
            # 验证失败时是否跳过 / Validate skip on failure
            if "skip_on_failure" in failure_handling:
                skip_on_failure = failure_handling["skip_on_failure"]
                if isinstance(skip_on_failure, bool):
                    validated["failure_handling"]["skip_on_failure"] = skip_on_failure
                else:
                    print(f"警告: 无效的skip_on_failure值，使用默认值 / Warning: Invalid skip_on_failure, using default: {skip_on_failure}")
        
        return validated
    
    @staticmethod
    def get_default_config() -> Dict[str, Any]:
        """
        获取默认配置
        Get default configuration
        
        Returns:
            默认配置字典的副本 / Copy of default configuration dictionary
        """
        return copy.deepcopy(ConfigLoader.DEFAULT_CONFIG)


def load_config(config_path: str = "config/config.json") -> Dict[str, Any]:
    """
    便捷函数：加载配置文件
    Convenience function: Load configuration file
    
    Args:
        config_path: 配置文件路径 / Path to configuration file
    
    Returns:
        配置字典 / Configuration dictionary
    """
    return ConfigLoader.load_config(config_path)
