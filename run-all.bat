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

rem Чотири рівні навантаження по черзі. Кожен рівень = окремий прогін і окремий HTML-звіт.
rem Параметри:      назва  users  rampup  duration(с)
call :level         01     1      1       90
call :wait
call :level         10     10     20      150
call :wait
call :level         25     25     40      180
call :wait
call :level         50     50     60      180

echo.
echo Готово. Звіти: results\u01_html, u10_html, u25_html, u50_html (index.html у кожній).
pause
exit /b 0

:level
echo.
echo ===== Рівень: %2 користувачів, розгін %3 с, тривалість %4 с =====
rem granularity=5000 - точки на графіках HTML-звіту кожні 5 с
rem apdex 1000/3000  - запит до 1 с "добре", до 3 с "терпимо"
call "%JM%" -n -f -t "%PLAN%" -l results\u%1.jtl -j results\u%1.log -e -o results\u%1_html ^
  -Jusers=%2 -Jrampup=%3 -Jduration=%4 ^
  -Jjmeter.reportgenerator.overall_granularity=5000 ^
  -Jjmeter.reportgenerator.apdex_satisfied_threshold=1000 ^
  -Jjmeter.reportgenerator.apdex_tolerated_threshold=3000
exit /b 0

:wait
rem 30 с паузи між рівнями, щоб сервер "видихнув" і рівні не накладались
echo Пауза 30 с перед наступним рівнем...
timeout /t 30 /nobreak >nul
exit /b 0
