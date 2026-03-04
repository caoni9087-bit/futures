use regex::Regex;
use std::collections::HashMap;
use std::thread;
use std::time::Duration;

use crate::api_config::ApiConfig;
use crate::types::{OptionData, OptionType};

/// Parse a string value to f64, defaulting to 0.0
fn parse_f64(val: &serde_json::Value) -> f64 {
    match val {
        serde_json::Value::Number(n) => n.as_f64().unwrap_or(0.0),
        serde_json::Value::String(s) => s.parse::<f64>().unwrap_or(0.0),
        _ => 0.0,
    }
}

/// Detect Call/Put from option code
/// Supports two formats:
/// - Standard: "fu2509C3000" (C/P embedded between month and strike)
/// - GFEX: "lc2604-C-108000" (dash-separated)
fn detect_option_type(code: &str) -> Option<OptionType> {
    // Try standard format first: 2509C3000 -> C (case insensitive)
    let std_re = Regex::new(r"(?i)\d{3,4}([CP])\d").unwrap();
    if let Some(caps) = std_re.captures(code) {
        if let Some(cp) = caps.get(1).map(|m| m.as_str().to_uppercase()) {
            if cp == "C" {
                return Some(OptionType::Call);
            }
            if cp == "P" {
                return Some(OptionType::Put);
            }
        }
    }

    // Try GFEX format: -C- or -P- (case insensitive)
    let gfex_re = Regex::new(r"(?i)-([CP])-").unwrap();
    if let Some(caps) = gfex_re.captures(code) {
        if let Some(cp) = caps.get(1).map(|m| m.as_str().to_uppercase()) {
            if cp == "C" {
                return Some(OptionType::Call);
            }
            if cp == "P" {
                return Some(OptionType::Put);
            }
        }
    }

    None
}

/// Extract month from option code
/// Supports two formats:
/// - Standard: "fu2509C3000" -> "2509"
/// - GFEX: "lc2604-C-108000" -> "2604"
fn extract_month(code: &str) -> Option<String> {
    // Try GFEX format first: lc2604-C-108000 (case insensitive)
    let gfex_re = Regex::new(r"(?i)[a-zA-Z]+(\d{4})-([CP])-(\d+)").unwrap();
    if let Some(caps) = gfex_re.captures(code) {
        if let Some(month) = caps.get(1).map(|m| m.as_str()) {
            return Some(month.to_string());
        }
    }

    // Try standard format: fu2509C3000 or CF509C12000 (case insensitive)
    let std_re = Regex::new(r"(?i)[a-zA-Z]+(\d{3,4})[CP]").unwrap();
    std_re.captures(code).map(|caps| {
        let digits = caps.get(1).unwrap().as_str();
        if digits.len() == 3 {
            format!("2{}", digits)
        } else {
            digits.to_string()
        }
    })
}

/// Fetch all options for a product from the eastmoney API
pub fn fetch_all_options(config: &ApiConfig) -> Result<Vec<OptionData>, String> {
    let client = reqwest::blocking::Client::builder()
        .timeout(Duration::from_secs(10))
        .build()
        .map_err(|e| format!("Failed to create HTTP client: {}", e))?;

    let fields = "dm,p,ccl,vol,xqj,delta,gamma,vega,theta,rho,yhbdl";
    let max_pages = 10;
    let mut all_options: Vec<OptionData> = Vec::new();

    for page in 0..max_pages {
        let url = format!(
            "{}?field={}&orderBy=dm&sort=asc&pageSize=100&pageIndex={}&variety={}",
            config.base_url, fields, page, config.variety
        );

        eprintln!("📡 Fetching page {} ...", page);

        let resp = client
            .get(&url)
            .send()
            .map_err(|e| format!("HTTP request failed (page {}): {}", page, e))?;

        if !resp.status().is_success() {
            return Err(format!("HTTP {} on page {}", resp.status(), page));
        }

        let body: serde_json::Value = resp
            .json()
            .map_err(|e| format!("JSON parse failed (page {}): {}", page, e))?;

        let list = match body.get("list").and_then(|v| v.as_array()) {
            Some(arr) => arr,
            None => break,
        };

        if list.is_empty() {
            break;
        }

        for item in list {
            let obj = match item.as_object() {
                Some(o) => o,
                None => continue,
            };

            let code = match obj.get("dm").and_then(|v| v.as_str()) {
                Some(s) => s.to_string(),
                None => continue,
            };

            let opt_type = match detect_option_type(&code) {
                Some(t) => t,
                None => continue,
            };

            let month = match extract_month(&code) {
                Some(m) => m,
                None => continue,
            };

            let item_map: HashMap<&str, &serde_json::Value> = obj.iter()
                .map(|(k, v)| (k.as_str(), v))
                .collect();

            all_options.push(OptionData {
                code,
                price: parse_f64(item_map.get("p").copied().unwrap_or(&serde_json::Value::Null)),
                oi: parse_f64(item_map.get("ccl").copied().unwrap_or(&serde_json::Value::Null)),
                volume: parse_f64(item_map.get("vol").copied().unwrap_or(&serde_json::Value::Null)),
                strike: parse_f64(item_map.get("xqj").copied().unwrap_or(&serde_json::Value::Null)),
                iv: parse_f64(item_map.get("yhbdl").copied().unwrap_or(&serde_json::Value::Null)),
                delta: parse_f64(item_map.get("delta").copied().unwrap_or(&serde_json::Value::Null)),
                gamma: parse_f64(item_map.get("gamma").copied().unwrap_or(&serde_json::Value::Null)),
                vega: parse_f64(item_map.get("vega").copied().unwrap_or(&serde_json::Value::Null)),
                theta: parse_f64(item_map.get("theta").copied().unwrap_or(&serde_json::Value::Null)),
                rho: parse_f64(item_map.get("rho").copied().unwrap_or(&serde_json::Value::Null)),
                opt_type,
                month,
            });
        }

        if list.len() < 100 {
            break;
        }

        // Rate limit: 100ms between pages
        thread::sleep(Duration::from_millis(100));
    }

    eprintln!("📊 Fetched {} options total", all_options.len());
    Ok(all_options)
}

