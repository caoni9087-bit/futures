use std::env;

const DEFAULT_MODEL: &str = "ep-20251128143024-n2djf";
const DEFAULT_TIMEOUT: u64 = 120;

pub struct LlmClient {
    api_key: Option<String>,
    model: String,
    timeout: u64,
}

impl LlmClient {
    pub fn from_env() -> Self {
        LlmClient {
            api_key: env::var("VOLCENGINE_API_KEY")
                .ok()
                .or_else(|| env::var("OPENAI_API_KEY").ok()),
            model: env::var("VOLCENGINE_MODEL_SEED")
                .ok()
                .unwrap_or_else(|| {
                    env::var("LLM_MODEL").ok().unwrap_or_else(|| DEFAULT_MODEL.to_string())
                }),
            timeout: env::var("LLM_TIMEOUT").ok().and_then(|s| s.parse().ok()).unwrap_or(DEFAULT_TIMEOUT),
        }
    }

    /// Analyze multiple combos in a single API call (batch mode)
    pub fn analyze_batch(&self, product: &str, combos: &[String]) -> Result<Vec<String>, String> {
        let api_key = match &self.api_key {
            Some(k) => k,
            None => return Err("VOLCENGINE_API_KEY not set".to_string()),
        };

        if combos.is_empty() {
            return Ok(Vec::new());
        }

        // Build the batch prompt
        let combos_text = combos
            .iter()
            .enumerate()
            .map(|(i, c)| format!("【组合{}】\n{}", i + 1, c))
            .collect::<Vec<_>>()
            .join("\n\n");

        let system_prompt = r#"你是期权交易专家。分析给定的多个价差组合，对每个组合简要说明：
1. 结构和风险收益特征
2. 适合的市场环境
3. 主要风险点

用2-3句话简洁回答每个组合。
格式要求：每个组合的分析以【组合N分析】开头，分析内容紧随其后。"#;

        let user_prompt = format!(
            "品种: {}\n\n共{}个组合需要分析：\n\n{}",
            product, combos.len(), combos_text
        );

        let client = reqwest::blocking::Client::builder()
            .timeout(std::time::Duration::from_secs(self.timeout))
            .build()
            .map_err(|e| format!("HTTP client error: {}", e))?;

        // VolcEngine uses OpenAI-compatible endpoint
        let url = "https://ark.cn-beijing.volces.com/api/v3/chat/completions";

        let body = serde_json::json!({
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.7
        });

        let resp = client
            .post(url)
            .header("Content-Type", "application/json")
            .header("Authorization", format!("Bearer {}", api_key))
            .json(&body)
            .send()
            .map_err(|e| format!("Request failed: {}", e))?;

        if !resp.status().is_success() {
            let status = resp.status();
            let text = resp.text().unwrap_or_default();
            return Err(format!("API error {}: {}", status, text));
        }

        let json: serde_json::Value = resp.json().map_err(|e| format!("JSON parse error: {}", e))?;

        let content = json
            .get("choices")
            .and_then(|c| c.as_array())
            .and_then(|arr| arr.first())
            .and_then(|c| c.get("message"))
            .and_then(|m| m.get("content"))
            .and_then(|c| c.as_str())
            .ok_or_else(|| "Unexpected API response format".to_string())?
            .to_string();

        // Parse the batch response into individual analyses
        let analyses: Vec<String> = content
            .split("【组合")
            .skip(1) // Skip the part before first 【组合
            .map(|s| {
                // Remove the "N分析】" prefix and get the content
                if let Some(pos) = s.find("】") {
                    s[pos + 3..].trim().to_string()
                } else {
                    s.trim().to_string()
                }
            })
            .collect();

        // If parsing failed, return the whole content for each combo
        if analyses.len() != combos.len() {
            eprintln!("   Warning: Batch parse mismatch, using fallback");
            return Ok(vec![content; combos.len()]);
        }

        Ok(analyses)
    }
}
