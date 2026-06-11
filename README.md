# Docx Black Image Inverter · Word 黑底反相工具

> 帮同学打印课件时，大面积黑底的截图/示意图既浪费油墨又影响阅读——这个工具自动检测并反相这类图片，省墨、提升打印质量。

> Flip dark-background images in Word documents — saves ink and improves print readability.

## 动机 / Motivation

打印老师发的 Word 课件时，经常遇到大面积黑底的截图（代码编辑器截图、终端截图、深色模式示意图等），打印出来黑乎乎一坨，费墨又看不清。这个工具用 **Lab 色彩空间** 精准判断哪些图是黑底的，然后自动反相成白底，打印出来干干净净。

When printing classmates' Word handouts, dark-background images (code editor screenshots, terminal captures, dark-mode diagrams) waste ink and look terrible on paper. This tool detects them via **Lab color space** and inverts them to light backgrounds automatically.

## 原理 / How It Works

1. 解包 `.docx`（本质是 ZIP 压缩包）/ Unpack `.docx` (it's just a ZIP)
2. 遍历 `word/media/` 下所有图片 / Scan all images under `word/media/`
3. 每张图转换到 **CIE Lab 色彩空间**，统计 L 通道分布 / Convert each image to **CIE Lab** and analyze L (Lightness) channel
4. 若 **>50% 像素 L < 50**（Lab 标准 0–100），判定为黑底 / If **>50% pixels L < 50**, it's black-dominant
5. 黑底图执行 RGB 反相（255 − pixel），保留透明通道 / Invert black-dominant images in RGB, preserving alpha
6. 重新打包为 `.docx` / Repackage

## 快速使用 / Quick Start

### 拖拽到 exe（Windows）

下载 [Release](https://github.com/Mamekokwai/docx-black-image-inverter/releases) 里的 `InvertBlackImages.exe`，把 `.docx` 文件直接拖上去，同目录自动生成 `xxx_反相.docx`。

Drag `.docx` files onto `InvertBlackImages.exe` → `xxx_反相.docx` appears in the same folder.

### 命令行 / CLI

```bash
pip install -r requirements.txt

python invert_black_images.py 文档.docx           # 单个文件
python invert_black_images.py 文档.docx 输出.docx # 指定输出
python invert_black_images.py .                   # 批量处理当前目录
python invert_black_images.py 文档.docx --dry-run # 仅检测不修改
```

### 自行打包 / Build exe

```bash
pip install pyinstaller
pyinstaller --onefile --console --clean --name "InvertBlackImages" invert_black_images.py
```

## 参数 / Options

| 参数 | 默认 | 说明 |
|------|------|------|
| `--l-threshold` | `128` | Lab L 阈值（Pillow 0–255，128 ≈ 标准 L=50） |
| `--coverage` | `0.5` | 黑底像素占比，超过即触发反相 |
| `--dry-run` | 关 | 仅检测，不修改文件 |
| `--overwrite` | 关 | 直接覆盖原文件（慎用） |
| `--no-pause` | 关 | exe 模式处理完不暂停 |

## 依赖 / Dependencies

- Python ≥ 3.10
- Pillow
- NumPy

## License

MIT
