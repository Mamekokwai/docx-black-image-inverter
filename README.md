# Docx Black Image Inverter

将 Word 文档中大面积黑底图片自动反相（Lab 色彩空间检测）。

## 原理

1. 解包 `.docx`（本质是 ZIP 压缩包）
2. 遍历 `word/media/` 下所有图片
3. 每张图转换到 **CIE Lab 色彩空间**，统计 L 通道（亮度）分布
4. 若超过 50% 的像素 L &lt; 50（Lab 标准 0–100，在 Pillow 映射为 128/255），判定为 **黑底图片**
5. 对黑底图执行 RGB 反相（255 − pixel），保留透明通道
6. 重新打包为 `.docx`

## 快速使用

### 方式一：拖拽到 exe（Windows）

把 `.docx` 文件拖到 `InvertBlackImages.exe` 上，自动在同目录生成 `xxx_反相.docx`。

### 方式二：命令行

```bash
# 安装依赖
pip install -r requirements.txt

# 处理单个文件
python invert_black_images.py 文档.docx

# 指定输出
python invert_black_images.py 文档.docx 输出.docx

# 仅检测，不修改
python invert_black_images.py 文档.docx --dry-run

# 批量处理当前目录所有 .docx
python invert_black_images.py .
```

### 方式三：自行打包

```bash
pip install pyinstaller
pyinstaller --onefile --console --clean --name "InvertBlackImages" invert_black_images.py
cd dist/
```

## 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--l-threshold` | `128` | Lab L 通道阈值（Pillow 映射 0–255，128 ≈ Lab 标准 L=50） |
| `--coverage` | `0.5` | 黑底像素占比超过此值即触发反相 |
| `--dry-run` | 关闭 | 仅检测并输出结果，不修改文件 |
| `--overwrite` | 关闭 | 直接覆盖原文件（慎用） |
| `--no-pause` | 关闭 | exe/拖拽模式下处理完不暂停 |

## 依赖

- Python ≥ 3.10
- Pillow
- NumPy

## License

MIT
