# ![pyzxing](https://raw.githubusercontent.com/ChenjieXu/pyzxing/master/docs/_static/pyzxing.svg)

[简体中文](https://github.com/ChenjieXu/pyzxing/blob/master/README_CN.md) | [English](https://github.com/ChenjieXu/pyzxing)

[![CI](https://github.com/ChenjieXu/pyzxing/actions/workflows/ci-cd.yml/badge.svg?branch=master)](https://github.com/ChenjieXu/pyzxing/actions/workflows/ci-cd.yml)
[![Documentation](https://readthedocs.org/projects/pyzxing/badge/?version=latest)](https://pyzxing.readthedocs.io/en/latest/)
[![PyPI](https://img.shields.io/pypi/v/pyzxing)](https://pypi.org/project/pyzxing/)
[![Python](https://img.shields.io/pypi/pyversions/pyzxing)](https://pypi.org/project/pyzxing/)
[![Conda-forge](https://img.shields.io/conda/vn/conda-forge/pyzxing)](https://anaconda.org/conda-forge/pyzxing)
[![Coverage](https://codecov.io/gh/ChenjieXu/pyzxing/graph/badge.svg?branch=master)](https://codecov.io/gh/ChenjieXu/pyzxing)
[![Downloads](https://img.shields.io/pypi/dm/pyzxing)](https://pypistats.org/packages/pyzxing)
[![License](https://img.shields.io/github/license/ChenjieXu/pyzxing)](https://github.com/ChenjieXu/pyzxing/blob/master/LICENSE)

用 Python 调用 [ZXing](https://github.com/zxing/zxing) 识别条码和二维码。
可以读取一张快递面单、批量扫描文件夹，或逐帧处理相机图像。
结果包含文本、二进制数据段、定位点和方向信息。

**版本选择**　[正式版 1.2.2](https://github.com/ChenjieXu/pyzxing/releases/tag/v1.2.2)
使用 ZXing 3.5.4。**1.3.0 源码预览版**使用 ZXing 3.6.0，新增命令行工具、常驻 Java 会话和可选的二维码重试。
要使用这些新功能，请先[构建预览版](#构建-13-预览版)。

## 识别第一张条码

正式版适用于 Linux、macOS 和 Windows。请准备 Python 3.8–3.14 和 Java 17 或更高版本。

```bash
java -version
python -m pip install pyzxing
```

首次解码时，程序会下载并校验配套的 Java Runner。如果使用 conda-forge，也可以直接运行
`conda install -c conda-forge pyzxing`。

将[示例条码 code39.png](https://raw.githubusercontent.com/ChenjieXu/pyzxing/v1.2.2/src/resources/code39.png)
保存到当前工作目录。如果在源码根目录运行，下面的示例会直接使用仓库里的图片。

```python
from pathlib import Path
from pyzxing import BarCodeReader

reader = BarCodeReader()
sample = Path("src/resources/code39.png")
for item in reader.decode(sample if sample.exists() else "code39.png"):
    if "text" in item:
        print(item["format"].decode("ascii"), item["text"])
    else:
        print("未识别到条码")
```

预期输出为 `CODE_39 TEST-SHEET`。图片中没有可读条码时，结果列表里仍有一个只含
`filename` 的字典，因此应先检查 `"text"` 字段。路径不存在或通配符没有匹配到文件时，
会抛出 `FileNotFoundError`。

## 选择输入方式

| 输入 | 调用方式 | 说明 |
| --- | --- | --- |
| 单张图片 | `reader.decode("label.png")` | 默认查找图中的多个条码。 |
| 文件夹 | `reader.decode("images/*.png")` | 按路径排序，将所有结果合并为一个列表。 |
| NumPy 数组 | `reader.decode_array(frame)` | 需要 OpenCV，会写入临时 PNG。 |
| PNG 或 JPEG 字节 | `stream.decode_bytes(data)` | 1.3 会话，直接在内存中读取。 |
| 相机画面 | `stream.decode_array(frame)` | 1.3 会话，接收 uint8 灰度或 RGB 图像。 |

已知码制时，可以用 `possible_formats=["QR_CODE", "DATA_MATRIX"]` 缩小识别范围。
读取二维码中的原始字节段请使用 `byte_segments`。为兼容旧版本保留的 `raw` 字段存放的是
`text` 的 UTF-8 编码。

## 构建 1.3 预览版

安装 JDK 17，在 1.3 源码根目录执行下面的命令。Windows 用户请将 `./mvnw` 换成 `.\mvnw.cmd`。

```bash
python -m pip install -e .
./mvnw -f java-runner/pom.xml clean verify
python -m pyzxing doctor
python -m pyzxing decode src/resources/code39.png
```

预览版需要本地构建的 Runner。按上述步骤以可编辑模式安装后，pyzxing 会自动查找 Maven 构建的 JAR。
在其他环境部署时，向 `BarCodeReader` 传入 `jar_path`，或在命令行指定 `--jar-path`。
正式版 1.2.2 的 JAR 只支持单次解码。

### 从一张照片读出七个条码

```bash
python -m pyzxing decode src/resources/multibarcodes.jpg --json
```

每条青色线段连接一个 Code 39 条码返回的两个定位点（`points`）。
图中七个结果按条码在照片中的位置从上到下排列，实际返回顺序可能不同。

![七个 Code 39 条码及其对应的识别结果](https://raw.githubusercontent.com/ChenjieXu/pyzxing/master/docs/_static/scan-example.svg)

### 连续扫码，复用同一个 JVM

```python
from pathlib import Path
from pyzxing import BarCodeReader

with BarCodeReader(timeout=5).session() as stream:
    for image in sorted(Path("src/resources").glob("code*.png")):
        for item in stream.decode_bytes(image.read_bytes()):
            print(image.name, item.get("text", "未识别到条码"))
```

把循环放在 `with` 内部，同一会话会逐个处理请求，退出时关闭 Java 进程。
会话可直接接收原始像素，无需 OpenCV 和临时文件。发生超时后，请重新创建会话。

### 识别白边完整的单个二维码

```bash
python -m pyzxing decode tests/resources/issue-38/4598.png --format QR_CODE --auto-retry
```

示例会输出 `4598`。在 Python 里使用 `auto_retry=True`，首次未识别到条码时，
程序会改用全局阈值，按单个纯二维码再试一次。这对光照均匀、对比度低的图像尤其有用。重试成功后，`item["metadata"]["pure_qr_retry"]`
为 `True`。该选项适合四周留白完整、背景干净的单码图，普通相机画面建议保持默认关闭。

## 示例与文档

- [评测识别率和延迟](https://pyzxing.readthedocs.io/en/latest/benchmarks.html)，支持仓库样本和自行标注的现场图片。
- [安装与环境](https://pyzxing.readthedocs.io/en/latest/installation.html) · [用法与解码参数](https://pyzxing.readthedocs.io/en/latest/usage.html) · [结果字段](https://pyzxing.readthedocs.io/en/latest/results.html)
- [API 参考](https://pyzxing.readthedocs.io/en/latest/api.html) · [部署与打包](https://pyzxing.readthedocs.io/en/latest/deployment.html) · [故障排查](https://pyzxing.readthedocs.io/en/latest/troubleshooting.html)
- 如需实时预览，请安装 `opencv-python`，在源码根目录运行 `python -m scripts.webcam_demo --session --interval 0`，按 `q` 或 Esc 退出。

## 参与开发

运行 `python -m pip install -e ".[dev]"` 安装开发工具，构建 Runner 后执行
`python -m pytest tests/`。更多说明见[贡献指南](https://github.com/ChenjieXu/pyzxing/blob/master/CONTRIBUTING.md)
和[开发文档](https://pyzxing.readthedocs.io/en/latest/development.html)。

[问题反馈](https://github.com/ChenjieXu/pyzxing/issues) · [安全报告](https://github.com/ChenjieXu/pyzxing/blob/master/SECURITY.md) · [更新日志](https://github.com/ChenjieXu/pyzxing/blob/master/CHANGELOG.md) · [发布版本](https://github.com/ChenjieXu/pyzxing/releases) · [MIT 许可证](https://github.com/ChenjieXu/pyzxing/blob/master/LICENSE)
