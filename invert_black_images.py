"""
对 .docx 文件中的图片进行黑底检测与反相处理。

检测逻辑：
  - 将图片从 RGB 转换到 CIE Lab 色彩空间
  - 统计 L 通道 (亮度) 低于阈值的像素占比
  - 若超过 50% 的像素 L < 50(Lab 标准 0-100)，判定为「黑底图片」
  - 对黑底图片执行 RGB 反相 (255 - pixel)

用法：
  python invert_black_images.py <input.docx> [output.docx]
  python invert_black_images.py .                     # 批量处理当前目录所有 .docx
  python invert_black_images.py input.docx --dry-run  # 仅检测，不修改
"""

import io
import os
import sys
import tempfile
import shutil
import zipfile

# Windows GBK 终端兼容 UTF-8 字符
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from pathlib import Path
from argparse import ArgumentParser

import numpy as np
from PIL import Image, ImageOps

# ---------------------------------------------------------------------------
# Lab 色彩空间参数
# ---------------------------------------------------------------------------
# CIE Lab 标准 L 范围 0-100, 映射到 Pillow LAB 模式的 0-255
# L=50 (Lab标准) <-> L=127.5 (Pillow), 取 128 作为阈值
L_THRESHOLD = 128       # Pillow LAB 模式下对应 Lab 标准 L≈50
COVERAGE_THRESHOLD = 0.5  # 黑底像素占比超过此值即判定为黑底图

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".tif", ".webp"}


def is_black_dominant(image_path: Path) -> tuple[bool, float]:
    """
    检测图片是否大面积黑底 (Lab 色彩空间).

    Returns:
        (is_black, black_ratio) — 是否判定为黑底, 以及 L<阈值的像素占比
    """
    img = Image.open(image_path)

    # 统一转 RGB（处理 RGBA / P / 灰度等格式）
    if img.mode in ("RGBA", "P", "LA", "PA"):
        img = img.convert("RGBA")
        # 分离 alpha 通道，只对 RGB 部分做检测
        r, g, b, a = img.split()
        img = Image.merge("RGB", (r, g, b))
    elif img.mode != "RGB":
        img = img.convert("RGB")

    # RGB -> CIE Lab
    img_lab = img.convert("LAB")
    l_channel = np.array(img_lab.getchannel("L"), dtype=np.float64)

    total = l_channel.size
    black_count = int(np.sum(l_channel < L_THRESHOLD))
    ratio = black_count / total

    return ratio > COVERAGE_THRESHOLD, ratio


def invert_image_pillow(img: Image.Image) -> Image.Image:
    """对 RGB/RGBA 图片进行反相，保留 alpha 通道不变。"""
    if img.mode == "RGBA":
        r, g, b, a = img.split()
        r_inv = ImageOps.invert(r)
        g_inv = ImageOps.invert(g)
        b_inv = ImageOps.invert(b)
        return Image.merge("RGBA", (r_inv, g_inv, b_inv, a))
    elif img.mode == "RGB":
        return ImageOps.invert(img)
    else:
        return ImageOps.invert(img.convert("RGB"))


def process_image(image_path: Path, dry_run: bool = False) -> bool:
    """
    处理单张图片：检测 → (可选) 反相覆盖原文件.

    Returns:
        True 如果图片被处理（反相了），否则 False
    """
    is_black, ratio = is_black_dominant(image_path)
    label = "BLACK" if is_black else "normal"
    print(f"  {image_path.name}: L<{L_THRESHOLD} 占比 {ratio:6.1%} → {label}")

    if is_black and not dry_run:
        img = Image.open(image_path)
        inverted = invert_image_pillow(img)
        # 保留原格式和质量
        inverted.save(image_path, quality=95)
        print(f"    [OK] 已反相")
        return True
    elif is_black and dry_run:
        print(f"    [DRY-RUN] 满足反相条件，但未修改")
        return False
    return False


