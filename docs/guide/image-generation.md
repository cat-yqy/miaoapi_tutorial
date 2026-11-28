# 用 MiaoAPI 生成图片：Images API 教程

这篇教程按第一次使用的顺序走：**创建生图密钥 → 安装依赖 → 查模型 → 生成 → 查看结果 → 接进自己的程序**。

!!! success "已验证接口"
    生图接口：`POST https://cn.miaoapi.site/v1/images/generations`

    返回：`data[0].b64_json`（Base64 编码的 PNG）。配套脚本会检查图片能否完整解码，并核对尺寸是否为 1024 × 1024。

!!! tip "默认直连线路"
    脚本默认使用 **`https://cn.miaoapi.site/v1`**，国内网络下通常直连更快、更稳。
    如果该线路在你的网络不可用，把脚本顶部的 `BASE_URL` 改成 `https://miaoapi.site/v1` 即可。

## 第一步：创建生图密钥

1. 登录 MiaoAPI 控制台；
2. 进入 **密钥管理**；
3. 点击 **创建密钥**；
4. 分组选择 **生图**（或包含 `gpt-image-*` 模型的生图分组）；
5. 创建后复制 `sk-...` 密钥。

!!! warning "不是所有密钥都能生图"
    如果分组没有生图权限，`/v1/models` 可能看不到 `gpt-image-*`，生图也会失败。先确认分组，再排查脚本。

密钥只用于本机运行，不要写进要提交到 Git 的文件、截图或聊天记录。

## 准备：保存脚本

下载配套脚本：

[下载 miao_image.py](../assets/scripts/miao_image.py){ .md-button .md-button--primary download }

也可以新建一个文件夹，把 `miao_image.py` 放进去：

```text
miao-image/
├── miao_image.py
├── .venv/
└── images/          # 运行后自动创建
```

在该文件夹打开终端。后面的命令都在这个目录执行。

macOS / Linux 也可以直接下载：

```bash
curl -O https://cat-yqy.github.io/miaoapi_tutorial/assets/scripts/miao_image.py
```

## 1. 安装依赖

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install requests Pillow
```

如果 `python3 -m venv` 报错（Debian/Ubuntu 常见），先安装 venv 支持：

```bash
sudo apt install python3-venv
```

然后重新执行上面的三条命令。

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install requests Pillow
```

如果提示“无法加载文件……因为在此系统上禁止运行脚本”，只对当前终端放宽一次：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

不想改执行策略，也可以不激活，直接用 venv 里的 Python：

```powershell
.\.venv\Scripts\python.exe -m pip install requests Pillow
.\.venv\Scripts\python.exe miao_image.py --list
```

### 确认环境

```bash
python -c "import requests, PIL; print('ok')"
```

输出 `ok` 即可。

!!! note "Python 版本"
    建议 Python 3.10+。Windows 如果没有 `py` 命令，把 `py -3` 换成 `python`，并确认 Python 已加入 PATH。

## 2. 确认密钥能用哪些模型

```bash
python miao_image.py --list
```

按提示粘贴密钥并回车。**输入时屏幕会隐藏字符**，这是正常的。

这一步只查询模型列表，不会生图。脚本请求：

```text
GET https://cn.miaoapi.site/v1/models
```

使用你的密钥时，列表里出现过：

```text
gpt-image-2
gpt-image-2.5
gpt-image-2.6
```

实际以你的密钥和分组返回为准。如果 `--list` 没有任何 `gpt-image-*`，先检查密钥分组，而不是继续生图。

## 3. 生成并保存图片

两条命令按需要选一条，不要同时跑。

### 只生成一张

指定模型和提示词：

```bash
python miao_image.py --model gpt-image-2.5 --prompt "一只钴蓝色陶瓷茶壶，浅桃色背景，柔和自然光，正方形产品摄影"
```

### 对比全部三个模型

让每个 `gpt-image-*` 模型各用同一条提示词生成一张：

```bash
python miao_image.py --all --prompt "一只钴蓝色陶瓷茶壶，浅桃色背景，柔和自然光，正方形产品摄影"
```

`--all` 会实时查询模型列表，并对每个 `gpt-image-*` 模型发一次生图请求。模型多时耗时和费用都会增加。

### 复现默认英文提示词

脚本内置了一条英文茶壶提示词。想直接复现上次测试：

```bash
python miao_image.py --all
```

不加 `--prompt` 时，单模型和批量都会使用这条默认提示词。

### 脚本参数

| 参数 | 作用 |
| --- | --- |
| `--list` | 只列出密钥可见的模型 ID |
| `--model ID` | 指定一个生图模型 |
| `--all` | 对列表里所有 `gpt-image-*` 各生成一张 |
| `--prompt "..."` | 自定义提示词 |
| `--out DIR` | 输出根目录，默认 `images` |
| 环境变量 `MIAOAPI_KEY` | 非交互运行；设置后不再提示输入 |

