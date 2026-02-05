from paddleocr import PaddleOCR
import logging

# 设置日志格式

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('video_split.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("my_app")

def init_ocr():
    """初始化OCR实例"""
    global ocr
    try:
        logger.info("正在初始化OCR...")
        ocr = PaddleOCR(
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False)
        logging.getLogger().setLevel(logging.INFO)

        logger("ocr initialized")  # 控制台输出确认


        return True
    except Exception as e:
        logger.error(f"OCR初始化失败: {e}")
        ocr = None
        logger.warning("将仅使用模板匹配检测转场（无OCR验证）")

        return False

if __name__ == "__main__":
    init_ocr()
    result = ocr.predict(
        input="template.png")
    for res in result:
        print(res['rec_texts'])