/// Filter options to only include the first N months (sorted chronologically)
pub fn filter_months(options: &[OptionData], num_months: usize) -> Vec<OptionData> {
    let mut months: Vec<String> = options.iter().map(|o| o.month.clone()).collect();
    months.sort();
    months.dedup();
    let keep: std::collections::HashSet<&String> = months.iter().take(num_months).collect();
    options
        .iter()
        .filter(|o| keep.contains(&o.month))
        .cloned()
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_detect_call() {
        assert_eq!(detect_option_type("fu2509C3000"), Some(OptionType::Call));
        assert_eq!(detect_option_type("cu2509C70000"), Some(OptionType::Call));
    }

    #[test]
    fn test_detect_put() {
        assert_eq!(detect_option_type("fu2509P3000"), Some(OptionType::Put));
        assert_eq!(detect_option_type("ni2602P100000"), Some(OptionType::Put));
    }

    #[test]
    fn test_detect_invalid() {
        assert_eq!(detect_option_type("invalid"), None);
        assert_eq!(detect_option_type("fu2509X3000"), None);
    }

    #[test]
    fn test_extract_month_4digit() {
        assert_eq!(extract_month("fu2509C3000"), Some("2509".to_string()));
        assert_eq!(extract_month("cu2602P70000"), Some("2602".to_string()));
    }

    #[test]
    fn test_extract_month_3digit() {
        assert_eq!(extract_month("CF509C12000"), Some("2509".to_string()));
        assert_eq!(extract_month("SR601P5000"), Some("2601".to_string()));
    }

    #[test]
    fn test_extract_month_invalid() {
        assert_eq!(extract_month("invalid"), None);
    }

    #[test]
    fn test_filter_months() {
        let options = vec![
            OptionData {
                code: "a".into(), price: 1.0, strike: 100.0, iv: 0.2, delta: 0.5,
                gamma: 0.0, vega: 0.0, theta: 0.0, rho: 0.0, oi: 0.0, volume: 0.0,
                opt_type: OptionType::Call, month: "2509".into(),
            },
            OptionData {
                code: "b".into(), price: 1.0, strike: 100.0, iv: 0.2, delta: 0.5,
                gamma: 0.0, vega: 0.0, theta: 0.0, rho: 0.0, oi: 0.0, volume: 0.0,
                opt_type: OptionType::Call, month: "2510".into(),
            },
            OptionData {
                code: "c".into(), price: 1.0, strike: 100.0, iv: 0.2, delta: 0.5,
                gamma: 0.0, vega: 0.0, theta: 0.0, rho: 0.0, oi: 0.0, volume: 0.0,
                opt_type: OptionType::Call, month: "2511".into(),
            },
        ];
        let filtered = filter_months(&options, 2);
        assert_eq!(filtered.len(), 2);
        assert!(filtered.iter().all(|o| o.month == "2509" || o.month == "2510"));
    }
}
