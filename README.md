# NinaDaily

NinaDaily 把 B 站新发布的东方 Project 视频整理成一份 HTML 日报。你可以在浏览器里按标签筛选视频，点击视频卡片就能打开 B 站原页面。

日报分为「精选创作」「日常分享」「转载内容」和「其他内容」四栏。NinaDaily 根据视频编号跳过已经收录的作品，再把新视频的标题、简介、标签和时长发给你选择的语言模型，由模型判断每个视频属于哪一栏。

## 生成第一份日报

准备好 Python 3.10 或更高版本、B 站账号，以及支持 OpenAI Chat Completions 接口的模型服务。

### 1. 下载项目并安装依赖

```sh
git clone https://github.com/Prismoven/NinaDaily.git
cd NinaDaily
python -m venv .venv
```

在 Windows PowerShell 中运行以下命令。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

在 macOS 或 Linux 中运行以下命令。

```sh
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

### 2. 填写登录信息和模型设置

打开项目目录中的 `.env`。如果使用示例中的 DeepSeek 服务和模型，填好前两项即可。

| 设置 | 填写内容 |
| --- | --- |
| `NINADAILY_SESSDATA` | 登录 B 站后，浏览器 Cookie 中名为 `SESSDATA` 的值 |
| `NINADAILY_API_KEY` | 模型服务提供的 API 密钥 |
| `NINADAILY_BASE_URL` | 模型服务地址，默认为 `https://api.deepseek.com` |
| `NINADAILY_MODEL` | 模型名称，默认为 `deepseek-flash` |
| `NINADAILY_BLACK_LIST` | 想跳过的 UP 主名称，多个名称用英文逗号分隔。可以留空 |

也可以使用同名环境变量。程序优先读取环境变量，再从 `.env` 补齐其余设置。

`.env` 以明文保存登录信息和密钥，请只保存在本机。Git 默认忽略这个文件和 `data/` 目录。模型调用费用由你选择的服务商收取。

### 3. 运行程序

Windows PowerShell

```powershell
.\.venv\Scripts\python.exe run_nina_daily.py
```

macOS 或 Linux

```sh
.venv/bin/python run_nina_daily.py
```

运行结束后，在浏览器中打开 `data/reports/NinaDaily_YYYY-MM-DD.html`。文件名使用北京时间的日期。打开日报时，浏览器会从网上加载视频封面和头像。

## 每天自动生成

在 Windows 任务计划程序或 macOS、Linux 的定时任务中设置每天运行一次。将程序路径设为虚拟环境中 Python 的完整路径，将参数设为 `run_nina_daily.py` 的完整路径。

当天的分类完成后，再次运行会用保存的结果重新生成日报，第二天才会搜索新视频。

## 运行测试

测试使用模拟数据，检查视频筛选、分类、网页生成和当天再次运行的结果。

```sh
# Windows PowerShell
.\.venv\Scripts\python.exe -m unittest discover -s tests

# macOS / Linux
.venv/bin/python -m unittest discover -s tests
```

## 许可证

NinaDaily 采用 [MIT 许可证](LICENSE)。
