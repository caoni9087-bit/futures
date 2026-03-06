#!/usr/bin/env python3
"""
SCP/SFTP Upload Utility
Uploads report HTML files to remote server and updates index.html.
"""

import os
import re
import paramiko
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# Load .env from repository root first, then fallback to local defaults.
_HERE = Path(__file__).resolve()
_ROOT_ENV = _HERE.parents[2] / ".env"  # /repo/.env
_AUTO_ENV = _HERE.parents[1] / ".env"  # /repo/auto/.env (fallback)
load_dotenv(_ROOT_ENV)
if _AUTO_ENV.exists():
    load_dotenv(_AUTO_ENV, override=False)


def get_scp_config():
    """Read SCP config from environment variables."""
    host = os.environ.get('SCP_HOST')
    port = int(os.environ.get('SCP_PORT', '22'))
    username = os.environ.get('SCP_USERNAME')
    password = os.environ.get('SCP_PASSWORD')
    remote_path = os.environ.get('SCP_REMOTE_PATH', '/data/')

    if not host or not username or not password:
        return None

    return {
        'host': host,
        'port': port,
        'username': username,
        'password': password,
        'remote_path': remote_path,
    }


def upload_via_sftp(local_path: str, remote_filename: str, config: dict) -> bool:
    """
    Upload a single file to the remote server via SFTP.
    Returns True on success.
    """
    full_remote_path = f"{config['remote_path']}{remote_filename}"

    transport = paramiko.Transport((config['host'], config['port']))
    try:
        transport.connect(username=config['username'], password=config['password'])
        sftp = paramiko.SFTPClient.from_transport(transport)

        sftp.put(local_path, full_remote_path)
        print(f"   📤 Uploaded {os.path.basename(local_path)} -> {config['host']}:{full_remote_path}")

        sftp.close()
        return True
    except Exception as e:
        print(f"   ❌ SFTP upload failed: {e}")
        return False
    finally:
        transport.close()


def update_remote_index(remote_filename: str, title: str, config: dict) -> bool:
    """
    Download remote index.html, add a new report entry, re-upload it.
    If index.html doesn't exist, create one.
    """
    remote_index = f"{config['remote_path']}index.html"

    transport = paramiko.Transport((config['host'], config['port']))
    try:
        transport.connect(username=config['username'], password=config['password'])
        sftp = paramiko.SFTPClient.from_transport(transport)

        # Try to download existing index.html
        try:
            with sftp.open(remote_index, 'r') as f:
                index_content = f.read().decode('utf-8')
        except FileNotFoundError:
            # Create a new index.html
            index_content = _create_index_template()

        # Check if already listed
        if remote_filename in index_content:
            print(f"   ℹ️ Report already in index.html")
            sftp.close()
            return True

        # Escape title
        escaped_title = title.replace("'", "\\'").replace("\\", "\\\\")

        # Add new entry to the reports array
        new_entry = f"\n            {{ filename: '{remote_filename}', title: '{escaped_title}' }},"
        updated_content = index_content.replace(
            'const reports = [',
            f'const reports = [{new_entry}'
        )

        # Write back
        with sftp.open(remote_index, 'w') as f:
            f.write(updated_content.encode('utf-8'))

        print(f"   📝 Updated remote index.html with: {title}")
        sftp.close()
        return True
    except Exception as e:
        print(f"   ❌ Failed to update index.html: {e}")
        return False
    finally:
        transport.close()


def _create_index_template() -> str:
    """Create a new index.html template for the reports gallery."""
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>期货分析报告</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif; background: #f4f6f9; padding: 40px 20px; }
        .container { max-width: 800px; margin: 0 auto; }
        h1 { text-align: center; margin-bottom: 30px; color: #333; }
        .report-list { list-style: none; }
        .report-list li { background: #fff; margin-bottom: 10px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.08); }
        .report-list a { display: block; padding: 16px 20px; text-decoration: none; color: #333; font-weight: 500; }
        .report-list a:hover { background: #f0f4ff; border-radius: 8px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 期货分析报告</h1>
        <ul class="report-list" id="report-list"></ul>
    </div>
    <script>
        const reports = [
        ];
        const list = document.getElementById('report-list');
        reports.forEach(r => {
            const li = document.createElement('li');
            li.innerHTML = `<a href="${r.filename}" target="_blank">${r.title}</a>`;
            list.appendChild(li);
        });
    </script>
</body>
</html>
"""


def upload_report(report_path: str, code: str) -> bool:
    """
    Upload the report HTML to the remote server and update index.html.
    Returns True on success.
    """
    config = get_scp_config()
    if not config:
        print("⚠️ SCP credentials not configured in .env, skipping upload.")
        return False

    report_path = str(report_path)
    if not os.path.exists(report_path):
        print(f"❌ Report file not found: {report_path}")
        return False

    # Generate remote filename
    today_str = datetime.now().strftime("%Y%m%d")
    remote_filename = f"{code}_{today_str}_report.html"
    title = f"{code} 深度分析报告 - {today_str}"

    print(f"\n📡 Uploading report to remote server...")

    # 1. Upload the report HTML
    if not upload_via_sftp(report_path, remote_filename, config):
        return False

    # 2. Update remote index.html
    update_remote_index(remote_filename, title, config)

    print(f"   🔗 Report URL: https://www.bitstripe.cn/files/{remote_filename}")
    return True
