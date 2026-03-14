# Document Content Extractor for RAG

纯Python轻量级文档内容提取工具，用于从Office文档和网页URL提取文本内容构建RAG知识库。

## 支持格式

- **Word**: `.docx` `.docm`
- **PowerPoint**: `.pptx` `.ppsx`
- **Excel**: `.xlsx` `.xlsm`
- **Markdown**: `.md` `.markdown`
- **网页**: `http://` `https://` (支持Cookie访问私有文档如钉钉文档、语雀等)

## 安装

```bash
cd tools/office_extractor
pip install -r requirements.txt
```

## 使用

### 提取单个文件

从项目根目录（memory 目录）运行：

```bash
python -m tools.office_extractor.cli extract-file input.docx output.txt
```

或者直接运行脚本：

```bash
python tools/office_extractor/cli.py extract-file input.docx output.txt
```

### 提取URL

```bash
# 公开网页
python -m tools.office_extractor.cli extract-url "https://example.com/article" output.txt

# 需要登录的私有文档（保存浏览器cookie到文件）
python -m tools.office_extractor.cli extract-url --cookie cookie.txt "https://alidocs.dingtalk.com/..." output.txt
```

Cookie文件格式就是从浏览器复制出来的原始cookie字符串，例如:
```
cookie1=value1; cookie2=value2;
```

### 批量提取目录

```bash
# 输出为拆分的txt文件，保持原目录结构
python -m tools.office_extractor.cli extract-dir ./my-documents ./output --format txt

# 输出为JSON Lines文件，便于直接导入RAG系统
python -m tools.office_extractor.cli extract-dir ./my-documents index.jsonl --format jsonl
```

**注意：** 从项目根目录（memory 目录）运行，或者将 `tools` 目录添加到 `PYTHONPATH` 环境变量。

JSON Lines格式每行一个文档:
```json
{"file_path": "relative/path/doc.docx", "full_path": "/absolute/path/doc.docx", "content": "提取的文本内容..."}
```

## Markdown 转 PDF

支持将 Markdown 文件转换为美观的 PDF 文档，支持中文、表格、自定义样式。

### 转换单个文件

```bash
# 使用默认样式
python -m tools.office_extractor.cli md-to-pdf input.md output.pdf

# 使用自定义 CSS
python -m tools.office_extractor.cli md-to-pdf input.md output.pdf --css my-style.css
```

### 批量转换目录

```bash
python -m tools.office_extractor.cli md-to-pdf-dir ./markdown ./pdfs
```

### Python API

```python
from tools.office_extractor.converter import MarkdownPdfConverter

# 使用默认 CSS
converter = MarkdownPdfConverter()
# 自定义 CSS
# converter = MarkdownPdfConverter("my-style.css")
success = converter.convert("input.md", "output.pdf")
```

**特性：**
- 自动中文支持，优先使用系统中文字体
- 表格自动适应页面宽度，表头居中，隔行变色更清晰
- 支持标题层级、代码块、引用块、列表等标准 Markdown 格式
- 支持通过内嵌 HTML/CSS 自定义字体大小、颜色、背景色

## Python API

```python
from tools.office_extractor.extractor import DocxExtractor, PptxExtractor, XlsxExtractor, WebExtractor, ExtractorFactory

# 提取docx
extractor = DocxExtractor()
text = extractor.extract("document.docx")

# 提取pptx
extractor = PptxExtractor()
text = extractor.extract("presentation.pptx")

# 提取xlsx
extractor = XlsxExtractor()
text = extractor.extract("spreadsheet.xlsx")

# 提取md
extractor = MarkdownExtractor()
text = extractor.extract("document.md")

# 提取网页
extractor = WebExtractor(cookie_file="cookie.txt")
text = extractor.extract("https://example.com/doc")

# 使用工厂自动根据文件扩展名选择提取器
extractor = ExtractorFactory.get_extractor("document.docx")
if extractor:
    text = extractor.extract("document.docx")
```

## 说明

- 只提取文本内容，不提取图片、图表、嵌入对象
- 对于RAG文本检索，这已经足够了
- 保持简单，纯Python无外部依赖
