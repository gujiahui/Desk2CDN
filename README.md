# 图片视频整理工具（七牛云版）

一款用于批量处理压缩包或文件夹中的图片和视频文件，并自动上传到七牛云CDN的工具。

## 功能特性

- **多格式支持**：支持解压 ZIP、7z、RAR、tar、gz 等多种压缩格式
- **智能分类**：自动识别图片、视频、图标、横幅、文档等文件类型
- **七牛云上传**：支持将图片和视频上传到七牛云CDN，图片和视频分开存储到不同Bucket
- **视频转码**：自动将视频转码为标准MP4格式（H.264编码），支持流式播放
- **Excel报表**：自动生成处理结果Excel报表，记录文件名、CDN地址、本地路径等信息
- **嵌套处理**：支持处理压缩包内的嵌套压缩包
- **便携运行**：打包后可在无Python环境的Windows电脑上直接运行

## 文件类型分类规则

| 类型 | 判断规则 |
|------|----------|
| 视频 | 文件扩展名匹配 `.mp4`, `.mov`, `.avi`, `.wmv`, `.flv`, `.webm`, `.mkv` |
| 横幅 | 文件名包含 `banner`, `cover`, `header`, `top`, `slide` |
| 图标 | 文件名包含 `icon`, `logo`, `avatar`, `favicon`, `ico`，或图片长宽一致且尺寸较小 |
| 图片 | 其他图片格式文件 |

## 环境要求

### Python运行方式
- Python 3.8+
- 依赖包：`qiniu`, `openpyxl`, `pillow`

### 打包运行方式
- Windows 7/8/10/11（无需安装Python）
- 内置7-Zip便携版，支持所有压缩格式

## 安装与配置

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置七牛云

编辑 `main.py`，修改以下配置项：

```python
# 七牛云配置（可根据需要修改）
QINIU_ACCESS_KEY = "your_access_key"           # 替换为你的Access Key
QINIU_SECRET_KEY = "your_secret_key"           # 替换为你的Secret Key
QINIU_BUCKET_NAME = "your_image_bucket"        # 图片存储Bucket
QINIU_BUCKET_NAME_VIDEO = "your_video_bucket"  # 视频存储Bucket
QINIU_CDN_DOMAIN = "http://your-cdn-domain.com"        # 图片CDN域名
QINIU_CDN_DOMAIN_VIDEO = "http://your-video-cdn.com"   # 视频CDN域名
```

### 3. 打包成EXE（可选）

运行打包脚本：

```bash
.\build.bat
```

打包完成后，`dist` 目录下会生成 `七牛云上传工具.exe`。

## 使用方法

### Python运行

```bash
python main.py
```

### EXE运行

直接双击 `七牛云上传工具.exe`。

### 操作步骤

1. 启动程序后，会弹出对话框询问是否启用七牛云上传
2. 选择输入类型：
   - **是**：选择压缩包文件（支持多选）
   - **否**：选择文件夹
3. 程序会自动解压（如果是压缩包）、分类、上传文件
4. 处理完成后，会在输入文件/文件夹的同级目录生成：
   - `output_时间戳/`：处理后的文件本地存储目录
   - `result_时间戳.xlsx`：处理结果Excel报表

## 目录结构

```
Desk2CDN/
├── main.py              # 主程序文件
├── requirements.txt     # Python依赖列表
├── build.bat            # 打包脚本
├── 7z.exe               # 内置7-Zip便携版
├── README.md            # 项目说明文档
└── .gitignore           # Git忽略配置
```

## 输出文件说明

### Excel报表字段

| 字段 | 说明 |
|------|------|
| 序号 | 文件序号 |
| 文件名 | 原始文件名 |
| CDN地址 | 七牛云CDN地址（未启用上传时为本地路径） |
| 本地路径 | 文件本地存储路径 |
| 类型 | 文件类型（图片/视频/图标/横幅/文档） |

### 本地存储目录结构

```
output_时间戳/
├── autoUpload/
│   └── game/
│       ├── image/       # 图片文件
│       ├── icon/        # 图标文件
│       ├── banner/      # 横幅文件
│       └── video/       # 视频文件
```

## 注意事项

1. **密钥安全**：请妥善保管七牛云的 Access Key 和 Secret Key，不要提交到代码仓库
2. **网络要求**：启用七牛云上传时需要网络连接
3. **存储费用**：使用七牛云CDN会产生存储和流量费用，请合理使用
4. **视频转码**：视频上传后会自动转码，转码需要一定时间，请耐心等待

## 许可证

MIT License
