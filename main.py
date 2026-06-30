# -*- coding: utf-8 -*-
import os
import sys
import zipfile
import shutil
import uuid
import subprocess
from datetime import datetime
from tkinter import Tk, filedialog, messagebox
from pathlib import Path

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
except ImportError:
    print("正在安装依赖...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "openpyxl"])
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

try:
    from PIL import Image
except ImportError:
    print("正在安装PIL...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pillow"])

# 七牛云配置（可根据需要修改）
QINIU_ACCESS_KEY = "ak"
QINIU_SECRET_KEY = "sk"
QINIU_BUCKET_NAME = "bucket1"          # 图片bucket
QINIU_BUCKET_NAME_VIDEO = "bucket2"    # 视频bucket
QINIU_CDN_DOMAIN = "http://cdn1.domain.com"
QINIU_CDN_DOMAIN_VIDEO = "http://cdn2.domain.com"

try:
    import qiniu
except ImportError:
    print("正在安装七牛云SDK...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "qiniu"])
    import qiniu

IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.tiff')
VIDEO_EXTENSIONS = ('.mp4', '.mov', '.avi', '.wmv', '.flv', '.webm', '.mkv')
ARCHIVE_EXTENSIONS = ('.zip', '.7z', '.rar', '.tar', '.gz')

OUTPUT_PATHS = {
    'image': 'autoUpload/game/image',
    'icon': 'autoUpload/game/icon',
    'banner': 'autoUpload/game/banner',
    'video': 'autoUpload/game/video'
}

def get_content_type(file_path):
    """根据文件扩展名获取正确的Content-Type"""
    ext = os.path.splitext(file_path)[1].lower()
    content_types = {
        '.mp4': 'video/mp4',
        '.mov': 'video/quicktime',
        '.avi': 'video/x-msvideo',
        '.wmv': 'video/x-ms-wmv',
        '.flv': 'video/x-flv',
        '.webm': 'video/webm',
        '.mkv': 'video/x-matroska',
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.bmp': 'image/bmp',
        '.webp': 'image/webp',
        '.tiff': 'image/tiff'
    }
    return content_types.get(ext, 'application/octet-stream')

def is_video_file(file_path):
    """判断是否为视频文件"""
    video_extensions = ('.mp4', '.mov', '.avi', '.wmv', '.flv', '.webm', '.mkv')
    return os.path.splitext(file_path)[1].lower() in video_extensions

def upload_to_qiniu(local_file_path, remote_path, access_key, secret_key, bucket_name):
    """上传文件到七牛云，设置正确的Content-Type并对视频进行持久化转码"""
    try:
        auth = qiniu.Auth(access_key, secret_key)
        
        # 获取文件的Content-Type
        content_type = get_content_type(local_file_path)
        
        # 设置上传策略
        policy = {
            'mime_type': content_type,
        }
        
        # 如果是视频文件，添加持久化转码处理
        if is_video_file(local_file_path):
            # 视频转码为标准MP4格式（H.264编码），支持流式播放
            policy['persistentOps'] = f'avthumb/mp4/s/640x360/vb/1.25m'
            policy['persistentNotifyUrl'] = ''  # 可以设置回调URL
            policy['persistentPipeline'] = 'default'  # 使用默认队列
        
        token = auth.upload_token(bucket_name, remote_path, 3600, policy)
        
        ret, info = qiniu.put_file(token, remote_path, local_file_path)
        
        if info.status_code == 200:
            return True, ret.get('key', remote_path)
        else:
            return False, f"上传失败: {info}"
    except Exception as e:
        return False, str(e)

def find_7z_executable():
    """查找7-Zip可执行文件，优先使用内置版本"""
    # 首先检查当前目录或程序目录下的7z.exe（打包时会包含）
    current_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    bundled_7z = os.path.join(current_dir, '7z.exe')
    
    if os.path.exists(bundled_7z):
        return bundled_7z
    
    # 常见安装路径
    common_paths = [
        r'C:\Program Files\7-Zip\7z.exe',
        r'C:\Program Files (x86)\7-Zip\7z.exe',
        r'C:\7-Zip\7z.exe',
        r'D:\Program Files\7-Zip\7z.exe',
        r'D:\Program Files (x86)\7-Zip\7z.exe',
        r'C:\Programs\7-Zip\7z.exe',
        r'C:\Program Files\7Zip\7z.exe',
        r'C:\Program Files (x86)\7Zip\7z.exe',
    ]
    
    # 检查常见路径
    for path in common_paths:
        if os.path.exists(path):
            return path
    
    # 检查系统PATH环境变量
    path_env = os.getenv('PATH', '')
    for path_dir in path_env.split(';'):
        if path_dir.strip():
            candidate = os.path.join(path_dir.strip(), '7z.exe')
            if os.path.exists(candidate):
                return candidate
    
    # 检查注册表（Windows）
    try:
        import winreg
        # 64位系统
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                               r'SOFTWARE\7-Zip', 0, winreg.KEY_READ)
            path, _ = winreg.QueryValueEx(key, "Path")
            winreg.CloseKey(key)
            full_path = os.path.join(path, '7z.exe')
            if os.path.exists(full_path):
                return full_path
        except Exception:
            pass
        
        # 32位系统或32位程序
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                               r'SOFTWARE\Wow6432Node\7-Zip', 0, winreg.KEY_READ)
            path, _ = winreg.QueryValueEx(key, "Path")
            winreg.CloseKey(key)
            full_path = os.path.join(path, '7z.exe')
            if os.path.exists(full_path):
                return full_path
        except Exception:
            pass
    except ImportError:
        pass
    
    # 最后尝试通过命令行查找
    try:
        result = subprocess.run(['where', '7z.exe'], capture_output=True, 
                               encoding='utf-8', timeout=10)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip().split('\n')[0]
    except Exception:
        pass
    
    return None

