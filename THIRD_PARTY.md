# Third-party components · 第三方组件

The InferFit source is provided under [Apache-2.0](LICENSE). The Windows application uses the following unmodified third-party components under their own licenses. The Windows ZIP includes license texts and component versions in the licenses directory. No model weights or inference engines are redistributed.

InferFit 源码沿用 Apache-2.0。Windows 程序使用下列独立许可的第三方组件。Windows 压缩包中的 licenses 目录包含许可文本和版本清单。项目不分发模型权重或推理引擎。

## Qt and Python bindings

The Windows beta loads the Qt libraries dynamically. It uses Qt, PySide6 Essentials and Shiboken6 under the LGPL option. The [LGPL v3](windows/licenses/LGPL-3.0-only.txt) and [GPL v3](windows/licenses/GPL-3.0-only.txt) texts are included. Modification of these libraries and reverse engineering for debugging those modifications are permitted under the applicable license.

The following upstream links provide the corresponding sources for the libraries used in this Windows build. Download the source kit from the release for the application and packaging scripts.

- Qt 6.12.1 — [Qt Base](https://download.qt.io/archive/qt/6.12/6.12.1/submodules/qtbase-everywhere-src-6.12.1.tar.xz), [Qt SVG](https://download.qt.io/archive/qt/6.12/6.12.1/submodules/qtsvg-everywhere-src-6.12.1.tar.xz), [Qt Image Formats](https://download.qt.io/archive/qt/6.12/6.12.1/submodules/qtimageformats-everywhere-src-6.12.1.tar.xz)
- [Qt for Python 6.12.1 including PySide and Shiboken](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz)
- [Paramiko 5.1.0 source](https://files.pythonhosted.org/packages/source/p/paramiko/paramiko-5.1.0.tar.gz) · LGPL 2.1

To use replacement libraries, follow the [Windows build instructions](windows/README.md). Install compatible replacement packages into the build environment after installing the pinned requirements. Run the packaging step with that environment’s Python. Alternatively run the Studio module from source using the replacement environment.

Windows 版本动态加载 Qt。上述链接提供对应版本的源代码。可在构建环境安装依赖后换入兼容的自编译库，再运行 Windows 打包脚本，或直接在替换依赖的环境中运行源码。相关许可允许修改这些库以及为调试修改而进行逆向工程。

## Runtime and packaging

- [CPython 3.14.4](https://www.python.org/ftp/python/3.14.4/Python-3.14.4.tar.xz) and its included components · see Python.txt.
- [PyInstaller](https://pyinstaller.org/) · the executable uses the bootloader under the PyInstaller exception. See pyinstaller.txt.
- [psutil](https://github.com/giampaolo/psutil), [cryptography](https://github.com/pyca/cryptography), [bcrypt](https://github.com/pyca/bcrypt), [PyNaCl](https://github.com/pyca/pynacl), [libsodium](https://github.com/jedisct1/libsodium), [cffi](https://cffi.readthedocs.io/), [pycparser](https://github.com/eliben/pycparser), [Invoke](https://www.pyinvoke.org/). Consult the individual license files in the Windows ZIP.
- OpenSSH, NVIDIA drivers, model servers, GCC, OpenMP and llama-bench are external tools provided by the user as needed.