def process_docx(input_path: str | Path, output_path: str | Path | None = None,
                 dry_run: bool = False, overwrite: bool = False):
    """
    处理单个 .docx 文件.

    原理：.docx 本质是 ZIP 压缩包，解压 → 处理 word/media/ 下图片 → 重新打包。
    """
    input_path = Path(input_path)

    if overwrite:
        output_path = input_path
    elif output_path is None:
        stem = input_path.stem
        output_path = input_path.with_stem(f"{stem}_反相")
    else:
        output_path = Path(output_path)

    extract_dir = Path(tempfile.mkdtemp())

    try:
        # 1. 解压 docx
        with zipfile.ZipFile(input_path, "r") as z:
            z.extractall(extract_dir)

        # 2. 扫描图片
        media_dir = extract_dir / "word" / "media"
        if not media_dir.is_dir():
            print(f"[SKIP] {input_path.name}: 没有找到 word/media/ 目录")
            return

        image_files = [f for f in media_dir.iterdir()
                       if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS]

        if not image_files:
            print(f"[SKIP] {input_path.name}: word/media/ 下无图片")
            return

        print(f"\n{'='*60}")
        print(f"处理: {input_path.name}  ({len(image_files)} 张图片)")
        print(f"{'='*60}")

        inverted_count = 0
        for img_path in sorted(image_files):
            if process_image(img_path, dry_run=dry_run):
                inverted_count += 1

        # 3. 重新打包
        if not dry_run:
            # 确保输出目录存在
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zout:
                for root, _dirs, files in os.walk(extract_dir):
                    for fname in files:
                        fp = Path(root) / fname
                        arcname = str(fp.relative_to(extract_dir)).replace("\\", "/")
                        zout.write(fp, arcname)

            print(f"结果: {output_path}  ({inverted_count} 张已反相)")

            if overwrite:
                # 替换原文件
                shutil.move(str(output_path), str(input_path))
                print(f"已覆盖原文件: {input_path}")
        else:
            print(f"[DRY-RUN] 共 {inverted_count} 张图片满足反相条件，未修改文件")

    finally:
        shutil.rmtree(extract_dir, ignore_errors=True)


def batch_process(dir_path: Path, dry_run: bool = False):
    """批量处理目录下所有 .docx 文件。"""
    docx_files = sorted(dir_path.glob("*.docx"))
    # 排除已生成的 _反相 文件
    docx_files = [f for f in docx_files if "_反相" not in f.stem and not f.stem.startswith("~")]
    if not docx_files:
        print(f"在 {dir_path} 下没有找到 .docx 文件")
        return

    print(f"找到 {len(docx_files)} 个 .docx 文件")
    for f in docx_files:
        process_docx(f, dry_run=dry_run)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = ArgumentParser(
        description="检测 Word 文档中的黑底图片 (Lab 色彩空间) 并反相"
    )
    parser.add_argument(
        "input", type=str,
        help="输入 .docx 文件路径，或 . 表示当前目录（批量处理）"
    )
    parser.add_argument(
        "output", type=str, nargs="?", default=None,
        help="输出路径，默认在原文件名后加 _反相"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="仅检测并输出结果，不实际修改文件"
    )
    parser.add_argument(
        "--overwrite", action="store_true",
        help="直接覆盖原文件（慎用）"
    )
    parser.add_argument(
        "--l-threshold", type=int, default=128,
        help=f"Lab L 通道阈值 (Pillow 映射 0-255), 默认 {L_THRESHOLD} (≈Lab标准50)"
    )
    parser.add_argument(
        "--coverage", type=float, default=0.5,
        help=f"黑底像素占比阈值, 默认 {COVERAGE_THRESHOLD}"
    )
    parser.add_argument(
        "--no-pause", action="store_true",
        help="处理完成后不暂停（exe/拖拽模式默认暂停等待按键）"
    )

    args = parser.parse_args()

    # 更新模块级阈值常量
    import __main__
    __main__.L_THRESHOLD = args.l_threshold
    __main__.COVERAGE_THRESHOLD = args.coverage

    # ---------------------------------------------------------------
    # 拖拽模式：从 sys.argv 提取所有真实 .docx 路径，逐个处理
    # ---------------------------------------------------------------
    raw_paths = [a for a in sys.argv[1:] if not a.startswith("-")]
    docx_files = [Path(a) for a in raw_paths
                  if Path(a).suffix.lower() == ".docx" and Path(a).exists()]

    if args.input == ".":
        batch_process(Path.cwd(), dry_run=args.dry_run)
    elif docx_files:
        print(f"\n拖拽模式: 共 {len(docx_files)} 个文件\n")
        for i, fp in enumerate(docx_files, 1):
            print(f"[{i}/{len(docx_files)}]")
            process_docx(fp, dry_run=args.dry_run, overwrite=args.overwrite)
    elif not (input_path := Path(args.input)).exists():
        print(f"错误: 文件不存在 — {input_path}")
        sys.exit(1)
    elif input_path.suffix.lower() != ".docx":
        print(f"错误: 不是 .docx 文件 — {input_path}")
        sys.exit(1)
    else:
        process_docx(input_path, args.output, dry_run=args.dry_run,
                     overwrite=args.overwrite)

    # exe / 拖拽模式下默认暂停，方便查看结果
    if not args.no_pause:
        is_frozen = getattr(sys, "frozen", False)
        if is_frozen or docx_files:
            print("\n按 Enter 键退出...", end="", flush=True)
            input()


if __name__ == "__main__":
    main()
