# 开发与打包

[文档目录](README.md) · [English](../en/development.md)

在仓库根目录执行。Python 3.10+ 即可构建。Linux 上运行完整测试，Windows 可用下方的跨平台检查。

```shell
python -X utf8 -m unittest tests.test_layout tests.test_profiles tests.test_native tests.test_cpu tests.test_studio tests.test_studio_ui
python -X utf8 build.py
```

## 目录分工

- inferfit/ 保留一份 Python 核心和 C 内核。根目录 __main__.py 是打包入口，inferfit/__main__.py 提供源码 CLI。
- windows/ 存放客户端启动器、构建入口和冒烟测试。参考 [本机桌面控制台](windows.md)。
- docs/zh-CN 和 docs/en 使用相同文件名。每次同步更新两种语言，保持命令块一致。根目录 README.md 作为英文入口，README.zh-CN.md 作为中文入口。
- tests/ 中的 test_layout.py 检查双语页面、链接、命令和启动器清单。手动核对翻译语义。
- config/ 仅包含示例。真实配置、结果和日志留在仓库外或被忽略的本机目录中。

## 发布

public-files.txt 列出可分发文件。新文件必须显式加入。构建在 dist 下生成源码包、运行包和版本目录。运行包提供 README.txt、README.zh-CN.txt、README.en.txt 和中英双目录。README.txt 保留中文兼容入口。

在独立目录解压源码包并重建。确认未打入机器清单、连接信息、历史包或运行结果。请勿上传整个开发目录。

## Windows 独立版

在 Windows x64 下创建独立打包环境。需要网络安装构建依赖，最终 EXE 自带 Python、Qt 和 SSH 接收端 PYZ。打包完成前自动在干净目录检查双语页面和任务子进程。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r windows/requirements.txt
.\windows\portable.ps1 -Python .\.venv\Scripts\python.exe
```

## 更新两份 README 中的截图

在安装了 Studio 依赖的源码目录运行下列命令。仅使用获准展示的监控记录，将原始文件保存在仓库外。脚本在临时工作区中分别打开中英文界面，只提取传感器读数，把时间戳换成相对时间，并隐藏设备标识。性能测试只做预览，提供商表单不填入账号或密钥。

```sh
python -X utf8 tools/screenshots.py ../recording.zip
```

提交前逐张检查 8 张图片，确认只显示可以公开的读数。目录测试能核对图片配对和元数据，无法识别画面里的个人信息。
