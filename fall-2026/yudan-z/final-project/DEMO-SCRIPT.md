# 演示录屏步骤（不说话版本）

我决定录屏时不讲解。屏幕上的英文说明由 `demo_walkthrough.py` 自动显示，代替讲解。

**怎么录**：按 `Win + Shift + S`，选摄像机图标（录制），框住整个屏幕，点开始。录完点停止，保存成 MP4。

**步骤**：
1. 打开 PowerShell，运行下面这行（可以先运行好再开始录）：
   ```
   cd "C:\neu is\26fall\INFO7375\final-project"; $env:PYTHONUTF8="1"; $env:PYTHONDONTWRITEBYTECODE="1"
   ```
2. 开始录屏。
3. 运行下面这行：
   ```
   python demo_walkthrough.py
   ```
4. 屏幕上每出现一段说明，读完（或者停 5 秒左右）就按回车。
5. 第 6 步会让你输入密码，输入后按回车。
6. 全部结束后停止录屏。整个过程控制在 5 分钟以内。

**录完之后**：把文件改名为 `Zhou_Yudan_INFO7375_FinalProject_demo.mp4`，放到 `C:\neu is\26fall\INFO7375\` 文件夹里。
