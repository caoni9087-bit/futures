#!/usr/bin/env python3
"""
Step 5: 持仓复盘 (Position Review)
生成持仓复盘模板
"""

import json
from datetime import datetime

def generate_position_template():
    """生成持仓复盘模板"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "5_position",
        "title": "持仓复盘",
        "template": {
            "positions": [
                {
                    "contract": "请填写合约代码",
                    "direction": "多/空",
                    "entry_price": 0,
                    "current_price": 0,
                    "quantity": 0,
                    "pnl": 0,
                    "pnl_pct": 0,
                    "stop_loss": 0,
                    "take_profit": 0,
                    "notes": ""
                }
            ],
            "daily_summary": {
                "total_pnl": 0,
                "win_trades": 0,
                "loss_trades": 0,
                "margin_usage_pct": 0
            },
            "risk_assessment": {
                "max_drawdown": 0,
                "position_concentration": "",
                "correlation_risk": ""
            }
        },
        "checklist": [
            "检查止损是否合理",
            "评估仓位集中度风险",
            "确认保证金充足率",
            "考虑是否需要移仓换月",
            "检查对冲头寸有效性"
        ]
    }
    
    return result

if __name__ == "__main__":
    data = generate_position_template()
    print(json.dumps(data, ensure_ascii=False, indent=2))