def download_and_install_7z():
    """自动下载并安装7-Zip"""
    import urllib.request
    import zipfile
    
    print("正在自动下载7-Zip...")
    
    try:
        # 7-Zip下载地址（64位）
        url = "https://www.7-zip.org/a/7z2301-x64.msi"
        msi_path = os.path.join(os.getenv('TEMP'), "7z2301-x64.msi")
        
        # 下载安装包
        print(f"正在下载: {url}")
        urllib.request.urlretrieve(url, msi_path)
        print(f"下载完成: {msi_path}")
        
        # 静默安装
        print("正在安装7-Zip...")
        result = subprocess.run(
            ["msiexec", "/i", msi_path, "/qn", "/norestart"],
            capture_output=True,
            encoding='utf-8',
            timeout=120
        )
        
        if result.returncode == 0:
            print("7-Zip安装成功")
            os.remove(msi_path)
            return find_7z_executable()
        else:
            print(f"7-Zip安装失败: {result.stderr}")
            return None
            
    except Exception as e:
        print(f"自动安装7-Zip失败: {e}")
        return None

def is_square_icon(image_path, max_size=512):
    """判断是否为图标：长宽完全一致且尺寸较小"""
    try:
        with Image.open(image_path) as img:
            width, height = img.size
            if max(width, height) <= max_size and min(width, height) >= 16:
                return width == height
        return False
    except Exception:
        return False

