# Development and packaging

[All guides](README.md) · [简体中文](../zh-CN/development.md)

Run from the repository root with Python 3.10+. Use Linux for the full test suite. The checks below also run on Windows.

```shell
python -X utf8 -m unittest tests.test_layout tests.test_profiles tests.test_native tests.test_cpu tests.test_studio tests.test_studio_ui
python -X utf8 build.py
```

## Layout

- inferfit/ contains one shared Python core and C kernel. The root __main__.py runs the packaged program. inferfit/__main__.py provides the source CLI.
- windows/ contains launchers, a build entry and smoke tests. See the [local desktop](windows.md).
- docs/zh-CN and docs/en use matching filenames. Update both languages together with identical command blocks. README.md is the English entry and README.zh-CN.md is the Chinese entry.
- tests/test_layout.py checks paired guides, links, commands and launcher inventory. Review translation meaning manually.
- config/ contains examples only. Keep real profiles, results and logs outside the repository or in ignored local directories.

## Distribution

Add new distribution files explicitly to public-files.txt. The builder creates source and runtime ZIPs and a versioned folder under dist. The runtime includes README.txt, README.zh-CN.txt, README.en.txt and both language directories. README.txt preserves the Chinese entry for existing users.

Rebuild from the extracted source ZIP in a clean directory. Check that machine inventories, connection details, historical packages and benchmark results stay out. Do not upload the full workspace.

## Standalone Windows build

Use an isolated build environment on Windows x64. Installing build dependencies requires network access. The EXE bundles Python, Qt and a Linux SSH receiver PYZ. The builder exercises the bilingual views and worker in an isolated directory before copying the executable.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r windows/requirements.txt
.\windows\portable.ps1 -Python .\.venv\Scripts\python.exe
```

## Screenshots for the two READMEs

Run the following from the source tree with the Studio dependencies installed. Use an authorized recording with telemetry. Keep it outside the repository. The script renders both languages in temporary workspaces. It keeps sensor values, converts timestamps to elapsed time and omits device identifiers. The benchmark preview sends no requests and the provider form starts empty.

```sh
python -X utf8 tools/screenshots.py ../recording.zip
```

Inspect all eight images before committing. Verify that only the intended readings are visible. The layout tests check the image pairs and metadata. They cannot detect private information in pixels.
