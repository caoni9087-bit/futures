"""
输出路径工具模块
统一管理各步骤的输出目录结构

目录结构:
output/YYYYMMDD_review/
├── step_result/           # 各步骤最终结果 (Markdown报告)
│   ├── step0_result.md
│   ├── step1_result.md
│   ├── step2_result.md
│   ├── step3_result.md    # step3_merge汇总
│   ├── step3a_result.md
│   ├── step3b_result.md
│   ├── step3c_result.md
│   ├── step3e_result.md
│   ├── step4_result.md
│   ├── step5_result.md
│   └── step6_result.md
├── step0_*.json           # 原始数据文件
├── step1_*.json
├── step2_*.json
├── step3a_*.json
├── step3b_*.json
├── step3c_*.json
├── step3e_*.json
├── step3e_*_wyckoff.png   # 威科夫图表
├── step3e_*_report.md     # 威科夫详细报告
└── ...
"""

from pathlib import Path
from typing import Tuple


def get_output_paths(output_dir: str, step_name: str) -> Tuple[Path, Path]:
    """
    获取步骤的输出路径
    
    Args:
        output_dir: 输出根目录 (如 output/20260210_review)
        step_name: 步骤名称 (如 step0, step1, step3e等)
        
    Returns:
        (data_dir, result_dir): 数据目录和结果目录
        - data_dir: 存放JSON数据、图表等原始文件
        - result_dir: 存放最终Markdown报告
    """
    base_dir = Path(output_dir)
    data_dir = base_dir
    result_dir = base_dir / "step_result"
    
    # 确保目录存在
    data_dir.mkdir(parents=True, exist_ok=True)
    result_dir.mkdir(parents=True, exist_ok=True)
    
    return data_dir, result_dir


def get_result_filename(step_name: str) -> str:
    """获取结果文件名"""
    return f"{step_name}_result.md"


def get_data_filename(step_name: str) -> str:
    """获取数据文件名"""
    return f"{step_name}_data.json"


def ensure_output_dirs(output_dir: str) -> Path:
    """确保输出目录结构存在"""
    base_dir = Path(output_dir)
    result_dir = base_dir / "step_result"
    
    base_dir.mkdir(parents=True, exist_ok=True)
    result_dir.mkdir(parents=True, exist_ok=True)
    
    return base_dir