class FileUploader:
    """文件上传器，支持本地存储和七牛云上传，图片和视频分开存储"""
    
    def __init__(self, output_dir, base_url="http://cdn1.domain.com",
                 qiniu_enable=False, qiniu_access_key=None, qiniu_secret_key=None, 
                 qiniu_bucket=None, qiniu_bucket_video=None,
                 qiniu_cdn_domain=None, qiniu_cdn_domain_video=None):
        self.output_dir = output_dir
        self.base_url = base_url
        self.qiniu_enable = qiniu_enable
        self.qiniu_access_key = qiniu_access_key
        self.qiniu_secret_key = qiniu_secret_key
        self.qiniu_bucket = qiniu_bucket
        self.qiniu_bucket_video = qiniu_bucket_video if qiniu_bucket_video else qiniu_bucket
        self.qiniu_cdn_domain = qiniu_cdn_domain if qiniu_cdn_domain else base_url
        self.qiniu_cdn_domain_video = qiniu_cdn_domain_video if qiniu_cdn_domain_video else self.qiniu_cdn_domain
        os.makedirs(output_dir, exist_ok=True)
    
    def upload_file(self, local_file_path, file_type):
        """上传文件，支持本地存储和七牛云上传"""
        filename = os.path.basename(local_file_path)
        ext = os.path.splitext(filename)[1]
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_filename = f"{timestamp}_{uuid.uuid4().hex}{ext}"
        
        if file_type == 'video':
            relative_path = OUTPUT_PATHS['video']
        elif file_type == 'icon':
            relative_path = OUTPUT_PATHS['icon']
        elif file_type == 'banner':
            relative_path = OUTPUT_PATHS['banner']
        else:
            relative_path = OUTPUT_PATHS['image']
        
        new_relative_path = f"{relative_path}/{new_filename}"
        dest_path = os.path.join(self.output_dir, relative_path)
        os.makedirs(dest_path, exist_ok=True)
        
        full_local_path = os.path.join(dest_path, new_filename)
        shutil.copy2(local_file_path, full_local_path)
        
        # 判断是否启用七牛云上传
        if self.qiniu_enable and self.qiniu_access_key and self.qiniu_secret_key and self.qiniu_bucket:
            # 根据文件类型选择bucket
            if file_type == 'video':
                bucket = self.qiniu_bucket_video
                cdn_domain = self.qiniu_cdn_domain_video
            else:
                bucket = self.qiniu_bucket
                cdn_domain = self.qiniu_cdn_domain
            
            print(f"  正在上传到七牛云{bucket}: {new_relative_path}")
            success, result = upload_to_qiniu(
                full_local_path, 
                new_relative_path,
                self.qiniu_access_key,
                self.qiniu_secret_key,
                bucket
            )
            if success:
                cdn_url = f"{cdn_domain}/{result}"
                print(f"  七牛云上传成功: {cdn_url}")
            else:
                print(f"  七牛云上传失败，使用本地路径: {result}")
                cdn_url = f"{self.base_url}/{new_relative_path}"
        else:
            cdn_url = f"{self.base_url}/{new_relative_path}"
        
        return cdn_url, new_relative_path, full_local_path

