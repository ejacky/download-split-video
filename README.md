## 脚本介绍
- convert_to_ffmpeg.py 将 m3u8 链接转成对应的 ffmpeg 下载命令
```
ffmpeg -user_agent 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36' -headers 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8' -i 'https://europe.olemovienews.com/ts4/20251031/LhjrP6xg/mp4/LhjrP6xg.mp4/index-v1-a1.m3u8' -c copy 20251031.mp4
```

- split_video_simple.py 将长视频按照拆分模板和规则拆成多个短视频

## 问题解决
- 只通过 cv2 遍历读取帧和 template 图标，过滤 max_val 值不能很好的区分转场时间， 在前者基础上通过 PaddleOCR 读取 template 图片里的关键字符来确实是否是转场帧 
```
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

```


- PaddleOCR 初始化后，日志不显示， 通过设置日志基本修复(没找到具体原因)
```
        logger.info("正在初始化OCR...")
        ocr = PaddleOCR(
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False)
        logging.getLogger().setLevel(logging.INFO)

        logger("ocr initialized")  # 控制台输出确认
```

## 版本问题
- paddlepaddle==3.2.0 and paddleocr==3.3.0 否则 ocr 会报错 https://github.com/PaddlePaddle/PaddleOCR/discussions/17350