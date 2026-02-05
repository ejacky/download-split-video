import cv2
import numpy as np
import os
import subprocess
import logging
from datetime import datetime
import glob
from paddleocr import PaddleOCR


# --- 配置参数 ---
ORIGIN_DIR = "fix"
DST_DIR = "dst1"
TEMPLATE_PATH = "template.png"
THRESHOLD = 0.4
FRAME_SKIP = 25
# 支持的视频文件扩展名
VIDEO_EXTENSIONS = ["*.mp4", "*.avi", "*.mov", "*.mkv", "*.wmv", "*.flv", "*.m4v"]
# OCR配置
OCR_KEYWORDS = [
    "美团", "美团团购", "演", "员", "编", "剧", "舞台导演", "助", "演"
]

# 设置日志格式
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('video_split.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

def format_time(seconds):
    """将秒转换为分钟:秒格式"""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"

def get_video_files(directory):
    """获取目录下所有视频文件"""
    video_files = []
    for ext in VIDEO_EXTENSIONS:
        pattern = os.path.join(directory, ext)
        video_files.extend(glob.glob(pattern))
    return sorted(video_files)

def find_transitions(video_path, template_path):
    # 根据视频文件名创建输出目录
    video_name = os.path.splitext(os.path.basename(video_path))[0]

    logging.info(f"开始处理视频: {video_path}")
    logging.info(f"视频名称: {video_name}")
    logging.info(f"转场检测阈值: {THRESHOLD}")
    logging.info(f"帧跳过数: {FRAME_SKIP}")
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    template = cv2.imread(template_path, 0)

    scenes = [] # 存储结构: (时间点)
    frame_count = 0
    skip_until_frame = 0  # 跳过的帧数阈值

    logging.info("开始扫描视频转场点...")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break

        # 如果当前帧在跳过的范围内，跳过处理
        if frame_count < skip_until_frame:
            frame_count += 1
            continue

        if frame_count % FRAME_SKIP == 0:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            res = cv2.matchTemplate(gray, template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)

            if max_val >= THRESHOLD:
                current_time = frame_count / fps
                current_time_formatted = format_time(current_time)

                logging.info(f"模板匹配通过 - max_val: {max_val:.4f} 时间: {current_time_formatted}")

                found_keywords = check_frame_with_ocr(frame)
                if len(found_keywords) < 0.5 * len(OCR_KEYWORDS):
                    logging.info(f"模板匹配但未通过OCR验证 - 匹配到的关键词: {', '.join(found_keywords)}")
                else:
                    logging.info(f"找到转场! 时间: {current_time_formatted} ({current_time:.2f}秒)")
                    logging.info(f"匹配值详情 - max_val: {max_val:.4f}")
                    scenes.append(current_time)

                    # 找到转场后，跳过接下来10分钟（600秒）的帧
                    skip_seconds = 600  # 10分钟
                    skip_frames = int(skip_seconds * fps)
                    skip_until_frame = frame_count + skip_frames

                    skip_time_formatted = format_time(skip_until_frame / fps)
                    logging.info(f"跳过接下来的10分钟，直到帧: {skip_until_frame} (时间: {skip_time_formatted})")

        frame_count += 1

    cap.release()
    return scenes

def split_video(video_path, scenes):
    # 根据视频文件名创建输出目录（在dst目录下）
    video_name = os.path.splitext(os.path.basename(video_path))[0]

    # 创建输出目录结构：dst/视频名称/
    output_dir = os.path.join(DST_DIR, video_name)

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        logging.info(f"创建输出目录: {output_dir}")

    for i in range(len(scenes)):
        start_t = scenes[i]
        title = f"scene_{i+1}"

        end_arg = f"-to {scenes[i+1]}" if i+1 < len(scenes) else ""
        output_name = os.path.join(output_dir, f"{i+1}_{title}.mp4")

        # 使用 ffmpeg 分割视频
        cmd = f'ffmpeg -y -ss {start_t} {end_arg} -i "{video_path}" -c copy "{output_name}"'
        logging.info(f"cmd: {cmd}")
        logging.info(f"正在导出: {video_name}片段{i+1} [时间: {format_time(start_t)}]")
        subprocess.run(cmd, shell=True)
        logging.info(f"导出完毕: {output_name}")

    logging.info(f"视频分割完成! 共导出 {len(scenes)} 个片段到 {output_dir}/ 目录")

def init_ocr():
    """初始化OCR实例"""
    global ocr
    try:
        logging.info("正在初始化OCR...")

        ocr = PaddleOCR(
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False)
        logging.getLogger().setLevel(logging.INFO) ## 解决了日志不输出问题
        logging.info("OCR初始化成功")

        return True
    except Exception as e:
        logging.error(f"OCR初始化失败: {e}")
        ocr = None
        logging.warning("将仅使用模板匹配检测转场（无OCR验证）")

        return False

def check_frame_with_ocr(frame):
    """使用OCR检测帧图像是否包含关键词"""
    global ocr  # 使用全局OCR实例

    if ocr is None:
        # 如果OCR未初始化，直接视为通过OCR检查（仅依赖模板匹配）
        return []

    try:
        # 保存帧为临时图片供OCR使用
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp_file:
            cv2.imwrite(tmp_file.name, frame)
            tmp_filename = tmp_file.name
        # 使用OCR识别文本
        result = ocr.predict(input=tmp_filename)
       
        found_keywords = []

        # 解析结果
        for res in result:
            # `rec_texts` 通常是识别出的文本列表
            texts = res.get('rec_texts', [])
            for text in texts:
                # 检查是否包含关键词
                for keyword in OCR_KEYWORDS:
                    if keyword in text and keyword not in found_keywords:
                        found_keywords.append(keyword)

        # 清理临时文件
        os.unlink(tmp_filename)

        return found_keywords
    except Exception as e:
        logging.error(f"OCR检测失败: {e}")
        # OCR失败时，默认通过检查，避免漏检
        return []

if __name__ == "__main__":
    # 初始化OCR
    logging.info("开始程序执行，初始化OCR...")
    ocr_init_result = init_ocr()


    if ocr_init_result:
        logging.info("OCR初始化成功，继续后续处理")
    else:
        logging.warning("OCR初始化失败，将仅使用模板匹配检测")

    # 确保dst目录存在
    if not os.path.exists(DST_DIR):
        os.makedirs(DST_DIR)
        logging.info(f"创建目标目录: {DST_DIR}")

    # 确保origin目录存在
    if not os.path.exists(ORIGIN_DIR):
        logging.error(f"源目录 {ORIGIN_DIR} 不存在！")
        exit(1)

    # 获取所有视频文件
    video_files = get_video_files(ORIGIN_DIR)

    if not video_files:
        logging.warning(f"在 {ORIGIN_DIR} 目录中未找到任何视频文件！")
        logging.info(f"支持的格式: {', '.join(VIDEO_EXTENSIONS)}")
    else:
        logging.info(f"找到 {len(video_files)} 个视频文件")
        for video_file in video_files:
            logging.info(f"  - {os.path.basename(video_file)}")

        # 处理每个视频文件
        for idx, video_path in enumerate(video_files, 1):
            logging.info(f"\n处理进度: {idx}/{len(video_files)}")
            logging.info(f"{'='*60}")
            found_scenes = find_transitions(video_path, TEMPLATE_PATH)
            if not found_scenes:
                logging.error(f"未检测到任何转场。跳过此视频: {os.path.basename(video_path)}")
            else:
                split_video(video_path, found_scenes)

        logging.info(f"\n{'='*60}")
        logging.info("所有视频处理完成！")
        logging.info(f"输出目录: {DST_DIR}")