from abc import ABC, abstractmethod
from typing import List
from langchain_core.language_models.chat_models import BaseChatModel
from exercises.models import Question

class BaseStrategy(ABC):
    @abstractmethod
    async def generate(self, topic: str, count: int, difficulty: str, llm: BaseChatModel, feedback: str = None) -> List[Question]:
        """
        生成特定类型的题目。
        
        Args:
            topic: 习题主题。
            count: 生成数量。
            difficulty: 难度等级 (easy, medium, hard)。
            llm: 使用的语言模型。
            feedback: 可选的反馈信息，来自上一次失败的尝试。
            
        Returns:
            生成的 Question 对象列表。
        """
        pass
