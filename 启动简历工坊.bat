@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo 正在启动简历工坊本地服务...
start "" "http://localhost:8000/"
echo 请保持此窗口开启；关闭窗口会停止网站服务。
python server.py
