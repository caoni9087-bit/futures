import os
import requests
import json
import logging
from typing import Optional, List, Dict, Any

class LLMClient:
    """
    A simple client for interacting with OpenAI-compatible LLM APIs.
    Configuration is read from environment variables:
    - OPENAI_API_KEY: Required for authentication (if the API requires it)
    - OPENAI_BASE_URL: Defaults to "https://api.openai.com/v1"
    - LLM_MODEL: Defaults to "gpt-4o"
    """
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.model = os.getenv("LLM_MODEL", "gpt-4o")
        self.timeout = int(os.getenv("LLM_TIMEOUT", "60"))
        
        # Setup logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)

    def one_chat(self, prompt: str, system_prompt: str = "You are a helpful assistant.") -> str:
        """
        Send a single prompt to the LLM and get the response text.
        
        Args:
            prompt: The user prompt.
            system_prompt: Optional system prompt (default: "You are a helpful assistant.")
            
        Returns:
            The content of the assistant's response.
        """
        if not self.api_key and "localhost" not in self.base_url and "127.0.0.1" not in self.base_url:
            self.logger.warning("OPENAI_API_KEY environment variable not set. This might cause authentication errors.")
        
        headers = {
            "Content-Type": "application/json"
        }
        
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
            
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7
        }
        
        try:
            url = f"{self.base_url}/chat/completions"
            self.logger.info(f"Calling LLM API: {url} (Model: {self.model})")
            
            response = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            if "choices" in data and len(data["choices"]) > 0:
                content = data["choices"][0]["message"]["content"]
                return content
            else:
                error_msg = f"Unexpected API response format: {json.dumps(data)}"
                self.logger.error(error_msg)
                return f"Error: {error_msg}"
                
        except requests.exceptions.RequestException as e:
            error_msg = f"LLM API Request Failed: {str(e)}"
            self.logger.error(error_msg)
            if hasattr(e, 'response') and e.response is not None:
                self.logger.error(f"Response: {e.response.text}")
            return f"Error calling LLM: {str(e)}"
        except Exception as e:
            error_msg = f"Unexpected error during LLM call: {str(e)}"
            self.logger.error(error_msg)
            return f"Error: {str(e)}"

# Example usage
if __name__ == "__main__":
    client = LLMClient()
    print(f"Testing connection to {client.base_url} with model {client.model}...")
    response = client.one_chat("Hello, are you ready for financial analysis?")
    print("-" * 50)
    print(response)
    print("-" * 50)
