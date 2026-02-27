from typing import List, Optional, Union, Dict, Literal
from pydantic import BaseModel, Field
from datetime import datetime

class InputConfig(BaseModel):
    topic: str = Field(description="生成习题的主题")
    difficulty: Literal['easy', 'medium', 'hard'] = Field(description="难度等级")
    type_counts: Dict[str, int] = Field(description="各题型数量，如 {'single_choice': 5, 'true_false': 3}")
    username: str = Field(default="guest", description="请求生成的用户名")

class Question(BaseModel):
    id: str = Field(description="题目唯一ID")
    type: str = Field(description="题型")
    prompt: str = Field(description="题干")
    options: Optional[List[str]] = Field(default=None, description="选项（用于选择题）")
    answer: Union[str, bool, List[str], float, int] = Field(description="参考答案")
    explanation: Optional[str] = Field(default=None, description="解析")
    solution_steps: Optional[str] = Field(default=None, description="解题步骤（用于计算题）")
    rubric: Optional[str] = Field(default=None, description="评分细则（用于主观题）")
    metadata: Optional[Dict] = Field(default_factory=dict, description="元数据")

class ExerciseOutput(BaseModel):
    items: List[Question]
    summary: Dict
    version: str = "1.0.0"
    generated_at: str = Field(default_factory=lambda: datetime.now().isoformat())

class ExerciseGenerationRequest(BaseModel):
    topic: str
    difficulty: str = "medium"
    type_counts: Dict[str, int] = {"single_choice": 5}
    username: str = "guest"
