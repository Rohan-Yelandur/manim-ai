import os
from abc import ABC, abstractmethod
from anthropic import AsyncAnthropic
from dotenv import load_dotenv
from configs import SYSTEM_PROMPT

load_dotenv()

class LLMClient(ABC):

    def __init__(self, model_code: str):
        self.model_code = model_code

    @abstractmethod
    async def generate(self, query) -> str:
        '''Send a query to the LLM and return the generated text.'''

class ClaudeClient(LLMClient):

    async def generate(self, query):
        client = AsyncAnthropic(api_key=os.environ.get('ANTHROPIC_API_KEY'))
        message = await client.messages.create(
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    'content': query,
                    'role': 'user',
                }
            ],
            model=self.model_code,
            thinking={'type': 'between_tools'},  # Turn off thinking
        )
        return next(block.text for block in message.content if block.type == 'text')