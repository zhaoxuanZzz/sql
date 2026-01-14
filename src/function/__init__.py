#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Function模块 - 提供统一的function注册和调用机制
"""
import json
from pathlib import Path
from typing import Dict, Any, Callable, Optional
from importlib import import_module


class FunctionRegistry:
    """Function注册表管理器"""
    
    def __init__(self, registry_path: Optional[str] = None):
        """
        初始化Function Registry
        
        Args:
            registry_path: registry文件路径，默认使用function/function_registry.json
        """
        if registry_path is None:
            project_root = Path(__file__).parent.parent
            registry_path = project_root / "function" / "function_registry.json"
        
        self.registry_path = Path(registry_path)
        self._registry: Dict[str, Any] = {}
        self._load_registry()
    
    def _load_registry(self):
        """加载registry文件"""
        if self.registry_path.exists():
            with open(self.registry_path, 'r', encoding='utf-8') as f:
                self._registry = json.load(f)
        else:
            self._registry = {
                "_comment": "Function注册表",
                "_format_version": "1.0",
                "functions": {}
            }
    
    def _save_registry(self):
        """保存registry文件"""
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.registry_path, 'w', encoding='utf-8') as f:
            json.dump(self._registry, f, ensure_ascii=False, indent=2)
    
    def register_function(self, function_info: Dict[str, Any]):
        """
        注册function到registry
        
        Args:
            function_info: function信息字典，必须包含code字段
        """
        if 'functions' not in self._registry:
            self._registry['functions'] = {}
        
        code = function_info.get('code')
        if not code:
            raise ValueError("function_info必须包含'code'字段")
        
        self._registry['functions'][code] = function_info
        self._save_registry()
    
    def get_function_info(self, code: str) -> Optional[Dict[str, Any]]:
        """
        获取function信息
        
        Args:
            code: function code
            
        Returns:
            function信息字典，如果不存在返回None
        """
        return self._registry.get('functions', {}).get(code)
    
    def get_function(self, code: str) -> Optional[Callable]:
        """
        通过code获取function对象
        
        Args:
            code: function code
            
        Returns:
            function对象，如果不存在返回None
        """
        function_info = self.get_function_info(code)
        if not function_info:
            return None
        
        try:
            module_path = function_info['module_path']
            function_name = function_info['function_name']
            
            # 动态导入模块
            module = import_module(module_path)
            func = getattr(module, function_name)
            return func
        except (ImportError, AttributeError) as e:
            raise RuntimeError(f"无法加载function {code}: {e}")
    
    def list_functions(self) -> Dict[str, Dict[str, Any]]:
        """
        列出所有注册的function
        
        Returns:
            所有function的字典，key为code，value为function信息
        """
        return self._registry.get('functions', {}).copy()
    
    def get_functions_by_sheet(self, sheet_name: str) -> Dict[str, Dict[str, Any]]:
        """
        根据sheet_name获取所有相关的function
        
        Args:
            sheet_name: sheet名称
            
        Returns:
            匹配的function字典
        """
        functions = self._registry.get('functions', {})
        return {
            code: info for code, info in functions.items()
            if info.get('sheet_name') == sheet_name
        }


# 全局registry实例
_registry_instance: Optional[FunctionRegistry] = None


def get_registry() -> FunctionRegistry:
    """获取全局registry实例"""
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = FunctionRegistry()
    return _registry_instance


def get_function(code: str) -> Optional[Callable]:
    """
    便捷函数：通过code获取function
    
    Args:
        code: function code
        
    Returns:
        function对象
    """
    return get_registry().get_function(code)


def get_function_info(code: str) -> Optional[Dict[str, Any]]:
    """
    便捷函数：通过code获取function信息
    
    Args:
        code: function code
        
    Returns:
        function信息字典
    """
    return get_registry().get_function_info(code)


def register_function(function_info: Dict[str, Any]):
    """
    便捷函数：注册function
    
    Args:
        function_info: function信息字典
    """
    get_registry().register_function(function_info)
