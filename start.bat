@echo off
chcp 65001 >nul
echo ====================================
echo JLPT N3 ベトナム語学習アプリ 起動
echo ====================================
echo.

REM ライブラリインストール
echo [1/3] ライブラリをインストールしています...
python -m pip install flask openai -q
if %errorlevel% neq 0 (
    echo エラー: Pythonが見つかりません。Pythonをインストールしてください。
    pause
    exit /b 1
)

REM データベース初期化
echo [2/3] データベースを初期化しています...
python -c "from app import app, init_db; init_db(); print('DB OK')"

REM アプリ起動
echo [3/3] アプリを起動しています...
echo.
echo ブラウザで http://127.0.0.1:5000 を開いてください
echo.
echo 管理者ログイン: admin / admin123
echo.
echo OpenAI APIキーを使う場合は、このウィンドウを閉じて
echo 以下のコマンドで起動してください:
echo   set OPENAI_API_KEY=sk-xxxx
echo   python app.py
echo.
python app.py
pause