示例：

```bash
export MIAOAPI_KEY="sk-你的密钥"
python miao_image.py --model gpt-image-2.5 --prompt "..." --out my-images
```

Windows PowerShell：

```powershell
$env:MIAOAPI_KEY = "sk-你的密钥"
python miao_image.py --model gpt-image-2.5 --prompt "..." --out my-images
```

## 4. 查看结果

终端会打印本次输出目录，例如：

```text
本次输出目录：/path/to/miao-image/images/20261128-130900-abcd1234
```

目录里会有：

```text
01-gpt-image-2.png
02-gpt-image-2.5.png
03-gpt-image-2.6.png
results.json
```

打开 `.png` 查看原图；打开 `results.json` 查看每个模型的：

- 耗时；
- 请求 ID（`x-request-id`）；
- 用量（`usage`）；
- 文件大小和 SHA-256；
- 成功/失败与报错。

脚本会：

- 检查图片能否完整解码；
- 核对格式是否为 PNG；
- 核对尺寸是否为 1024 × 1024；
- 每次运行创建独立目录，之前的图片保留；
- 某个模型失败时继续跑其他模型，最后以非零退出码提示有失败。

快速打开目录：

```bash
# macOS
open images

# Linux
xdg-open images

# Windows PowerShell
start images
```

## 5. 接入自己的程序：最小 Python 示例

只需要三步：带 Bearer 密钥请求、读取 `data[0].b64_json`、Base64 解码写 PNG。

```python
import base64
import os
from pathlib import Path

import requests

API_KEY = os.environ["MIAOAPI_KEY"]
URL = "https://cn.miaoapi.site/v1/images/generations"

payload = {
    "model": "gpt-image-2.5",
    "prompt": "一只钴蓝色陶瓷茶壶，浅桃色背景，柔和自然光，正方形产品摄影",
    "size": "1024x1024",
    "n": 1,
}

response = requests.post(
    URL,
    headers={"Authorization": f"Bearer {API_KEY}"},
    json=payload,
    timeout=420,
)

if response.status_code != 200:
    print("HTTP", response.status_code)
    print(response.text[:500])
    raise SystemExit(1)

data = response.json()
image = base64.b64decode(data["data"][0]["b64_json"])
Path("output.png").write_bytes(image)

print("saved output.png")
print("request_id:", response.headers.get("x-request-id"))
print("usage:", data.get("usage"))
```

运行：

```bash
export MIAOAPI_KEY="sk-你的密钥"
python minimal_image.py
```

Windows PowerShell：

```powershell
$env:MIAOAPI_KEY = "sk-你的密钥"
python minimal_image.py
```

要点：

- 端点是 `/v1/images/generations`，不是 `/v1/responses`；
- 请求体需要 `model`、`prompt`、`size`、`n`；
- 返回读 `data[0].b64_json`，不是 `data[0].url`；
- 图片生成可能较慢，超时要留足（脚本用 420 秒）；
- 不要把密钥打印到日志或提交到仓库。

## 6. 常见问题

| 现象 | 处理 |
| --- | --- |
| `401` / `403` | 密钥错误、过期，或分组没有生图权限；重新创建“生图”分组密钥 |
| `404` | 端点路径不对；确认是 `https://cn.miaoapi.site/v1/images/generations` |
| 模型不存在 | 先 `python miao_image.py --list`，用列表里的 `gpt-image-*` |
| `ModuleNotFoundError` | venv 没激活，或依赖没装；重新执行 `python -m pip install requests Pillow` |
| PowerShell 无法激活 venv | 用 `.\.venv\Scripts\python.exe ...` 直接运行，或按上文临时改执行策略 |
| 请求超时 | 生图本身较慢；确认网络，保留 420 秒超时 |
| 图片无法解码/尺寸不对 | 脚本会报错；检查模型是否真正返回 PNG，保留 `results.json` 排查 |
| 生图成功但没看到图 | 看终端打印的输出目录；每次运行在 `images/<时间戳>-...` 下 |
| 想换回旧域名 | 把脚本顶部 `BASE_URL` 改成 `https://miaoapi.site/v1`，其他不变 |

## 验证说明

脚本的单模型和批量流程，已用此前保存的真实响应验证；生成文件的 SHA-256 与三张实测原图一致。**本次编写教程没有再次发起生图请求**。

模型列表、可用性和计费以你的密钥实际返回为准。

## 相关页面

- [创建 Codex 密钥与配置](configure.md)
- [MiaoAPI 常见报错](troubleshooting.md)
- [Clash Verge 网络配置](../clash-verge/overview.md)
