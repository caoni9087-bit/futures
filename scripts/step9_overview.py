#!/usr/bin/env python3
"""
Step 9: Overview Report Generation
Generates a comprehensive HTML report encompassing macro, market, sector, and Wyckoff/Trading Plan for high-priority items.
It also includes a Prediction section for macro trends.
Uploads the resulting HTML via SCP.

Usage: python scripts/step9_overview.py --dir output/20260307_review
"""

import os
import sys
import re
import argparse
import base64
from pathlib import Path
from datetime import datetime

# Add project root to path for imports
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Attempt to import markdown, use a basic fallback if not available
try:
    import markdown
    def md_to_html(text):
        return markdown.markdown(text, extensions=['tables', 'fenced_code'])
except ImportError:
    def md_to_html(text):
        # Very basic fallback if markdown library is missing
        text = text.replace('\\n', '<br>')
        return f"<div style='white-space: pre-wrap;'>{text}</div>"

try:
    from auto.util.scp_upload import get_scp_config, upload_via_sftp, update_remote_index
except ImportError:
    print("Warning: Could not import auto.util.scp_upload utilities.")
    def get_scp_config(): return None
    def upload_via_sftp(*args): return False
    def update_remote_index(*args): return False

def load_text(path):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except:
            return ""
    return "*暂无数据*"

