#!/usr/bin/env python3
"""
将 download_url.txt 中的链接转换为 ffmpeg 命令
"""

import re
import os
from datetime import datetime

def extract_date_from_url(url):
    """从 URL 中提取日期"""
    # 匹配 /ts4/YYYYMMDD/ 格式
    match = re.search(r'/ts4/(\d{8})/', url)
    if match:
        return match.group(1)
    return None

def is_file_downloaded(output_file):
    """检查文件是否已下载"""
    return os.path.exists(output_file)

def main():
    try:
        # 读取 URL 文件
        with open('download_url.txt', 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip()]

        if not urls:
            print("download_url.txt 为空!")
            return

        # 生成 Windows 批处理文件
        with open('ffmpeg_commands.bat', 'w', encoding='utf-8') as bat, \
             open('ffmpeg_commands.sh', 'w', encoding='utf-8') as sh:

            # 写入文件头
            bat.write('@echo off\n')
            bat.write('echo 开始批量下载视频...\n')
            bat.write('\n')

            sh.write('#!/bin/bash\n')
            sh.write('echo \'开始批量下载视频...\'\n')
            sh.write('\n')

            # 处理每个 URL
            counter = 1
            skipped_count = 0
            for url in urls:
                # 提取日期或生成序号
                date_str = extract_date_from_url(url)
                if date_str:
                    output_file = f"{date_str}.mp4"
                else:
                    output_file = f"video_{counter:03d}.mp4"
                    counter += 1

                # 检查文件是否已下载
                if is_file_downloaded(output_file):
                    print(f"跳过已下载文件: {output_file}")
                    skipped_count += 1
                    continue

                # 构建 ffmpeg 命令 (Windows 批处理格式)
                bat_cmd = f'ffmpeg -user_agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36" -headers "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8" -i "{url}" -c copy {output_file}'
                bat.write(bat_cmd + '\n')
                bat.write('\n')

                # 构建 ffmpeg 命令 (shell 格式)
                sh_cmd = f"ffmpeg -user_agent 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36' -headers 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8' -i '{url}' -c copy {output_file}"
                sh.write(sh_cmd + '\n')
                sh.write('\n')

            # 写入文件尾
            bat.write('echo 所有下载命令已生成！\n')
            bat.write('pause\n')

            sh.write('echo \'所有下载命令已生成！\'\n')
            sh.write('echo \'请运行 ./ffmpeg_commands.sh 来执行下载\'\n')

        print(f"转换完成！共处理了 {len(urls)} 个链接，跳过了 {skipped_count} 个已下载的文件。")
        print("\n生成了两个文件：")
        print("1. ffmpeg_commands.bat - Windows 批处理文件")
        print("2. ffmpeg_commands.sh - Linux/Mac shell 脚本")
        print("\n前几条命令预览：")

        # 显示前几条命令
        with open('ffmpeg_commands.sh', 'r') as f:
            lines = []
            for i, line in enumerate(f):
                if line.startswith('ffmpeg'):
                    lines.append(line.strip())
                    if len(lines) >= 2:  # 显示前 2 条命令
                        break

            for cmd in lines:
                print(f"\n{cmd}")

        print(f"\n视频将保存为：YYYYMMDD.mp4 格式")

    except FileNotFoundError:
        print("错误: 找不到 download_url.txt 文件")
    except Exception as e:
        print(f"发生错误: {e}")

if __name__ == "__main__":
    main()
