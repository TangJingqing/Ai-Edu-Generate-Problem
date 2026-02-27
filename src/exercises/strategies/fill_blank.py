from typing import List, Union
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import BaseModel, Field
from exercises.strategies.base import BaseStrategy
from exercises.models import Question

class FillBlankItem(BaseModel):
    prompt: str = Field(description="包含空格的题目（例如使用 ____）")
    answer: Union[str, List[str]] = Field(description="空格的正确答案")
    explanation: str = Field(description="解析")

class FillBlankList(BaseModel):
    items: List[FillBlankItem]

class FillBlankStrategy(BaseStrategy):
    async def generate(self, topic: str, count: int, difficulty: str, llm: BaseChatModel, feedback: str = None) -> List[Question]:
        parser = JsonOutputParser(pydantic_object=FillBlankList)
        
        feedback_instruction = ""
        if feedback:
            feedback_instruction = f"\n注意：上一次生成存在质量问题，请修复：{feedback}\n"

        system_prompt = (
            "你是一位专为大学生出题的考试专家。"
            "请生成 {count} 道关于 '{topic}' 的填空题，难度为 {difficulty}。\n"
            f"{feedback_instruction}"
            "请使用 '____' 来表示题目中的空缺。\n"
            "{format_instructions}"
        )
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("user", "现在开始生成题目。")
        ])
        
        chain = prompt | llm | parser
        
        try:
            result = await chain.ainvoke({
                "topic": topic, 
                "count": count, 
                "difficulty": difficulty,
                "format_instructions": parser.get_format_instructions()
            })
            
            questions = []
            items = result['items'] if isinstance(result, dict) and 'items' in result else result
            if not isinstance(items, list):
                items = []

            for item in items:
                if not isinstance(item, dict):
                    continue
                questions.append(Question(
                    id="",
                    type="fill_blank",
                    prompt=item.get('prompt', ''),
                    answer=item.get('answer', ''),
                    explanation=item.get('explanation', '')
                ))
            return questions
        except Exception as e:
            print(f"Error generating fill blank questions: {e}")
            return []
