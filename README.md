# NinaDaily

NinaDaily 从 B 站搜索东方 Project 相关视频，按视频编号去重，再根据标题、简介、标签和时长分类。生成的 HTML 日报可在浏览器中按类别和标签筛选。模型不会观看视频，分类结果可能有误。

## 快速开始

使用 Python 3.10 或更高版本。在项目目录创建并激活虚拟环境，执行以下命令。

```sh
python -m pip install -r requirements.txt
```

将 `.env.example` 复制为同目录的 `.env`，填写自己的配置。环境变量优先于文件。也可以直接设置环境变量。

| 变量 | 用途 |
| --- | --- |
| NINADAILY_SESSDATA | 本人 B 站会话的 SESSDATA 值，仅用于向 B 站发起请求 |
| NINADAILY_API_KEY | 模型服务密钥 |
| NINADAILY_BASE_URL | 兼容 OpenAI Chat Completions 的服务地址 |
| NINADAILY_MODEL | 所用服务可用的模型名称 |
| NINADAILY_BLACK_LIST | 可选，按英文逗号分隔的作者名 |

```sh
python run_nina_daily.py
```

打开 `data/reports/NinaDaily_YYYY-MM-DD.html`，日期按北京时间计算。封面和头像需要联网。每天首次运行后会保存输入和分类进度，同日再次运行会优先复用已有结果。需要每天自动生成时，可以用系统定时任务调用虚拟环境中的 Python 和脚本的绝对路径。

## 数据与隐私

视频元数据会发送给你配置的模型服务，可能产生调用费用。登录信息和密钥保存在本机环境变量或明文配置文件中，请勿分享。缓存、报告和本机配置默认由 Git 忽略。

## 离线测试

安装依赖后运行 `python -m unittest discover -s tests`。测试使用虚构数据，无需真实账号或模型密钥。
