from typing import List
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import BaseModel, Field
from exercises.strategies.base import BaseStrategy
from exercises.models import Question

class SingleChoiceItem(BaseModel):
    prompt: str = Field(description="题干")
    options: List[str] = Field(description="4个选项的列表，例如 ['A. 选项1', 'B. 选项2', ...]")
    answer: str = Field(description="正确选项字母 (A, B, C, 或 D)")
    explanation: str = Field(description="答案解析")

class SingleChoiceList(BaseModel):
    items: List[SingleChoiceItem]

class SingleChoiceStrategy(BaseStrategy):
    async def generate(self, topic: str, count: int, difficulty: str, llm: BaseChatModel, feedback: str = None) -> List[Question]:
        parser = JsonOutputParser(pydantic_object=SingleChoiceList)
        
        feedback_instruction = ""
        if feedback:
            feedback_instruction = f"\n注意：上一次生成存在质量问题，请修复：{feedback}\n"

        system_prompt = (
            "你是一位专为大学生出题的考试专家。"
            "请生成 {count} 道关于 '{topic}' 的单项选择题，难度为 {difficulty}。\n"
            f"{feedback_instruction}"
            "每道题必须有 A, B, C, D 四个选项。\n"
            "确保干扰项具有迷惑性但合理。\n"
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
            # 处理结果直接为列表的情况（偶尔发生）
            items = result['items'] if isinstance(result, dict) and 'items' in result else result
            if not isinstance(items, list):
                items = []

            for item in items:
                # 基本校验以确保是字典
                if not isinstance(item, dict):
                    continue
                    
                questions.append(Question(
                    id="", # 稍后分配
                    type="single_choice",
                    prompt=item.get('prompt', ''),
                    options=item.get('options', []),
                    answer=item.get('answer', ''),
                    explanation=item.get('explanation', '')
                ))
            return questions
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"Error generating single choice questions: {e}")
            # 在真实应用中，我们可能希望抛出异常或返回部分结果
            return []
