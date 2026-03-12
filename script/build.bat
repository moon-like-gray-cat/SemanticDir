@echo off

REM 切换到项目根目录
cd /d %~dp0..
echo Current dir:
cd

echo Cleaning old builds...
rmdir /s /q dist
rmdir /s /q build
del *.spec

echo Building SemanticDir...

uv run pyinstaller ^
--name SemanticDir ^
--noconsole ^
--onedir ^
--paths src ^
--collect-all PySide6 ^
--hidden-import sentence_transformers ^
--hidden-import sklearn ^
run.py

echo.
echo Build finished.
pause


