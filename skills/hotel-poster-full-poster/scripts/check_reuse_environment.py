#!/usr/bin/env python3
"""Read-only, task-scoped checks for a colleague's installed environment."""
import argparse
import importlib.util
import json
import platform
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf', action='store_true')
    parser.add_argument('--xlsx', action='store_true')
    parser.add_argument('--render', action='store_true')
    parser.add_argument('--file', action='append', default=[], help='Required input/asset/font path; repeatable')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    checks = []

    def record(name, ok, remedy):
        checks.append({'check': name, 'status': 'passed' if ok else 'blocked', 'remedy': '' if ok else remedy})

    record('Python >= 3.10', sys.version_info >= (3, 10), '安装 Python 3.10 或更高版本，并激活项目虚拟环境。')
    if args.pdf:
        record('pdftotext', bool(shutil.which('pdftotext')), '安装 Poppler：macOS 可运行 brew install poppler；其他系统使用对应包管理器。')
        record('pdfplumber', importlib.util.find_spec('pdfplumber') is not None, '在当前 Python 环境运行 python -m pip install pdfplumber。')
    if args.xlsx:
        record('openpyxl', importlib.util.find_spec('openpyxl') is not None, '在当前 Python 环境运行 python -m pip install openpyxl。')
    for raw in args.file:
        path = Path(raw).expanduser()
        record('file: ' + str(path), path.is_file(), '提供该文件或修正路径；字体不可静默替换，需说明版式影响。')
    if args.render:
        node = shutil.which('node')
        record('Node.js', bool(node), '安装 Node.js 20 或更高版本。')
        if node:
            probe = """const {createRequire}=require('module');
const req=createRequire(require('path').join(process.argv[1],'package.json'));
(async()=>{if(Number(process.versions.node.split('.')[0])<20)throw Error('Node.js >= 20 required');
const browser=await req('playwright').chromium.launch({headless:true});await browser.close();
console.log('ok');})().catch(e=>{console.error(e.message);process.exitCode=1;});"""
            try:
                result = subprocess.run([node, '-e', probe, str(root)], capture_output=True, text=True, timeout=30)
                record('Playwright Chromium launch', result.returncode == 0,
                       '在安装根目录运行 npm install --prefix <安装根目录> playwright，再运行 <安装根目录>/node_modules/.bin/playwright install chromium。错误：' + result.stderr[-1000:])
            except (OSError, subprocess.TimeoutExpired) as error:
                record('Playwright Chromium launch', False, '检查浏览器安装、运行权限和系统依赖：' + str(error))
    blocked = any(item['status'] == 'blocked' for item in checks)
    print(json.dumps({
        'status': 'blocked' if blocked else 'passed',
        'scope': '仅所选环境与文件检查，不代表海报内容、字体效果或成品已通过验收',
        'platform': platform.system(),
        'checks': checks,
        'needs_review': ['真实业务资料的端到端出图尚未在本分发验收；每次任务仍须执行内容、视觉与交付检查。'] +
                        ([] if platform.system() == 'Darwin' else ['此平台的字体与排版效果尚未验证。']),
    }, ensure_ascii=False, indent=2))
    return 2 if blocked else 0


if __name__ == '__main__':
    sys.exit(main())
