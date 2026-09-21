@echo off
chcp 65001 >nul
cd /d "%~dp0"

python build.py
if errorlevel 1 (
  echo.
  echo build ไม่ผ่าน ยังไม่ได้เผยแพร่อะไร
  pause
  exit /b 1
)

git add -A
git diff --cached --quiet
if not errorlevel 1 (
  echo.
  echo ไม่มีอะไรเปลี่ยนจากครั้งก่อน
  pause
  exit /b 0
)

git commit -m "Update app"
git push
if errorlevel 1 (
  echo.
  echo push ไม่สำเร็จ ตรวจอินเทอร์เน็ตหรือการล็อกอิน GitHub แล้วลองใหม่
  pause
  exit /b 1
)

echo.
echo เสร็จแล้ว รอราว 1 นาที แล้วเปิด https://siriwisit-pen.github.io/emc/
echo ถ้าเปิดแอปจากหน้าจอโฮมอยู่ จะมีแถบ "มีเวอร์ชันใหม่" ให้แตะอัปเดต
pause
