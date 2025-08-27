#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Linux 2.4.0 内核 compile_commands.json 生成脚本
为 clangd 语言服务器生成编译数据库
"""

import os
import json
import re
from pathlib import Path
from typing import List, Dict


def get_arch():
    """获取当前架构"""
    # 根据Makefile中的逻辑确定架构
    arch = os.popen("uname -m").read().strip()
    if arch.startswith('i') and arch.endswith('86'):
        return 'i386'
    elif arch == 'x86_64':
        return 'i386'  # Linux 2.4.0时代x86_64还未完全支持，使用i386
    elif arch == 'sun4u':
        return 'sparc64'
    elif arch.startswith('arm'):
        return 'arm'
    elif arch == 'sa110':
        return 'arm'
    else:
        return arch


def get_kernel_source_files(kernel_root: str) -> List[str]:
    """获取内核源代码文件列表"""
    source_files = []
    kernel_path = Path(kernel_root)
    
    # 核心目录
    core_dirs = [
        'kernel', 'mm', 'fs', 'ipc', 'lib', 'init',
        'net', 'drivers', 'crypto'
    ]
    
    # 添加架构相关目录
    arch = get_arch()
    core_dirs.append(f'arch/{arch}')
    
    for dir_name in core_dirs:
        dir_path = kernel_path / dir_name
        if dir_path.exists():
            # 递归查找.c文件
            for c_file in dir_path.rglob('*.c'):
                # 排除一些特殊文件
                rel_path = c_file.relative_to(kernel_path)
                source_files.append(str(rel_path))
    
    return sorted(source_files)


def get_compile_flags(kernel_root: str) -> List[str]:
    """获取编译标志"""
    arch = get_arch()
    
    # 基础编译标志（严格按照Makefile中的定义）
    # CPPFLAGS := -D__KERNEL__ -I$(HPATH)
    # CFLAGS := $(CPPFLAGS) -Wall -Wstrict-prototypes -O2 -fomit-frame-pointer -fno-strict-aliasing
    flags = [
        '-D__KERNEL__',
        f'-I{kernel_root}/include',
        '-Wall',
        '-Wstrict-prototypes',
        '-O2',
        '-fomit-frame-pointer',
        '-fno-strict-aliasing'
    ]
    
    # 架构相关标志
    if arch == 'i386':
        flags.extend([
            '-m32'  # 确保32位编译
        ])
    
    return flags


def create_compile_command_entry(file_path: str, kernel_root: str, flags: List[str]) -> Dict:
    """为单个文件创建编译命令条目"""
    abs_kernel_root = os.path.abspath(kernel_root)
    abs_file_path = os.path.join(abs_kernel_root, file_path)
    
    # 构建编译命令 (使用clang以便clangd正确解析)
    command_parts = ['clang'] + flags + ['-c', file_path]
    
    return {
        'directory': abs_kernel_root,
        'command': ' '.join(command_parts),
        'file': abs_file_path
    }


def generate_compile_commands_json(kernel_root: str) -> None:
    """生成 compile_commands.json 文件"""
    print("正在生成 compile_commands.json...")
    
    # 获取源代码文件
    print("扫描源代码文件...")
    source_files = get_kernel_source_files(kernel_root)
    print(f"找到 {len(source_files)} 个源文件")
    
    # 获取编译标志
    flags = get_compile_flags(kernel_root)
    print("编译标志:", ' '.join(flags))
    
    # 生成编译数据库条目
    print("生成编译数据库条目...")
    compile_commands = []
    
    for i, file_path in enumerate(source_files):
        if (i + 1) % 100 == 0:
            print(f"处理进度: {i + 1}/{len(source_files)}")
        
        entry = create_compile_command_entry(file_path, kernel_root, flags)
        compile_commands.append(entry)
    
    # 写入JSON文件
    output_file = os.path.join(kernel_root, 'compile_commands.json')
    print(f"写入文件: {output_file}")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(compile_commands, f, indent=2, ensure_ascii=False)
    
    print(f"✅ 成功生成 compile_commands.json，包含 {len(compile_commands)} 个条目")


def main():
    """主函数"""
    kernel_root = os.getcwd()
    
    # 验证是否在内核源码根目录
    if not os.path.exists('Makefile') or not os.path.exists('MAINTAINERS'):
        print("❌ 错误：当前目录不是Linux内核源码根目录")
        return 1
    
    try:
        generate_compile_commands_json(kernel_root)
        print("\n🎉 compile_commands.json 生成完成！")
        print("现在您可以在支持Language Server Protocol的编辑器中获得更好的代码智能感知体验。")
        return 0
    except Exception as e:
        print(f"❌ 生成过程中出现错误: {e}")
        return 1


if __name__ == '__main__':
    import sys
    sys.exit(main())
