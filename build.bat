@echo off
setlocal enabledelayedexpansion

echo 正在安装依赖...
pip install -r requirements.txt

echo 正在安装pyinstaller...
pip install pyinstaller

echo 正在下载7-Zip便携版...
if not exist "7z.exe" (
    powershell -Command "(New-Object Net.WebClient).DownloadFile('https://www.7-zip.org/a/7zr.exe', '7z.exe')"
    if not exist "7z.exe" (
        echo 下载7-Zip失败，尝试从系统安装路径复制...
        if exist "C:\Program Files\7-Zip\7z.exe" (
            copy "C:\Program Files\7-Zip\7z.exe" .
        ) else if exist "C:\Program Files (x86)\7-Zip\7z.exe" (
            copy "C:\Program Files (x86)\7-Zip\7z.exe" .
        )
    )
)

echo 正在打包...
pyinstaller --onefile --windowed --name "七牛云上传工具" --add-data "7z.exe;." main.py

echo 打包完成！
pause
