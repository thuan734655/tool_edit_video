#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GPU Utilities for AI Video Editor
Cung cấp các tiện ích quản lý GPU và tối ưu hóa model
"""

import torch
import logging
import gc

logger = logging.getLogger(__name__)

class GPUManager:
    """
    Quản lý tối ưu hóa GPU và kiểm tra kiểu dữ liệu
    Cung cấp các phương thức để tối ưu hóa model và quản lý bộ nhớ GPU
    """
    
    @staticmethod
    def is_half_precision(model):
        """Kiểm tra xem model đã ở dạng half precision chưa"""
        return next(model.parameters()).dtype == torch.float16
    
    @staticmethod
    def optimize_model(model):
        """Tối ưu hóa model cho GPU"""
        if torch.cuda.is_available():
            try:
                model = model.half()  # Convert to FP16
                logger.info(f"Model converted to FP16 for GPU acceleration")
                return model, True  # Trả về model và trạng thái FP16
            except Exception as e:
                logger.warning(f"FP16 conversion failed, using FP32: {e}")
                return model, False
        return model, False
    
    @staticmethod
    def get_transcribe_options(base_options, model):
        """Tạo transcribe options phù hợp với trạng thái model"""
        options = base_options.copy()
        
        # Kiểm tra xem model có đang sử dụng half precision hay không
        if torch.cuda.is_available():
            is_fp16 = GPUManager.is_half_precision(model)
            
            # Chỉ đặt fp16=True nếu model đang sử dụng half precision
            if is_fp16:
                options['fp16'] = True
                logger.info("Using FP16 precision for transcription")
            else:
                # Đảm bảo fp16 không được bật nếu model không hỗ trợ
                options.pop('fp16', None)
                logger.info("Using FP32 precision for transcription")
        
        return options
    
    @staticmethod
    def clear_gpu_memory():
        """Giải phóng bộ nhớ GPU"""
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            gc.collect()
            logger.debug("GPU memory cleared")
    
    @staticmethod
    def log_gpu_memory():
        """Ghi log thông tin bộ nhớ GPU"""
        if torch.cuda.is_available():
            try:
                gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
                gpu_allocated = torch.cuda.memory_allocated(0) / 1024**3
                gpu_reserved = torch.cuda.memory_reserved(0) / 1024**3
                logger.info(f"GPU memory: {gpu_allocated:.1f}GB allocated, {gpu_reserved:.1f}GB reserved / {gpu_memory:.1f}GB total")
            except Exception as e:
                logger.warning(f"Failed to log GPU memory: {e}")

from contextlib import contextmanager

@contextmanager
def gpu_memory_manager():
    """Context manager để quản lý bộ nhớ GPU"""
    try:
        GPUManager.clear_gpu_memory()
        yield
    finally:
        GPUManager.clear_gpu_memory()
        GPUManager.log_gpu_memory()