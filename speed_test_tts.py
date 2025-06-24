#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import edge_tts
import time
import os
import concurrent.futures
from datetime import datetime

# Test data - các đoạn văn bản khác nhau
TEST_SEGMENTS = [
    {"index": 1, "text": "Xin chào mọi người! Tôi là trợ lý AI.", "start": 0.0, "end": 3.0},
    {"index": 2, "text": "Hôm nay chúng ta sẽ học về công nghệ.", "start": 3.5, "end": 6.5},
    {"index": 3, "text": "Trí tuệ nhân tạo đang phát triển rất nhanh.", "start": 7.0, "end": 10.0},
    {"index": 4, "text": "Điều này mang lại nhiều lợi ích cho con người.", "start": 10.5, "end": 13.5},
    {"index": 5, "text": "Chúng ta cần học hỏi và thích ứng với công nghệ mới.", "start": 14.0, "end": 17.0},
]

async def create_tts_optimized(text, output_path, voice='vi-VN-HoaiMyNeural'):
    """Tạo TTS tối ưu hóa tốc độ"""
    try:
        communicate = edge_tts.Communicate(text, voice, rate="+15%")
        await communicate.save(output_path)
        return True
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

async def test_sequential_generation():
    """Test tạo TTS tuần tự (cách cũ)"""
    print("🐌 Test Sequential Generation (Old Method)")
    start_time = time.time()
    
    success_count = 0
    for segment in TEST_SEGMENTS:
        output_file = f"sequential_{segment['index']}.wav"
        print(f"  📝 Generating segment {segment['index']}...", end=" ")
        
        success = await create_tts_optimized(segment['text'], output_file)
        if success:
            print("✅")
            success_count += 1
        else:
            print("❌")
    
    total_time = time.time() - start_time
    print(f"📊 Sequential: {success_count}/{len(TEST_SEGMENTS)} segments in {total_time:.2f}s")
    return total_time, success_count

async def test_parallel_generation():
    """Test tạo TTS song song (cách mới)"""
    print("\n🚀 Test Parallel Generation (New Method)")
    start_time = time.time()
    
    # Tạo tasks cho tất cả segments
    tasks = []
    for segment in TEST_SEGMENTS:
        output_file = f"parallel_{segment['index']}.wav"
        task = create_tts_optimized(segment['text'], output_file)
        tasks.append((task, segment['index']))
    
    # Chạy tất cả song song
    success_count = 0
    completed = 0
    
    for task, segment_idx in tasks:
        print(f"  📝 Starting segment {segment_idx}...")
    
    print("  ⚡ Processing all segments in parallel...")
    
    # Chờ tất cả hoàn thành với progress tracking
    for coro in asyncio.as_completed([task for task, _ in tasks]):
        success = await coro
        if success:
            success_count += 1
        completed += 1
        print(f"  📊 Progress: {completed}/{len(TEST_SEGMENTS)} completed")
    
    total_time = time.time() - start_time
    print(f"📊 Parallel: {success_count}/{len(TEST_SEGMENTS)} segments in {total_time:.2f}s")
    return total_time, success_count

async def test_concurrent_with_limit():
    """Test với giới hạn concurrent connections"""
    print("\n⚡ Test Concurrent with Limit (Best Method)")
    start_time = time.time()
    
    # Sử dụng Semaphore để giới hạn concurrent connections
    semaphore = asyncio.Semaphore(3)  # Tối đa 3 connections đồng thời
    
    async def create_tts_with_limit(segment):
        async with semaphore:
            output_file = f"concurrent_{segment['index']}.wav"
            return await create_tts_optimized(segment['text'], output_file), segment['index']
    
    # Tạo tasks
    tasks = [create_tts_with_limit(segment) for segment in TEST_SEGMENTS]
    
    success_count = 0
    completed = 0
    
    print("  🎯 Processing with concurrent limit (3 at a time)...")
    
    for coro in asyncio.as_completed(tasks):
        success, segment_idx = await coro
        if success:
            success_count += 1
            print(f"  ✅ Segment {segment_idx} completed")
        else:
            print(f"  ❌ Segment {segment_idx} failed")
        
        completed += 1
        print(f"  📊 Progress: {completed}/{len(TEST_SEGMENTS)} completed")
    
    total_time = time.time() - start_time
    print(f"📊 Concurrent: {success_count}/{len(TEST_SEGMENTS)} segments in {total_time:.2f}s")
    return total_time, success_count

def cleanup_test_files():
    """Dọn dẹp file test"""
    patterns = ['sequential_*.wav', 'parallel_*.wav', 'concurrent_*.wav']
    for pattern in patterns:
        import glob
        files = glob.glob(pattern)
        for file in files:
            try:
                os.remove(file)
            except:
                pass

async def main():
    """Chạy tất cả test và so sánh"""
    print("🎤 TTS Speed Optimization Test")
    print("=" * 50)
    print(f"📅 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📝 Test segments: {len(TEST_SEGMENTS)}")
    print(f"🔊 Voice: vi-VN-HoaiMyNeural")
    print("=" * 50)
    
    # Cleanup old files
    cleanup_test_files()
    
    # Run tests
    seq_time, seq_success = await test_sequential_generation()
    par_time, par_success = await test_parallel_generation()
    con_time, con_success = await test_concurrent_with_limit()
    
    # Results
    print("\n" + "=" * 50)
    print("📊 PERFORMANCE COMPARISON")
    print("=" * 50)
    
    print(f"🐌 Sequential:  {seq_time:.2f}s ({seq_success}/{len(TEST_SEGMENTS)})")
    print(f"🚀 Parallel:    {par_time:.2f}s ({par_success}/{len(TEST_SEGMENTS)})")
    print(f"⚡ Concurrent:   {con_time:.2f}s ({con_success}/{len(TEST_SEGMENTS)})")
    
    if seq_time > 0:
        par_speedup = seq_time / par_time if par_time > 0 else 0
        con_speedup = seq_time / con_time if con_time > 0 else 0
        
        print(f"\n🎯 SPEEDUP:")
        print(f"   Parallel vs Sequential: {par_speedup:.1f}x faster")
        print(f"   Concurrent vs Sequential: {con_speedup:.1f}x faster")
        
        if con_time < par_time:
            print(f"   Concurrent vs Parallel: {par_time/con_time:.1f}x faster")
        else:
            print(f"   Parallel vs Concurrent: {con_time/par_time:.1f}x faster")
    
    # Best method recommendation
    times = [(seq_time, "Sequential"), (par_time, "Parallel"), (con_time, "Concurrent")]
    best_time, best_method = min(times, key=lambda x: x[0])
    
    print(f"\n🏆 BEST METHOD: {best_method} ({best_time:.2f}s)")
    
    # Cleanup
    cleanup_test_files()
    print("\n🧹 Test files cleaned up")

if __name__ == "__main__":
    print("Starting TTS speed test...")
    asyncio.run(main()) 