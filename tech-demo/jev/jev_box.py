import base64
import os
from pathlib import Path

from dotenv import load_dotenv
from PIL import Image as PILImage
from PIL import ImageDraw
from typesafe_sdk import AsyncTypeSafeClient, Box, Noul

load_dotenv(".env")

IMAGE_PATH = Path(__file__).parent / "1.jpg"
RESULT_PATH = Path(__file__).parent / "result_1.jpg"


async def main() -> None:

    async with AsyncTypeSafeClient(
        api_key=os.environ["JEVMODEL_API_KEY"],
        base_url="https://jevmodel.org",
        model="jev-1.14.0",
        headers={"TypeSafe-Danger-Zone-Images": "true"},
    ) as client:
        photo_base64 = base64.b64encode(IMAGE_PATH.read_bytes()).decode("ascii")
        response = await client.system_one(
            state={"photo": "<image:photo>"},
            # 此服务要求 JSON 图片资产，不能使用 SDK Image 自动生成的 multipart 请求。
            extra_body={
                "assets": {
                    "<image:photo>": {
                        "type": "image",
                        "format": "jpeg",
                        "data_base64": photo_base64,
                    }
                }
            },
            questions={
                "has_mug": Noul(instructions="照片中有没有“TYPESAFE”陶瓷马克杯？"),
                "mug_location": Box(instructions="“TYPESAFE”陶瓷马克杯"),
            },
        )

        has_mug_ans = response.nouls["has_mug"]

        print(f"存在概率 (noul): {has_mug_ans.noul:.4f}")

        if has_mug_ans.noul < 0.5:
            print("未检测到目标杯子。")
            return

        mug_box_ans = response.boxes["mug_location"]
        coords = mug_box_ans.box
        confidence = mug_box_ans.confidence
        confidence_text = f"{confidence:.3f}" if confidence is not None else "未提供"
        print(
            f"归一化坐标: top={coords.top:.3f}, bottom={coords.bottom:.3f}, "
            f"left={coords.left:.3f}, right={coords.right:.3f} "
            f"(置信度: {confidence_text})"
        )

        # 在原始图片上绘制线框，并输出标注好的图片
        with PILImage.open(IMAGE_PATH) as img:
            width, height = img.size

            # 将 0~1 的归一化坐标转换回像素坐标
            left_px = int(coords.left * width)
            top_px = int(coords.top * height)
            right_px = int(coords.right * width)
            bottom_px = int(coords.bottom * height)
            print(
                f"像素级坐标 -> [{left_px}, {top_px}, {right_px}, {bottom_px}] (原图尺寸: {width}x{height})"
            )
            draw = ImageDraw.Draw(img)
            draw.rectangle(
                [left_px, top_px, right_px, bottom_px], outline="red", width=5
            )
            img.save(RESULT_PATH)
            print(f" 线框标注完成，结果已保存至: {RESULT_PATH.resolve()}")


import asyncio

asyncio.run(main())

"""
存在概率 (noul): 0.9400
归一化坐标: top=0.290, bottom=0.770, left=0.380, right=0.660 (置信度: 0.820)
像素级坐标 -> [349, 153, 606, 408] (原图尺寸: 919x531)
线框标注完成，结果已保存至: /Users/refone/Coding/ShopAgent/tech-demo/jev/result_1.jpg

Token 消耗: 1570

¥ 0.0015 / 1000 tokens
总费用: ¥ 0.002355 (1570 tokens)
"""