class FileProcessor:
    def __init__(self, uploader, unified_extract_dir=None):
        self.uploader = uploader
        self.uploaded_files = []
        self.seven_zip_path = find_7z_executable()
        self.unified_extract_dir = unified_extract_dir
    
    def is_image(self, filename):
        return filename.lower().endswith(IMAGE_EXTENSIONS)
    
    def is_video(self, filename):
        return filename.lower().endswith(VIDEO_EXTENSIONS)
    
    def is_archive(self, filename):
        return filename.lower().endswith(ARCHIVE_EXTENSIONS)
    
    def is_document(self, filename):
        doc_extensions = ('.xlsx', '.xls', '.docx', '.doc', '.pdf', '.txt')
        return filename.lower().endswith(doc_extensions)
    
    def is_banner(self, filename):
        banner_keywords = ['banner', 'cover', 'header', 'top', 'slide']
        name = filename.lower()
        return any(keyword in name for keyword in banner_keywords)
    
    def get_file_type(self, filename, file_path=None):
        if self.is_video(filename):
            return 'video'
        elif self.is_banner(filename):
            return 'banner'
        elif self.is_image(filename):
            if file_path and is_square_icon(file_path):
                return 'icon'
            icon_keywords = ['icon', 'logo', 'avatar', 'favicon', 'ico']
            name = filename.lower()
            if any(keyword in name for keyword in icon_keywords):
                return 'icon'
            return 'image'
        return None
    
    def extract_zip_with_metadata(self, zip_path, extract_dir):
        """使用metadata_encoding参数解压ZIP文件"""
        os.makedirs(extract_dir, exist_ok=True)
        
        try:
            try:
                with zipfile.ZipFile(zip_path, 'r', metadata_encoding='utf-8') as zip_ref:
                    zip_ref.extractall(extract_dir)
                return True
            except Exception:
                try:
                    with zipfile.ZipFile(zip_path, 'r', metadata_encoding='gbk') as zip_ref:
                        zip_ref.extractall(extract_dir)
                    return True
                except Exception:
                    with zipfile.ZipFile(zip_path, 'r', metadata_encoding='cp437') as zip_ref:
                        zip_ref.extractall(extract_dir)
                    return True
        except Exception as e:
            print(f"解压ZIP失败: {e}")
            return False
    
    def extract_zip_fallback(self, zip_path, extract_dir):
        """备用ZIP解压方法，处理各种编码"""
        os.makedirs(extract_dir, exist_ok=True)
        
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                for info in zip_ref.infolist():
                    try:
                        filename = info.filename
                        if isinstance(filename, bytes):
                            filename = filename.decode('utf-8')
                        else:
                            raw_name = info.filename.encode('cp437')
                            filename = raw_name.decode('gbk', errors='replace')
                    except Exception:
                        filename = info.filename
                    
                    target_path = os.path.join(extract_dir, filename.replace('/', '\\'))
                    
                    if info.is_dir():
                        os.makedirs(target_path, exist_ok=True)
                    else:
                        os.makedirs(os.path.dirname(target_path), exist_ok=True)
                        with zip_ref.open(info) as source, open(target_path, 'wb') as target:
                            shutil.copyfileobj(source, target)
            return True
        except Exception as e:
            print(f"解压ZIP失败: {e}")
            return False
    
    def extract_with_7z(self, archive_path, extract_dir):
        """使用7-Zip解压压缩包"""
        if not self.seven_zip_path:
            return False
        
        os.makedirs(extract_dir, exist_ok=True)
        
        cmd = [
            self.seven_zip_path,
            'x',
            '-o' + extract_dir,
            '-scsUTF-8',
            '-sccUTF-8',
            '-y',
            archive_path
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, encoding='utf-8', timeout=300)
            if result.returncode != 0:
                print(f"7-Zip解压失败: {result.stderr}")
            return result.returncode == 0
        except Exception as e:
            print(f"7-Zip解压失败: {e}")
            return False
    
    def extract_archive(self, archive_path, extract_dir):
        """解压压缩包"""
        os.makedirs(extract_dir, exist_ok=True)
        
        ext = os.path.splitext(archive_path)[1].lower()
        
        if ext == '.zip':
            if self.seven_zip_path:
                if self.extract_with_7z(archive_path, extract_dir):
                    return True
            if sys.version_info >= (3, 11):
                return self.extract_zip_with_metadata(archive_path, extract_dir)
            else:
                return self.extract_zip_fallback(archive_path, extract_dir)
        elif self.seven_zip_path:
            return self.extract_with_7z(archive_path, extract_dir)
        else:
            print(f"未找到7-Zip，正在尝试自动安装...")
            self.seven_zip_path = download_and_install_7z()
            if self.seven_zip_path:
                print(f"7-Zip安装成功: {self.seven_zip_path}")
                return self.extract_with_7z(archive_path, extract_dir)
            else:
                print(f"错误：无法安装7-Zip，无法解压 {ext} 格式")
                return False
    
    def process_archive(self, archive_path):
        base_name = os.path.splitext(os.path.basename(archive_path))[0]
        
        if self.unified_extract_dir:
            extract_dir = os.path.join(self.unified_extract_dir, base_name)
        else:
            extract_dir = os.path.join(os.path.dirname(archive_path), f"extracted_{base_name}")
        
        print(f"正在解压: {archive_path}")
        if not self.extract_archive(archive_path, extract_dir):
            print(f"解压失败: {archive_path}")
            return [], []
        
        return self.process_directory(extract_dir)
    
    def process_directory(self, root_dir):
        print(f"正在扫描目录: {root_dir}")
        for dirpath, dirnames, filenames in os.walk(root_dir):
            for filename in filenames:
                full_path = os.path.join(dirpath, filename)
                
                file_type = self.get_file_type(filename, full_path)
                
                if file_type:
                    try:
                        cdn_url, new_filename, local_path = self.uploader.upload_file(full_path, file_type)
                        type_label = {
                            'video': '视频',
                            'icon': '图标', 
                            'banner': '横幅',
                            'image': '图片'
                        }.get(file_type, '其他')
                        self.uploaded_files.append({
                            'original_path': full_path,
                            'filename': filename,
                            'new_filename': new_filename,
                            'cdn_url': cdn_url,
                            'local_path': local_path,
                            'type': type_label
                        })
                        print(f"  已处理: {filename} -> {cdn_url}")
                    except Exception as e:
                        print(f"  处理失败 {filename}: {e}")
                
                elif self.is_archive(filename):
                    sub_archive_path = full_path
                    print(f"  发现嵌套压缩包: {filename}")
                    self.process_archive(sub_archive_path)
                
                elif self.is_document(filename):
                    type_label = {
                        '.xlsx': 'Excel',
                        '.xls': 'Excel',
                        '.docx': 'Word',
                        '.doc': 'Word',
                        '.pdf': 'PDF',
                        '.txt': '文本'
                    }.get(os.path.splitext(filename)[1].lower(), '文档')
                    
                    self.uploaded_files.append({
                        'original_path': full_path,
                        'filename': filename,
                        'new_filename': '',
                        'cdn_url': '',
                        'local_path': full_path,
                        'type': type_label
                    })
                    print(f"  已记录文档: {filename}")
        
        return self.uploaded_files, []

