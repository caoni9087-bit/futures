#!/usr/bin/env python3
"""
Step 7: Analysis Dashboard Generation (Chinese)
Aggregates Step 5 Analysis Data, Wyckoff Charts, and Polymarket Reports into a single HTML dashboard.

Input: 
- output/.../step5/{CODE}/*.json (news, tech, option, chain)
- output/.../step4e_{CODE}_wyckoff.png
- output/.../step_result/step5d_{CODE}_poly_result.md
- output/.../step_result/step6_{CODE}_llm_result.md
- output/.../data/step1_polymarket.json (optional for raw data)

Output: 
- output/.../dashboard.html
"""

import sys
import json
import re
import argparse
import base64
from pathlib import Path
from datetime import datetime

# Add project root to path
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

def load_json(path):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def load_text(path):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except:
            return ""
    return ""

def image_to_base64(path):
    if path.exists():
        with open(path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    return None

def generate_dashboard(output_dir, target_code=None):
    step5_dir = output_dir / "step5"
    step_result_dir = output_dir / "step_result"
    
    # 1. Load Data
    analyzed_codes = []
    
    if target_code:
        # Single Code Mode
        code = target_code.upper()
        # More robust check: if directory exists or LLM report exists
        if (step5_dir / code).exists() or (step_result_dir / f"step6_{code}_llm_result.md").exists():
            analyzed_codes.append(code)
    else:
        # Batch Mode
        if step5_dir.exists():
            for d in step5_dir.iterdir():
                if d.is_dir():
                    # If we have any data (tech or news or options) or an LLM result
                    if (d / "tech.json").exists() or (step_result_dir / f"step6_{d.name}_llm_result.md").exists():
                        analyzed_codes.append(d.name)
                
    if not analyzed_codes:
        print(f"⚠️ No analyzed data found in {step5_dir}")
        return

    # 2. Build HTML
    html_content = f"""
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{f'{target_code} 深度分析报告' if target_code else '期货深度分析仪表盘'} - {datetime.now().strftime('%Y-%m-%d')}</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
        <style>
            body {{ background-color: #f4f6f9; font-family: 'PingFang SC', 'Microsoft YaHei', 'Segoe UI', sans-serif; }}
            .card {{ border: none; box-shadow: 0 4px 6px rgba(0,0,0,0.1); margin-bottom: 25px; border-radius: 12px; }}
            .card-header {{ background-color: #fff; border-bottom: 1px solid #eee; font-weight: 600; padding: 15px 20px; border-radius: 12px 12px 0 0 !important; }}
            .metric-value {{ font-size: 1.4rem; font-weight: 700; }}
            .metric-label {{ font-size: 0.85rem; color: #6c757d; font-weight: 500; }}
            .section-title {{ font-size: 0.95rem; font-weight: 700; color: #343a40; border-bottom: 2px solid #e9ecef; padding-bottom: 8px; margin-bottom: 15px; margin-top: 5px; }}
            .news-item {{ font-size: 0.85rem; border-bottom: 1px dashed #eee; padding: 8px 0; }}
            .news-item:last-child {{ border-bottom: none; }}
            .news-title {{ font-weight: 600; display: block; margin-bottom: 3px; color: #495057; }}
            .chart-container {{ height: 200px; width: 100%; }}
            .wyckoff-img {{ width: 100%; height: auto; border-radius: 8px; border: 1px solid #dee2e6; }}
            .poly-report {{ font-size: 0.85rem; color: #555; max-height: 150px; overflow-y: auto; background: #f8f9fa; padding: 10px; border-radius: 6px; }}
        </style>
    </head>
    <body>
    <div class="container-fluid py-4">
        <div class="row mb-4">
            <div class="col-12">
                <h2 class="mb-3">📊 {f'{target_code} 深度分析报告' if target_code else '期货深度分析仪表盘'} <span class="text-muted fs-5">{datetime.now().strftime('%Y-%m-%d')}</span></h2>
                <div class="alert alert-secondary border-0 bg-white shadow-sm">
                    <strong>说明:</strong> 本页面展示 Step 5 深度分析数据 (包含技术面、期权情绪、预测市场及威科夫分析)。
                </div>
            </div>
        </div>
    """
    
    for code in analyzed_codes:
        # Load Sub-Data
        tech = load_json(step5_dir / code / "tech.json")
        option = load_json(step5_dir / code / "option.json")
        chain = load_json(step5_dir / code / "chain.json")
        news_data = load_json(step5_dir / code / "news.json")
        
        # Load Wyckoff Image
        wyckoff_path = output_dir / f"step4e_{code}_wyckoff.png"
        wyckoff_b64 = image_to_base64(wyckoff_path)
        
        # Load Polymarket Report
        poly_path = step_result_dir / f"step5d_{code}_poly_result.md"
        poly_md = load_text(poly_path)
        # Simple MD to HTML for Poly
        poly_html = poly_md.replace('\n', '<br>').replace('#', '').replace('**', '')

        # Load LLM Deep Analysis Report
        llm_path = step_result_dir / f"step6_{code}_llm_result.md"
        llm_md = load_text(llm_path)
        
        # Better MD to HTML conversion for LLM report
        llm_html = llm_md
        # Headers
        llm_html = re.sub(r'^#\s+(.+)$', r'<h3 class="mt-3 mb-3 border-bottom pb-2">\1</h3>', llm_html, flags=re.MULTILINE)
        llm_html = re.sub(r'^##\s+(.+)$', r'<h4 class="mt-3 mb-2 text-primary">\1</h4>', llm_html, flags=re.MULTILINE)
        llm_html = re.sub(r'^###\s+(.+)$', r'<h5 class="mt-2 mb-2">\1</h5>', llm_html, flags=re.MULTILINE)
        # Bold
        llm_html = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', llm_html)
        # Lists
        llm_html = re.sub(r'^\s*-\s+(.+)$', r'<li>\1</li>', llm_html, flags=re.MULTILINE)
        llm_html = re.sub(r'(<li>.*</li>)', r'<ul>\1</ul>', llm_html, flags=re.DOTALL) # Simplistic but helps separate
        # Line breaks
        llm_html = llm_html.replace('\n', '<br>')
        # Clean up double breaks
        llm_html = llm_html.replace('<br><br>', '<br>')
        
        # Tech Data
        name = tech.get('name', code)
        price = tech.get('price', 0)
        ma5 = tech.get('indicators', {}).get('MA5', 0)
        ma10 = tech.get('indicators', {}).get('MA10', 0)
        ma20 = tech.get('indicators', {}).get('MA20', 0)
        macd = tech.get('indicators', {}).get('MACD', 0)
        rsi = tech.get('indicators', {}).get('RSI', 0)
        
        # Option Data
        iv = option.get('avg_iv', 0)
        pcr = option.get('pcr_oi', 0)
        opt_signal = option.get('signal', '无信号')
        
        # Chain Data
        chain_resonance = chain.get('resonance', '无')
        chain_sectors = ", ".join([s.get('name', '') for s in chain.get('sectors', []) if isinstance(s, dict)])
        
        # News Data (Take top 5 titles)
        news_list = news_data.get('news', [])[:5]
        news_html = ""
        for n in news_list:
            title = n.get('title', '无标题')
            news_html += f'<div class="news-item"><span class="news-title">{title}</span></div>'
            
        if not news_html:
            news_html = '<div class="text-muted small">暂无相关新闻</div>'

        # Score & Header Color
        tech_score = tech.get('score', 0)
        header_class = "border-start border-5 border-success" if tech_score > 0 else ("border-start border-5 border-danger" if tech_score < 0 else "border-start border-5 border-warning")
        
        html_content += f"""
        <div class="row mb-5">
            <div class="col-12">
                <div class="card {header_class}">
                    <div class="card-header d-flex justify-content-between align-items-center">
                        <div>
                            <span class="fs-4 me-2 fw-bold">{name}</span>
                            <span class="badge bg-light text-dark border">{code}</span>
                        </div>
                        <div class="fs-3 fw-bold text-primary">
                            {price}
                        </div>
                    </div>
                    <div class="card-body">
                        <!-- Row 1: Core Metrics -->
                        <div class="row g-4 mb-4">
                            <!-- 1. Technicals (技术面) -->
                            <div class="col-md-4 border-end">
                                <div class="section-title">技术面 (Technicals)</div>
                                <div class="row mb-3">
                                    <div class="col-6">
                                        <div class="metric-label">综合信号</div>
                                        <div class="fw-bold">{tech.get('signal', '无')}</div>
                                    </div>
                                    <div class="col-6 text-end">
                                        <div class="metric-label">趋势状态</div>
                                        <div>{tech.get('patterns', {}).get('trend', {}).get('trend', '无')}</div>
                                    </div>
                                </div>
                                <div class="mb-2 d-flex justify-content-between">
                                    <span>MACD</span>
                                    <span class="fw-bold {'text-danger' if macd < 0 else 'text-success'}">{macd:.2f}</span>
                                </div>
                                <div class="mb-2 d-flex justify-content-between">
                                    <span>RSI</span>
                                    <span class="fw-bold">{rsi:.1f}</span>
                                </div>
                                <div class="mb-2 d-flex justify-content-between">
                                    <span>MA20</span>
                                    <span class="fw-bold">{ma20:.1f}</span>
                                </div>
                                <div id="chart-ma-{code}" class="chart-container" style="height: 120px; margin-top: 10px;"></div>
                            </div>
                            
                            <!-- 2. Options & Sentiment (期权情绪) -->
                            <div class="col-md-4 border-end">
                                <div class="section-title">期权与情绪 (Options)</div>
                                <div class="row mb-3">
                                    <div class="col-6">
                                        <div class="metric-label">隐含波动率 (IV)</div>
                                        <div class="metric-value text-warning">{iv:.1f}%</div>
                                    </div>
                                    <div class="col-6 text-end">
                                        <div class="metric-label">PCR (持仓)</div>
                                        <div class="metric-value">{pcr:.2f}</div>
                                    </div>
                                </div>
                                <div class="mb-3">
                                    <div class="metric-label">期权信号</div>
                                    <div class="fw-bold text-primary">{opt_signal}</div>
                                </div>
                                <div id="gauge-{code}" style="height: 120px;"></div>
                            </div>

                            <!-- 3. News & Chain (新闻与产业链) -->
                            <div class="col-md-4">
                                <div class="section-title">核心利多/利空新闻 (News)</div>
                                <div class="mb-3">
                                    <div class="metric-label">产业链共振: {chain_resonance}</div>
                                </div>
                                <div class="news-list">
                                    {news_html}
                                </div>
                            </div>
                        </div>

                        <!-- Row 2: Advanced Analysis -->
                        <div class="row g-4 mb-4">
                            <!-- 4. Wyckoff (威科夫) - Larger View -->
                            <div class="col-md-8 border-end">
                                <div class="section-title">威科夫形态 (Wyckoff Analysis)</div>
                                <div class="text-center">
                                    {f'<img src="data:image/png;base64,{wyckoff_b64}" class="wyckoff-img" style="max-height: 500px; width: auto; max-width: 100%;">' if wyckoff_b64 else '<div class="text-muted py-5">暂无图表</div>'}
                                </div>
                            </div>
                            
                            <!-- 5. Polymarket (预测市场) -->
                            <div class="col-md-4">
                                <div class="section-title">Polymarket 预测数据</div>
                                <div class="poly-report" style="max-height: 500px;">
                                    {poly_html if poly_html else '暂无相关预测数据'}
                                </div>
                            </div>
                        </div>

                        <!-- Row 3: LLM Deep Analysis -->
                        <div class="row g-4">
                            <div class="col-12">
                                <div class="section-title">🤖 LLM 深度分析报告 (AI Deep Analysis)</div>
                                <div class="p-3 bg-light rounded border" style="font-family: 'Segoe UI', sans-serif; line-height: 1.6;">
                                    {llm_html if llm_html else '<div class="text-muted text-center py-4">暂无深度分析报告</div>'}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <script>
                // Gauge Chart (Tech Score)
                var gaugeChart = echarts.init(document.getElementById('gauge-{code}'));
                gaugeChart.setOption({{
                    series: [{{
                        type: 'gauge',
                        startAngle: 180,
                        endAngle: 0,
                        min: -20,
                        max: 20,
                        splitNumber: 2,
                        itemStyle: {{ color: '#58D9F9' }},
                        progress: {{ show: true, width: 8 }},
                        pointer: {{ show: true, length: '50%', width: 3 }},
                        axisLine: {{ lineStyle: {{ width: 8 }} }},
                        axisTick: {{ show: false }},
                        splitLine: {{ show: false }},
                        axisLabel: {{ show: false }},
                        detail: {{ fontSize: 16, offsetCenter: [0, '0%'], formatter: '{{value}}' }},
                        title: {{ show: true, offsetCenter: [0, '30%'], fontSize: 10, color: '#999', formatter: '多空评分' }},
                        data: [{{ value: {tech_score}, name: '' }}]
                    }}]
                }});
                
                // MA Chart
                var maChart = echarts.init(document.getElementById('chart-ma-{code}'));
                maChart.setOption({{
                    tooltip: {{ trigger: 'axis' }},
                    grid: {{ top: 5, bottom: 20, left: 40, right: 10 }},
                    xAxis: {{ type: 'category', data: ['现价', 'MA5', 'MA10', 'MA20'] }},
                    yAxis: {{ type: 'value', scale: true }},
                    series: [{{
                        type: 'effectScatter',
                        symbolSize: 10,
                        data: [
                            {{ value: {price}, itemStyle: {{ color: '#0d6efd' }} }},
                            {{ value: {ma5}, itemStyle: {{ color: '#adb5bd' }} }},
                            {{ value: {ma10}, itemStyle: {{ color: '#adb5bd' }} }},
                            {{ value: {ma20}, itemStyle: {{ color: '#adb5bd' }} }}
                        ]
                    }}, {{
                        type: 'line',
                        smooth: true,
                        lineStyle: {{ width: 1, type: 'dashed' }},
                        data: [{price}, {ma5}, {ma10}, {ma20}]
                    }}]
                }});
            </script>
        </div>
        """
        
    html_content += """
    </div>
    </body>
    </html>
    """
    
    if target_code:
        out_path = step_result_dir / f"{target_code}_detailed_report.html"
    else:
        out_path = output_dir / "dashboard.html"
        
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    print(f"✅ Analysis Dashboard ({'Single' if target_code else 'Full'}) generated: {out_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default="output/20260212_review")
    parser.add_argument("--code", help="Generate report for specific code only")
    args = parser.parse_args()
    
    generate_dashboard(PROJECT_ROOT / args.dir, args.code)
