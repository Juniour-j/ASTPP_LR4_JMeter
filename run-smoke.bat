@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PLAN=amath_test.jmx"
rem ---- Пошук JMeter ----
rem 1) змінна JMETER_HOME, якщо вона вказує на справжню папку JMeter;
rem 2) інакше шукаємо bin\jmeter.bat усередині C:\apache-jmeter-5.6.3 (будь-яка вкладеність).
set "JM="
if defined JMETER_HOME if exist "%JMETER_HOME%\bin\jmeter.bat" set "JM=%JMETER_HOME%\bin\jmeter.bat"
if not defined JM for /f "delims=" %%F in ('dir /s /b "C:\apache-jmeter-5.6.3\jmeter.bat" 2^>nul') do set "JM=%%F"
if not defined JM (
  echo Не знайдено jmeter.bat у C:\apache-jmeter-5.6.3
  echo Розпакуй JMeter туди або задай змінну JMETER_HOME.
  pause
  exit /b 1
)
rem JMETER_HOME у межах цього скрипта = знайдена папка (на випадок, якщо системна змінна вказує не туди)
for %%D in ("%JM%\..\..") do set "JMETER_HOME=%%~fD"
echo JMeter: %JMETER_HOME%
if not exist "%PLAN%" (
  echo Не знайдено %PLAN%. Спершу запиши сценарій і збережи план, див. RECORDING.md
  pause
  exit /b 1
)
if not exist results mkdir results
rem Пробний прогін: 1 користувач, 40 с, без HTML-звіту.
call "%JM%" -n -f -t "%PLAN%" -l results\smoke.jtl -j results\smoke.log -Jusers=1 -Jrampup=1 -Jduration=40
echo.
echo Перевір results\smoke.jtl: у колонці success мають бути true.
pause
