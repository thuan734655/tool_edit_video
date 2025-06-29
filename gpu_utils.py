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
        # Kiểm tra xem model đã ở dạng half precision chưa
        is_already_fp16 = GPUManager.is_half_precision(model)
        current_dtype = next(model.parameters()).dtype
        
        logger.info(f"Optimizing model with current dtype: {current_dtype}, is_fp16: {is_already_fp16}")
        
        # Kiểm tra khả năng hỗ trợ FP16 của GPU
        fp16_supported = False
        if torch.cuda.is_available():
            # Pascal (GTX 10xx) hoặc mới hơn hỗ trợ FP16 tốt
            if torch.cuda.get_device_capability()[0] >= 6:
                fp16_supported = True
                logger.info(f"GPU supports FP16 acceleration (capability: {torch.cuda.get_device_capability()})")
            else:
                logger.info(f"GPU may have limited FP16 support (capability: {torch.cuda.get_device_capability()})")
        
        if is_already_fp16:
            logger.info("Model already in FP16 format, skipping conversion")
            return model, True
        
        if torch.cuda.is_available() and fp16_supported:
            try:
                # Lưu trữ thông tin về các tham số trước khi chuyển đổi
                param_info_before = {}
                for name, param in model.named_parameters():
                    if len(param_info_before) < 3:  # Chỉ lấy 3 tham số đầu tiên để tránh log quá dài
                        param_info_before[name] = {
                            'dtype': param.dtype,
                            'shape': param.shape,
                            'device': param.device
                        }
                
                # Chỉ chuyển đổi khi model chưa ở dạng half precision
                model = model.half()  # Convert to FP16
                
                # Kiểm tra lại kiểu dữ liệu sau khi chuyển đổi
                new_dtype = next(model.parameters()).dtype
                is_fp16_after = GPUManager.is_half_precision(model)
                
                # Lưu trữ thông tin về các tham số sau khi chuyển đổi
                param_info_after = {}
                for name, param in model.named_parameters():
                    if name in param_info_before:
                        param_info_after[name] = {
                            'dtype': param.dtype,
                            'shape': param.shape,
                            'device': param.device
                        }
                
                # Log thông tin chi tiết về các tham số trước và sau khi chuyển đổi
                for name in param_info_before:
                    if name in param_info_after:
                        before = param_info_before[name]
                        after = param_info_after[name]
                        logger.info(f"Parameter '{name}': dtype {before['dtype']} -> {after['dtype']}, "
                                   f"shape {before['shape']}, device {before['device']} -> {after['device']}")
                
                logger.info(f"Model converted to FP16 for GPU acceleration. New dtype: {new_dtype}, is_fp16: {is_fp16_after}")
                
                # Kiểm tra xem chuyển đổi có thành công không
                if not is_fp16_after:
                    logger.warning(f"FP16 conversion did not result in half precision model. Current dtype: {new_dtype}")
                    return model, False
                
                return model, True  # Trả về model và trạng thái FP16
            except Exception as e:
                logger.warning(f"FP16 conversion failed, using FP32: {e}")
                import traceback
                logger.warning(f"Conversion error traceback: {traceback.format_exc()}")
                return model, False
        else:
            if not torch.cuda.is_available():
                logger.info("CUDA not available, skipping FP16 optimization")
            elif not fp16_supported:
                logger.info("GPU does not fully support FP16, skipping conversion to avoid performance issues")
        
        return model, False
    
    @staticmethod
    def get_transcribe_options(base_options, model):
        """Tạo transcribe options phù hợp với trạng thái model"""
        options = base_options.copy()
        
        # Kiểm tra xem model có đang sử dụng half precision hay không
        if torch.cuda.is_available():
            is_fp16 = GPUManager.is_half_precision(model)
            current_dtype = next(model.parameters()).dtype
            
            logger.info(f"Preparing transcribe options for model with dtype: {current_dtype}, is_fp16: {is_fp16}")
            
            # Quan trọng: KHÔNG đặt fp16=True nếu model đã ở dạng half precision
            # vì Whisper sẽ cố gắng chuyển đổi lại và gây ra lỗi kiểu dữ liệu
            if is_fp16:
                # Đảm bảo fp16 không được bật khi model đã ở dạng half precision
                options.pop('fp16', None)
                logger.info("Model already in FP16 format, not setting fp16=True in options")
            else:
                # Chỉ đặt fp16=True nếu model KHÔNG ở dạng half precision và GPU hỗ trợ
                if torch.cuda.get_device_capability()[0] >= 6:  # Pascal or newer architecture
                    # Kiểm tra thêm xem model có phải là float32 không
                    if current_dtype == torch.float32:
                        options['fp16'] = True
                        logger.info("Using FP16 precision for transcription with FP32 model")
                    else:
                        logger.info(f"Model has dtype {current_dtype}, not setting fp16=True to avoid conflicts")
                else:
                    logger.info("GPU architecture doesn't fully support FP16, using FP32 instead")
        
        # Log final options
        logger.info(f"Final transcribe options: {options}")
        return options
        
    @staticmethod
    def prepare_model_for_transcribe(model, force_fp32=False):
        """Chuẩn bị model cho quá trình transcribe, đảm bảo kiểu dữ liệu tương thích
        
        Args:
            model: Model cần chuẩn bị
            force_fp32: Bắt buộc chuyển về FP32 nếu True
            
        Returns:
            model: Model đã được chuẩn bị
            dtype_changed: True nếu kiểu dữ liệu đã thay đổi
        """
        current_dtype = next(model.parameters()).dtype
        logger.info(f"Current model dtype before transcribe: {current_dtype}")
        
        # Nếu bắt buộc chuyển về FP32 hoặc model đang ở dạng không tương thích
        if force_fp32 or (current_dtype == torch.float16 and not torch.cuda.is_available()):
            logger.info("Converting model to FP32 for transcribe compatibility")
            try:
                model = model.float()
                return model, True
            except Exception as e:
                logger.error(f"Failed to convert model to FP32: {e}")
                return model, False
        
        return model, False
    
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

    @staticmethod
    def ensure_model_dtype_compatibility(model, required_dtype=None):
        """Đảm bảo model có kiểu dữ liệu tương thích với yêu cầu
        
        Args:
            model: Model cần kiểm tra
            required_dtype: Kiểu dữ liệu yêu cầu (mặc định là None, sẽ sử dụng torch.float32)
            
        Returns:
            model: Model đã được chuyển đổi nếu cần
            changed: True nếu model đã được chuyển đổi
        """
        if required_dtype is None:
            required_dtype = torch.float32
            
        current_dtype = next(model.parameters()).dtype
        logger.info(f"Checking model dtype compatibility: current={current_dtype}, required={required_dtype}")
        
        # Kiểm tra xem model có đang ở dạng half precision hay không
        is_fp16 = GPUManager.is_half_precision(model)
        
        if current_dtype != required_dtype:
            logger.info(f"Converting model from {current_dtype} to {required_dtype} for compatibility")
            try:
                # Lưu trữ thông tin về các tham số trước khi chuyển đổi
                param_info_before = {}
                for name, param in model.named_parameters():
                    if len(param_info_before) < 5:  # Chỉ lấy 5 tham số đầu tiên để tránh log quá dài
                        param_info_before[name] = {
                            'dtype': param.dtype,
                            'requires_grad': param.requires_grad,
                            'device': param.device
                        }
                
                # Thực hiện chuyển đổi kiểu dữ liệu
                if required_dtype == torch.float32:
                    model = model.float()
                elif required_dtype == torch.float16:
                    model = model.half()
                
                # Kiểm tra lại kiểu dữ liệu sau khi chuyển đổi
                new_dtype = next(model.parameters()).dtype
                logger.info(f"Model dtype after conversion: {new_dtype}")
                
                # Kiểm tra xem chuyển đổi có thành công không
                if new_dtype != required_dtype:
                    logger.warning(f"Conversion did not change dtype as expected: {new_dtype} != {required_dtype}")
                    return model, False
                
                # Lưu trữ thông tin về các tham số sau khi chuyển đổi
                param_info_after = {}
                for name, param in model.named_parameters():
                    if name in param_info_before:
                        param_info_after[name] = {
                            'dtype': param.dtype,
                            'requires_grad': param.requires_grad,
                            'device': param.device
                        }
                
                # Log thông tin chi tiết về các tham số trước và sau khi chuyển đổi
                for name in param_info_before:
                    if name in param_info_after:
                        before = param_info_before[name]
                        after = param_info_after[name]
                        logger.info(f"Parameter '{name}': dtype {before['dtype']} -> {after['dtype']}, "
                                   f"requires_grad {before['requires_grad']} -> {after['requires_grad']}, "
                                   f"device {before['device']} -> {after['device']}")
                
                return model, True
            except Exception as e:
                logger.error(f"Failed to convert model dtype: {e}")
                import traceback
                logger.error(f"Conversion error traceback: {traceback.format_exc()}")
                return model, False
        else:
            logger.info(f"Model already has the required dtype {required_dtype}, no conversion needed")
        
        return model, False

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