def image_to_base64(path):
    if path.exists():
        with open(path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    return None

def extract_high_priority_codes(step4_md):
    """Extract high priority codes and names from step4_result.md"""
    varieties = []
    in_high_priority_section = False
    for line in step4_md.split('\n'):
        # Check both old and new headers
        if any(h in line for h in ["高优先级品种", "【高优推荐】", "🔴"]):
            in_high_priority_section = True
            continue
        if in_high_priority_section and line.startswith("## ") and not any(h in line for h in ["高优先级品种", "【高优推荐】", "🔴"]):
            break # Reached the next section
        
        if in_high_priority_section:
            # Match "- **SC** (原油)..."
            match_bullet = re.search(r'\-\s*\*\*(.*?)\*\*\s*\((.*?)\)', line)
            if match_bullet:
                varieties.append({"code": match_bullet.group(1).upper().strip(), "name": match_bullet.group(2).strip()})
                continue
            
            # Match table row "| SC | 原油 | ..."
            if line.strip().startswith("|") and "---" not in line and "品种" not in line:
                parts = [p.strip() for p in line.split("|")]
                if len(parts) > 3:
                    code = parts[1]
                    name = parts[2]
                    if code and len(code) <= 5: # Primitive check to ensure it's a code
                        varieties.append({"code": code.upper(), "name": name})
    
    # Deduplicate by code
    seen = set()
    unique_varieties = []
    for v in varieties:
        if v["code"] not in seen:
            seen.add(v["code"])
            unique_varieties.append(v)
    return unique_varieties

def extract_trading_plan(step7_md, code):
    """Extract trading plan for a specific code from step7_result.md"""
    lines = step7_md.split('\n')
    plan_lines = []
    capturing = False
    
    # Possible matches: "## ... SC ...", "## ... SC2604 ..."
    # Specifically look for (CODE) or a word boundary match
    pattern = re.compile(rf'##.*[\( ]{re.escape(code)}[0-9]*[\) ].*', re.IGNORECASE)
    
    for line in lines:
        if line.startswith("## ") and (pattern.search(line) or (f" {code} " in line.upper()) or (f"({code})" in line.upper())):
            capturing = True
            continue
        elif capturing and line.startswith("## "):
            break
            
        if capturing:
            plan_lines.append(line)
            
    return "\n".join(plan_lines).strip()

def extract_substep_findings(variety_info, output_dir):
    """
    Extract relevant lines mentioning the 'code' or 'name' from step4a, 4b, 4c, 4d results.
    """
    code = variety_info["code"]
    name = variety_info["name"]
    
    step_result_dir = output_dir / "step_result"
    findings = []
    
    files_to_check = {
        "新闻面 (Step 4a)": step_result_dir / "step4a_result.md",
        "技术面 (Step 4b)": step_result_dir / "step4b_result.md",
        "期权面 (Step 4c)": step_result_dir / "step4c_result.md",
        "情绪面 (Step 4d)": step_result_dir / "step4d_result.md"
    }
    
    # Build search patterns
    # Prefixes for name (e.g. 沪银, 大豆, 郑糖)
    prefixes = ["沪", "大", "郑", "广", "中", "INE"]
    name_variants = [name]
    for p in prefixes:
        name_variants.append(f"{p}{name}")
    
    search_patterns = [
        f"({code})", 
        f"**{code}**", 
        f" {code} ", 
        f"| {code} |",
        f"|{code}|"
    ]
    for nv in name_variants:
        search_patterns.append(nv)
            
    for subtitle, path in files_to_check.items():
        if path.exists():
            content = load_text(path)
            lines = content.split('\n')
            relevant_lines = []
            
            for line in lines:
                if line.startswith("#") or not line.strip() or "---" in line or "排名" in line or "品种" in line:
                    continue
                
                # Case insensitive search for patterns
                if any(p.upper() in line.upper() for p in search_patterns):
                    clean_line = line.strip()
                    if clean_line.startswith("|"):
                        # Keep table structure if multiple columns, but clean up pipes
                        parts = [p.strip() for p in clean_line.split("|") if p.strip()]
                        clean_line = " | ".join(parts)
                    elif clean_line.startswith("-"):
                        clean_line = clean_line[1:].strip()
                        
                    if clean_line and clean_line not in relevant_lines:
                        relevant_lines.append(clean_line)
            
            if relevant_lines:
                findings.append(f"**{subtitle}**:")
                for rl in relevant_lines[:5]:
                    findings.append(f"- {rl}")
                findings.append("")
                
    if not findings:
        return f"*未在 Step 4 细分筛查中找到该品种 ({code}/{name}) 的突出信号。*"
        
    return "\n".join(findings).strip()

def load_content(base_path, fallback_text="*暂无数据*"):
    """
    Priority: .html_fragment > .md
    If .html_fragment exists, return its content as is.
    If only .md exists, return (content, True) to indicate it needs conversion.
    """
    html_path = base_path.with_suffix(".html_fragment")
    md_path = base_path.with_suffix(".md")
    
    if html_path.exists():
        try:
            with open(html_path, "r", encoding="utf-8") as f:
                return f.read(), False
        except:
            pass
            
    if md_path.exists():
        try:
            with open(md_path, "r", encoding="utf-8") as f:
                return f.read(), True
        except:
            pass
            
    return fallback_text, True

def get_html_content(base_path, fallback_text="*暂无数据*"):
    """Helper to get final HTML for a section"""
    content, is_md = load_content(base_path, fallback_text)
    if is_md:
        return md_to_html(content)
    return content

def generate_prompts(output_dir, high_priority_varieties, step0_md, step2_md, step3_md):
    """Generate prompt files for focus varieties, macro, and HTML fragments"""
    step_result_dir = output_dir / "step_result"
    
    # 1. HTML Fragments Prompt
    fragments_prompt_path = step_result_dir / "step9_html_fragments_prompt.md"
    fragments_prompt_content = f"""# Step 9: HTML 片段转换提示词

请将以下各步骤的 Markdown 结果转换为美观的 **HTML 片段**。
注意：不要生成完整的 HTML 文档，只需生成 `<div>` 包装的内容容器。

## 转换要求：
- **表格**: 使用标准的 `<table>`, `<tr>`, `<th>`, `<td>` 标签。添加 `class="table table-sm table-hover"`。
- **列表**: 使用 `<ul>` 或 `<ol>`。
- **样式**: 可以使用内联样式或 Bootstrap 5 类名。确保在白底卡片上清晰易读。
- **保存**: 每个转换后的片段请**直接保存**到对应的 `.html_fragment` 文件中。

### 待处理任务：
1. **全局宏观 (Step 0)**: 转换 `step0_result.md` -> `step0_result.html_fragment`
2. **当前盘面 (Step 2)**: 转换 `step2_result.md` -> `step2_result.html_fragment`
3. **热点板块 (Step 3)**: 转换 `step3_result.md` -> `step3_result.html_fragment`
4. **交易计划 (Step 7)**: 提取本报告涉及的品种（如 SC, AG 等）的计划，转换并保存为 `step9_{{CODE}}_result.html_fragment` (如果品种没有单独的 9b 分析)。

---
### 源码参考：
#### Step 0 (Macro):
{step0_md}

#### Step 2 (Market):
{step2_md}

#### Step 3 (Sectors):
{step3_md}
"""
    with open(fragments_prompt_path, "w", encoding="utf-8") as f:
        f.write(fragments_prompt_content)
    print(f"✅ Generated fragments prompt: {fragments_prompt_path}")

    # 2. Variety-specific prompts
    for v_info in high_priority_varieties:
        code = v_info["code"]
        name = v_info["name"]
        substep_findings = extract_substep_findings(v_info, output_dir)
        
        prompt_path = step_result_dir / f"step9_{code}_prompt.md"
        prompt_content = f"""# Step 9: {name} ({code}) 深度分析提示词

请根据以下提取的 Step 4 信号，撰写一份“深度分析与操作计划”。
建议输出为 **HTML 片段** 以获得最佳排版效果。

## 1. 维度共振信号 (基于 Step 4)
{substep_findings}

## 2. 写作要求
- 结合威科夫结构、地缘、基本面。
- 给出明确的操作建议。
- **格式**: 使用 HTML 标签（如 `<h4>`, `<p>`, `<ul>`, `<strong>`）。

请将你的 HTML 片段结果，**直接保存**到 `step_result/step9_{code}_result.html_fragment` 文件中。
"""
        with open(prompt_path, "w", encoding="utf-8") as f:
            f.write(prompt_content)
        print(f"✅ Generated variety prompt: {prompt_path}")

    # 3. General macro prompt
    date_str = output_dir.name.replace("_review", "")
    prompt_path = step_result_dir / "step9_macro_prompt.md"
    prompt_content = f"""# Step 9: 宏观走向预测提示词 (HTML 版)
    
请阅读市场环境数据，撰写【宏观走向预测及影响预警】的 **HTML 片段**。

请将结果**直接保存**到 `step_result/step9_macro_result.html_fragment` 文件中。

## 1. 全球宏观 (Step 0参考)
{step0_md}
"""
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(prompt_content)
    print(f"✅ Generated macro prompt: {prompt_path}")


def generate_overview(output_dir, mode="assemble"):
    step_result_dir = output_dir / "step_result"
    
    # Pre-load basic content to identify high-priority items
    step4_md = load_text(step_result_dir / "step4_result.md")
    high_priority_varieties = extract_high_priority_codes(step4_md)
    # Fallback logic
    if not high_priority_varieties:
        step5_dir = output_dir / "step5"
        if step5_dir.exists():
            for d in step5_dir.iterdir():
                if d.is_dir() and (d / "tech.json").exists():
                    high_priority_varieties.append({"code": d.name.upper(), "name": d.name})
        high_priority_varieties = high_priority_varieties[:3]
        
    if mode == "prompt":
        step0_md = load_text(step_result_dir / "step0_result.md")
        step2_md = load_text(step_result_dir / "step2_result.md")
        step3_md = load_text(step_result_dir / "step3_result.md")
        generate_prompts(output_dir, high_priority_varieties, step0_md, step2_md, step3_md)
        return

    # assemble mode below
    date_str = output_dir.name.replace("_review", "")
    try:
        display_date = datetime.strptime(date_str, "%Y%m%d").strftime("%Y-%m-%d")
    except:
        display_date = datetime.now().strftime("%Y-%m-%d")
        
    # Build HTML
    html_content = f"""
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>每日期货全局复盘与前瞻 - {display_date}</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background-color: #f8f9fa; font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif; color: #333; }}
            .container {{ max-width: 1000px; margin: 0 auto; padding: 30px 15px; }}
            
            .header-banner {{ 
                background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); 
                color: white; padding: 40px 30px; border-radius: 12px; margin-bottom: 30px; 
                box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            }}
            .header-banner h1 {{ font-weight: 700; font-size: 2.2rem; margin-bottom: 5px; }}
            
            .section-card {{ 
                background: white; border-radius: 10px; padding: 25px; margin-bottom: 25px; 
                box-shadow: 0 2px 8px rgba(0,0,0,0.05); border-top: 4px solid #4a6fa5;
            }}
            .section-title {{ 
                font-size: 1.3rem; font-weight: 700; color: #2c3e50; margin-bottom: 20px; 
                padding-bottom: 10px; border-bottom: 1px solid #eee; display: flex; align-items: center;
            }}
            
            /* HTML Fragment Overrides */
            .html-fragment-body table {{ width: 100%; margin-bottom: 1rem; color: #212529; border-collapse: collapse; }}
            .html-fragment-body th, .html-fragment-body td {{ padding: 0.5rem; border: 1px solid #dee2e6; }}
            .html-fragment-body th {{ background: #f8f9fa; font-weight: 600; text-align: inherit; }}
            .html-fragment-body ul {{ padding-left: 1.5rem; }}
            .html-fragment-body blockquote {{ border-left: 4px solid #dee2e6; padding-left: 1rem; color: #6c757d; }}
            
            .wyckoff-container {{ text-align: center; margin: 20px 0; background: #f8f9fa; padding: 10px; border-radius: 8px; border: 1px solid #e9ecef; }}
            .wyckoff-img {{ max-width: 100%; height: auto; border-radius: 4px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }}
            
            .prediction-box {{ background: #fff8e1; border-left: 5px solid #ffc107; padding: 20px; border-radius: 0 8px 8px 0; }}
            .code-badge {{ display: inline-block; padding: 4px 10px; background: #e9ecef; color: #495057; border-radius: 6px; font-family: monospace; font-weight: bold; }}
        </style>
    </head>
    <body>
    <div class="container">
        <!-- Header -->
        <div class="header-banner">
            <h1>🌍 每日期货全局复盘与前瞻</h1>
            <p>日期: {display_date} | 自动分析流水线 Step 9</p>
        </div>

        <!-- 1. Macro Section -->
        <div class="section-card">
            <h2 class="section-title">📊 宏观环境与大类资产 (Macro Overview)</h2>
            <div class="html-fragment-body">
                {get_html_content(step_result_dir / "step0_result")}
            </div>
        </div>
        
        <!-- 2. Market Section -->
        <div class="section-card">
            <h2 class="section-title">📈 当前盘面与情绪 (Market Sentiment)</h2>
            <div class="html-fragment-body">
                {get_html_content(step_result_dir / "step2_result")}
            </div>
        </div>

        <!-- 3. Sector Section -->
        <div class="section-card">
            <h2 class="section-title">🔥 热点板块与资金流向 (Sector Focus)</h2>
            <div class="html-fragment-body">
                {get_html_content(step_result_dir / "step3_result")}
            </div>
        </div>

        <!-- 4. Focus Varieties Section -->
        <div class="section-card" style="border-top-color: #e74c3c;">
            <h2 class="section-title">🎯 重点跟进品种推演 (Actionable Targets)</h2>
            <p class="text-muted mb-4 small">基于多维度共振筛选，结合威科夫结构图与 Agent 深度策略。</p>
    """
    
    if not high_priority_varieties:
        html_content += "<div class='alert alert-light'>今日无高优先级重点品种。</div>"
    
    for v_info in high_priority_varieties:
        code = v_info["code"]
        name = v_info["name"]
        wyckoff_path = output_dir / f"step4e_{code}_wyckoff.png"
        wyckoff_b64 = image_to_base64(wyckoff_path)
        
        # Priority: .html_fragment result > .md result > Raw signals
        variety_html = ""
        result_content, is_md = load_content(step_result_dir / f"step9_{code}_result")
        
        if result_content != "*暂无数据*":
            variety_html = md_to_html(result_content) if is_md else result_content
        else:
            # Fallback to Step 4 signals + Step 7 plan
            substep_findings = extract_substep_findings(v_info, output_dir)
            step7_md = load_text(step_result_dir / "step7_result.md")
            trading_plan = extract_trading_plan(step7_md, code)
            
            variety_html = f"""
                <div class="p-3 border-start border-4 border-info bg-light mb-3">
                    <h5 class="mt-0 mb-3 text-info small">探针信号 (基于 Step 4)</h5>
                    <div class="small">{md_to_html(substep_findings)}</div>
                </div>
                <div class="bg-light p-3 rounded small">
                    <h5 class="mt-0 mb-2 text-secondary small">操作建议 (基于 Step 7)</h5>
                    {md_to_html(trading_plan) if trading_plan else "<p>暂无计划</p>"}
                </div>
            """

        html_content += f"""
            <div class="mb-5 pb-3 border-bottom">
                <div class="d-flex align-items-center mb-3">
                    <span class="code-badge me-2">{code}</span>
                    <span class="fs-5 fw-bold">{name} 深度策略推演</span>
                </div>
        """
        
        if wyckoff_b64:
            html_content += f"""
                <div class="wyckoff-container">
                    <img src="data:image/png;base64,{wyckoff_b64}" class="wyckoff-img" alt="{code} Wyckoff Chart">
                </div>
            """
        
        html_content += f"""
                <div class="html-fragment-body">
                    {variety_html}
                </div>
            </div>
        """
        
    # 5. Prediction Section
    prediction_html = get_html_content(step_result_dir / "step9_macro_result", "*等待预测生成...*")
    
    html_content += f"""
        </div> <!-- End Focus Varieties -->
        
        <div class="section-card prediction-box" style="border-top: none;">
            <h2 class="section-title text-warning" style="border-bottom-color: #ffe082;">🔮 宏观走向预测及影响预警</h2>
            <div class="html-fragment-body">
                {prediction_html}
            </div>
        </div>

    </div>
    </body>
    </html>
    """
    
    out_filename = f"{date_str}_overview.html"
    out_path = output_dir / out_filename
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    print(f"✅ Overview Report assembled: {out_path}")
    
    config = get_scp_config()
    if config:
        if upload_via_sftp(str(out_path), out_filename, config):
            update_remote_index(out_filename, f"全局深度复盘报告 - {display_date}", config)
            print(f"🎉 Uploaded to https://www.bitstripe.cn/files/{out_filename}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True, help="Directory containing review output")
    parser.add_argument("--mode", choices=["prompt", "assemble"], default="assemble", help="Mode: prompt or assemble")
    args = parser.parse_args()
    
    target_dir = PROJECT_ROOT / args.dir
    if not target_dir.exists():
        print(f"Error: {target_dir} not found.")
        sys.exit(1)
        
    generate_overview(target_dir, mode=args.mode)
