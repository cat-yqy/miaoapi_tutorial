"""用 MiaoAPI 的 Images 接口查看模型、生成图片。"""

import argparse
import base64
import getpass
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import requests
from PIL import Image


BASE_URL = "https://cn.miaoapi.site/v1"
SIZE = "1024x1024"
DEFAULT_PROMPT = (
    "Create a square studio product photograph of a single glossy cobalt-blue "
    "ceramic teapot with a curved handle and short spout, centered on a pale peach "
    "tabletop against a pale peach background. Soft shadow, no lettering, no watermark."
)


def request_json(session, method, path, **kwargs):
    with session.request(
        method, BASE_URL + path, timeout=(15, 420), allow_redirects=False, **kwargs
    ) as response:
        request_id = response.headers.get("x-request-id")
        if response.status_code != 200:
            try:
                payload = response.json()
                error = payload.get("error", payload) if isinstance(payload, dict) else {}
                message = error.get("message", "") if isinstance(error, dict) else str(error)
            except ValueError:
                message = ""
            # Some gateways may echo part of the submitted credentials in errors.
            key = session.headers["Authorization"].split(" ", 1)[1]
            message = str(message).replace(key, "[已隐藏]")
            message = re.sub(r"sk-[\w-]+", "[已隐藏]", message)[:350]
            raise RuntimeError(
                f"HTTP {response.status_code} | request_id={request_id or '无'} | "
                f"{message or response.reason}"
            )
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("接口响应不是 JSON 对象")
        return data, request_id


def list_models(session):
    data, _ = request_json(session, "GET", "/models")
    entries = data.get("data")
    if not isinstance(entries, list):
        raise ValueError("模型列表缺少 data 数组")
    return list(dict.fromkeys(
        item["id"] for item in entries
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    ))


def decode_image(data):
    items = data.get("data")
    if not isinstance(items, list) or not items or not isinstance(items[0], dict):
        raise ValueError("生图响应缺少 data[0]")
    encoded = items[0].get("b64_json")
    if not isinstance(encoded, str) or not encoded:
        raise ValueError("生图响应缺少 data[0].b64_json")
    raw = base64.b64decode(encoded, validate=True)
    with Image.open(io.BytesIO(raw)) as im:
        im.verify()
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        if im.format != "PNG" or im.size != (1024, 1024):
            raise ValueError(f"预期 1024×1024 PNG，实际为 {im.size} {im.format}")
    return raw


def generate_one(session, model, prompt, outdir, index):
    started = time.monotonic()
    record = {"model": model}
    try:
        data, request_id = request_json(
            session, "POST", "/images/generations",
            json={"model": model, "prompt": prompt, "size": SIZE, "n": 1},
        )
        record["request_id"] = request_id
        raw = decode_image(data)
        safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", model)[:100]
        filename = f"{index:02d}-{safe_name}.png"
        (outdir / filename).write_bytes(raw)
        record.update(ok=True, file=filename, bytes=len(raw),
                      sha256=hashlib.sha256(raw).hexdigest(), usage=data.get("usage"))
    except (requests.RequestException, RuntimeError, ValueError, OSError) as exc:
        record.update(ok=False, error=str(exc))
    record["seconds"] = round(time.monotonic() - started, 2)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true", help="列出密钥可见的模型 ID")
    action.add_argument("--model", metavar="ID", help="调用指定生图模型")
    action.add_argument("--all", action="store_true", help="依次调用列表里所有 gpt-image-* 模型")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="提示词（默认是蓝色茶壶）")
    parser.add_argument("--out", type=Path, default=Path("images"), help="图片输出根目录")
    args = parser.parse_args()
    if not args.list and not args.prompt.strip():
        parser.error("提示词不能为空")
    key = os.environ.get("MIAOAPI_KEY", "").strip()
    if not key:
        if not sys.stdin.isatty():
            parser.error("非交互运行请先设置 MIAOAPI_KEY")
        key = getpass.getpass("粘贴 MiaoAPI 密钥后回车（输入隐藏）：").strip()
    if not key:
        parser.error("缺少 MiaoAPI 密钥")

    with requests.Session() as session:
        session.headers["Authorization"] = "Bearer " + key
        if args.list or args.all:
            available = list_models(session)
            if args.list:
                print("\n".join(available) or "该密钥的模型列表为空")
                return 0
            models = [m for m in available if m.startswith("gpt-image-")]
            if not models:
                raise ValueError("列表中没有 gpt-image-*；可用 --list 查看其他 ID")
        else:
            models = [args.model]

        args.out.mkdir(parents=True, exist_ok=True)
        prefix = datetime.now().strftime("%Y%m%d-%H%M%S-")
        outdir = Path(tempfile.mkdtemp(prefix=prefix, dir=args.out)).resolve()
        print(f"本次输出目录：{outdir}", flush=True)
        records = []
        report = {"base_url": BASE_URL, "prompt": args.prompt, "size": SIZE, "n": 1, "results": records}
        for i, model in enumerate(models, start=1):
            print(f"[{i}/{len(models)}] 正在请求 {model}", flush=True)
            record = generate_one(session, model, args.prompt, outdir, i)
            records.append(record)
            summary = record["file"] if record["ok"] else record["error"]
            print(f"  {record['seconds']} 秒 | {summary}", flush=True)
            tmp_report = outdir / "results.json.tmp"
            tmp_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            tmp_report.replace(outdir / "results.json")
    return 0 if all(r["ok"] for r in records) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (requests.RequestException, RuntimeError, ValueError, OSError) as err:
        sys.exit(f"运行失败：{err}")
