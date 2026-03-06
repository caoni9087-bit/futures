import os
import requests
import json
import logging
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class LLMClient:
    """
    A simple client for interacting with OpenAI-compatible LLM APIs.
    Configuration is read from environment variables (.env).
    """
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.model = os.getenv("LLM_MODEL", "gpt-4o")
        self.timeout = int(os.getenv("LLM_TIMEOUT", "300"))
        
        # Setup logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)

    def chat(self, messages: List[Dict[str, Any]], temperature: float = 0.7, max_tokens: Optional[int] = None) -> str:
        """
        Send a full conversation history (messages) to the LLM.
        Supports multimodal content if structured correctly in 'messages'.
        
        Args:
            messages: List of message dictionaries (role, content).
            temperature: Sampling temperature.
            max_tokens: Max tokens to generate.
            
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
            "messages": messages,
            "temperature": temperature
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens
        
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
            # Raise exception so caller can handle it or exit
            raise e
        except Exception as e:
            error_msg = f"Unexpected error during LLM call: {str(e)}"
            self.logger.error(error_msg)
            raise e

    def one_chat(self, prompt: str, system_prompt: str = "You are a helpful assistant.") -> str:
        """
        Send a single prompt to the LLM and get the response text.
        Wrapper around chat() for simple text-only use cases.
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
        try:
            return self.chat(messages)
        except Exception as e:
            return f"Error: {str(e)}"

# Example usage
if __name__ == "__main__":
    client = LLMClient()
    print(f"Testing connection to {client.base_url} with model {client.model}...")
    response = client.one_chat("Hello, are you ready for financial analysis?")
    print("-" * 50)
    print(response)
    print("-" * 50)
