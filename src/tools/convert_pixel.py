"""
图片 → 像素风桌宠精灵图 完美转化工具
流程：
1. GrabCut 智能抠图（去除照片背景，保留人物轮廓）
2. 裁剪到人物实际边界
3. 降采样 + 颜色量化（像素风调色板）
4. NEAREST 放大（经典像素块效果）
"""

import os
import sys
import numpy as np
import cv2
from PIL import Image

ASSETS_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(ASSETS_DIR, "ikun_sprite.png")
OUTPUT = os.path.join(ASSETS_DIR, "ikun_pixel.png")


def remove_background(img: Image.Image) -> Image.Image:
    """GrabCut 抠图：假设主体在画面中央区域"""
    img_rgb = img.convert("RGB")
    arr = np.array(img_rgb)
    h, w = arr.shape[:2]

    # GrabCut 初始化：边缘留 margin 视为背景，中央为可能前景
    margin_x, margin_y = int(w * 0.06), int(h * 0.04)
    rect = (margin_x, margin_y, w - 2 * margin_x, h - 2 * margin_y)

    mask = np.zeros((h, w), np.uint8)          # CV_GC_BGD
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)

    cv2.grabCut(arr, mask, rect, bgd, fgd, 5, cv2.GC_INIT_WITH_RECT)

    # mask: 0=确定背景 1=可能背景 2=可能前景 3=确定前景
    fg_mask = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)

    # 形态学闭运算填补人物内部小孔洞
    kernel = np.ones((5, 5), np.uint8)
    fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
    # 轻微腐蚀收缩边缘，去掉贴边的背景残留
    fg_mask = cv2.erode(fg_mask, np.ones((3, 3), np.uint8), iterations=1)
    # 平滑轮廓
    fg_mask = cv2.GaussianBlur(fg_mask, (5, 5), 0)
    fg_mask = np.where(fg_mask > 128, 255, 0).astype(np.uint8)

    # 应用 alpha
    rgba = np.array(img_rgb.convert("RGBA"))
    rgba[:, :, 3] = fg_mask
    return Image.fromarray(rgba)


def crop_to_content(img: Image.Image, padding: int = 2) -> Image.Image:
    """裁剪到人物实际边界（去掉四周空白）"""
    alpha = np.array(img.split()[3])
    rows = np.any(alpha > 0, axis=1)
    cols = np.any(alpha > 0, axis=0)
    if not rows.any() or not cols.any():
        return img
    rmin, rmax = np.where(rows)[0][[0, -1]]
    cmin, cmax = np.where(cols)[0][[0, -1]]
    # 加 padding
    rmin = max(0, rmin - padding); rmax = min(img.height - 1, rmax + padding)
    cmin = max(0, cmin - padding); cmax = min(img.width - 1, cmax + padding)
    return img.crop((cmin, rmin, cmax + 1, rmax + 1))


def to_pixel_art(img: Image.Image, target_w: int = 56, colors: int = 24, scale: int = 3) -> Image.Image:
    """降采样 + 颜色量化 + NEAREST 放大"""
    img = img.convert("RGBA")

    # 1. 降采样
    ratio = target_w / img.width
    target_h = max(1, round(img.height * ratio))
    small = img.resize((target_w, target_h), Image.LANCZOS)

    # 2. Alpha 阈值化（干净轮廓）
    alpha = small.split()[3].point(lambda a: 255 if a > 128 else 0)

    # 3. 颜色量化（只对不透明区域）
    rgb = small.convert("RGB")
    quantized = rgb.quantize(
        colors=colors, method=Image.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE
    ).convert("RGB")
    small = Image.merge("RGBA", (*quantized.split(), alpha))

    # 4. NEAREST 放大（像素块）
    return small.resize((target_w * scale, target_h * scale), Image.NEAREST)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else SOURCE
    dst = sys.argv[2] if len(sys.argv) > 2 else OUTPUT
    target_w = int(sys.argv[3]) if len(sys.argv) > 3 else 56
    colors = int(sys.argv[4]) if len(sys.argv) > 4 else 24
    scale = int(sys.argv[5]) if len(sys.argv) > 5 else 3

    img = Image.open(src)
    print(f"原图: {img.size}")

    # 抠图
    cut = remove_background(img)
    # 统计前景占比
    a = np.array(cut.split()[3])
    print(f"抠图后前景占比: {(a > 128).mean():.1%}")

    # 裁剪
    cropped = crop_to_content(cut)
    print(f"裁剪后: {cropped.size}")

    # 像素化
    result = to_pixel_art(cropped, target_w, colors, scale)
    result.save(dst)
    print(f"✅ 转换完成 -> {dst} ({result.size}, 基准 {target_w}px, {colors} 色, {scale}x 放大)")


if __name__ == "__main__":
    main()