def create_excel(output_path, all_uploaded_files):
    """创建Excel文件，支持多sheet（每个压缩包一个sheet）"""
    wb = Workbook()
    
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    align_center = Alignment(horizontal="center")
    thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                         top=Side(style='thin'), bottom=Side(style='thin'))
    
    first_sheet = True
    
    for archive_name, uploaded_files in all_uploaded_files.items():
        if first_sheet:
            ws = wb.active
            ws.title = archive_name[:30]
            first_sheet = False
        else:
            ws = wb.create_sheet(title=archive_name[:30])
        
        ws.append(['序号', '文件名', 'CDN地址', '本地路径', '类型'])
        
        for col in ['A', 'B', 'C', 'D', 'E']:
            ws[f"{col}1"].fill = header_fill
            ws[f"{col}1"].font = header_font
            ws[f"{col}1"].alignment = align_center
        
        for i, item in enumerate(uploaded_files, 1):
            row = [i, item['filename'], item['cdn_url'], item.get('local_path', ''), item['type']]
            ws.append(row)
        
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
            for cell in row:
                cell.border = thin_border
        
        ws.column_dimensions['A'].width = 8
        ws.column_dimensions['B'].width = 40
        ws.column_dimensions['C'].width = 80
        ws.column_dimensions['D'].width = 80
        ws.column_dimensions['E'].width = 10
    
    wb.save(output_path)
    return output_path

def select_input_path():
    root = Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    
    while True:
        choice = messagebox.askquestion("选择输入", "请选择输入类型", 
                                       icon='question',
                                       detail="是：选择压缩包文件（支持多选）\n否：选择文件夹")
        root.destroy()
        
        if choice == 'yes':
            root = Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            paths = filedialog.askopenfilenames(
                title="选择压缩包文件（可多选）",
                filetypes=[("压缩包文件", "*.zip *.7z *.rar *.tar *.gz"), ("所有文件", "*.*")]
            )
            root.destroy()
            
            if paths:
                valid_paths = [p for p in paths if any(p.lower().endswith(ext) for ext in ARCHIVE_EXTENSIONS)]
                if valid_paths:
                    return ('archive', valid_paths)
                else:
                    messagebox.showerror("错误", "请选择有效的压缩包文件")
                    root = Tk()
                    root.withdraw()
                    root.attributes('-topmost', True)
            else:
                return None
        else:
            root = Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            path = filedialog.askdirectory(title="选择文件夹")
            root.destroy()
            
            if path:
                return ('dir', path)
            else:
                return None

def check_7zip():
    """检查7-Zip是否可用"""
    seven_zip = find_7z_executable()
    if seven_zip:
        print(f"找到7-Zip: {seven_zip}")
        return True
    else:
        print("警告：未找到7-Zip，仅支持ZIP格式")
        return False

def main():
    print("="*60)
    print("         图片视频整理工具（七牛云版）")
    print("="*60)
    
    check_7zip()
    
    try:
        # 询问用户是否启用七牛云上传
        root = Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        use_qiniu = messagebox.askyesno("七牛云上传", 
            "是否启用七牛云上传？\n\n注意：请确保已在代码中配置正确的Access Key、Secret Key和Bucket名称",
            icon='question')
        root.destroy()
        
        qiniu_enable = use_qiniu
        
        print("\n请选择要处理的压缩包或文件夹...")
        input_result = select_input_path()
        
        if not input_result:
            print("未选择任何文件或文件夹，程序退出")
            return
        
        input_type, input_data = input_result
        
        cdn_base_url = "http://cdn2.domain.com"
        all_uploaded_files = {}
        total_files = 0
        
        if input_type == 'archive':
            # 多选压缩包模式
            archive_paths = input_data
            if len(archive_paths) > 0:
                first_path = archive_paths[0]
                base_dir = os.path.dirname(first_path)
                # 创建统一的输出目录
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_base = os.path.join(base_dir, f"output_{timestamp}")
                # 创建统一的解压目录
                extract_base = os.path.join(base_dir, f"extracted_{timestamp}")
                
                uploader = FileUploader(
                    output_base, 
                    cdn_base_url,
                    qiniu_enable=qiniu_enable,
                    qiniu_access_key=QINIU_ACCESS_KEY if qiniu_enable else None,
                    qiniu_secret_key=QINIU_SECRET_KEY if qiniu_enable else None,
                    qiniu_bucket=QINIU_BUCKET_NAME if qiniu_enable else None,
                    qiniu_bucket_video=QINIU_BUCKET_NAME_VIDEO if qiniu_enable else None,
                    qiniu_cdn_domain=QINIU_CDN_DOMAIN if qiniu_enable else None,
                    qiniu_cdn_domain_video=QINIU_CDN_DOMAIN_VIDEO if qiniu_enable else None
                )
                
                for archive_path in archive_paths:
                    archive_name = os.path.splitext(os.path.basename(archive_path))[0]
                    print(f"\n正在处理: {archive_path}")
                    
                    processor = FileProcessor(uploader, unified_extract_dir=extract_base)
                    
                    uploaded, _ = processor.process_archive(archive_path)
                    
                    if uploaded:
                        all_uploaded_files[archive_name] = uploaded
                        total_files += len(uploaded)
                    else:
                        print(f"  未找到任何图片、视频或文档文件")
        
        else:
            # 单文件夹模式
            input_path = input_data
            base_name = os.path.basename(input_path)
            output_base = os.path.join(os.path.dirname(input_path), base_name)
            
            uploader = FileUploader(
                output_base, 
                cdn_base_url,
                qiniu_enable=qiniu_enable,
                qiniu_access_key=QINIU_ACCESS_KEY if qiniu_enable else None,
                qiniu_secret_key=QINIU_SECRET_KEY if qiniu_enable else None,
                qiniu_bucket=QINIU_BUCKET_NAME if qiniu_enable else None,
                qiniu_bucket_video=QINIU_BUCKET_NAME_VIDEO if qiniu_enable else None,
                qiniu_cdn_domain=QINIU_CDN_DOMAIN if qiniu_enable else None,
                qiniu_cdn_domain_video=QINIU_CDN_DOMAIN_VIDEO if qiniu_enable else None
            )
            processor = FileProcessor(uploader)
            
            uploaded, _ = processor.process_directory(input_path)
            
            if uploaded:
                all_uploaded_files[base_name] = uploaded
                total_files = len(uploaded)
        
        if not all_uploaded_files:
            print("未找到任何图片或视频文件")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if input_type == 'archive' and len(archive_paths) > 0:
            output_excel = os.path.join(base_dir, f"result_{timestamp}.xlsx")
        else:
            output_excel = os.path.join(os.path.dirname(input_path), f"result_{base_name}_{timestamp}.xlsx")
        
        create_excel(output_excel, all_uploaded_files)
        
        print(f"\n{'='*60}")
        print(f"处理完成！")
        print(f"{'='*60}")
        print(f"已处理 {len(all_uploaded_files)} 个压缩包")
        print(f"共处理 {total_files} 个文件")
        print(f"文件已复制至: {output_base}")
        print(f"结果已保存至: {output_excel}")
        
        root = Tk()
        root.attributes('-topmost', True)
        messagebox.showinfo("完成", 
            f"处理完成！\n\n已处理: {len(all_uploaded_files)} 个压缩包\n共 {total_files} 个文件\n\n文件已复制至:\n{output_base}\n\n结果已保存至:\n{output_excel}")
        root.destroy()
        
    except Exception as e:
        print(f"发生错误: {e}")
        import traceback
        traceback.print_exc()
        root = Tk()
        root.attributes('-topmost', True)
        messagebox.showerror("错误", str(e))
        root.destroy()

if __name__ == "__main__":
    main()
