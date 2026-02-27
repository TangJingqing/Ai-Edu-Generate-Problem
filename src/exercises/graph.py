import asyncio
import os
import sys
import httpx
from typing import Annotated, List, Dict, TypedDict, Any, Union, Optional
import operator

# 添加 src 到 sys.path 以允许绝对导入
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END

from exercises.models import InputConfig, Question, ExerciseOutput
from exercises.strategies.single_choice import SingleChoiceStrategy
from exercises.strategies.true_false import TrueFalseStrategy
from exercises.strategies.fill_blank import FillBlankStrategy
from exercises.persistence import persistence_node

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY", "")
base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
model_name = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# 辅助函数：根据需要修正 base_url
if base_url.endswith("/"):
    base_url = base_url[:-1]
if not base_url.endswith("/v1"):
    base_url = f"{base_url}/v1"

http_client = httpx.Client(trust_env=False)
http_async_client = httpx.AsyncClient(trust_env=False)

llm = ChatOpenAI(
    openai_api_key=api_key,
    openai_api_base=base_url,
    model=model_name,
    temperature=1.3,
    streaming=True,
    max_retries=3,
    http_client=http_client,
    http_async_client=http_async_client,
)

class ExerciseState(TypedDict):
    input_config: Union[InputConfig, Dict]
    plan: Dict[str, int]
    generated_items: List[Question]
    valid_items: Annotated[List[Question], operator.add]
    final_output: ExerciseOutput
    retry_count: int
    feedback: Optional[str]

class ValidationReport(BaseModel):
    is_valid: bool = Field(description="题目质量是否合格")
    reason: str = Field(description="如果不合格，请说明原因；如果合格，填'pass'")

async def validate_single_item(item: Question, topic: str) -> tuple[bool, str]:
    parser = JsonOutputParser(pydantic_object=ValidationReport)
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一位考试题目质量保证专家。请根据主题 '{topic}' 验证以下题目。"),
        ("user", "题目: {question}\n\n检查项:\n1. 是否与主题相关\n2. 格式是否正确\n3. 答案是否正确\n\n{format_instructions}")
    ])
    chain = prompt | llm | parser
    try:
        result = await chain.ainvoke({
            "topic": topic,
            "question": item.model_dump_json(),
            "format_instructions": parser.get_format_instructions()
        })
        return result.get('is_valid', True), result.get('reason', '')
    except Exception as e:
        print(f"校验错误: {e}")
        return True, "" # 故障开放以避免死循环

def input_normalize_node(state: ExerciseState):
    config = state.get('input_config')
    
    # 1. 校验并转换为 InputConfig
    if isinstance(config, dict):
        try:
            config = InputConfig(**config)
        except Exception as e:
            print(f"配置校验错误: {e}")
            # 默认回退配置
            config = InputConfig(topic="General", type_counts={"single_choice": 1}, difficulty="medium")

    # 2. 清洗数量（确保非负）
    sanitized_counts = {}
    if not config.type_counts:
        # 如果没有指定数量，默认给一道选择题
        sanitized_counts = {"single_choice": 1}
    else:
        for t, count in config.type_counts.items():
            sanitized_counts[t] = max(0, int(count))
            
    config.type_counts = sanitized_counts

    # 初始化重试状态
    retry_count = state.get('retry_count', 0)
    feedback = state.get('feedback', None)
    # 确保 valid_items 已初始化（虽然 operator.add 会处理它）
    
    return {"input_config": config, "retry_count": retry_count, "feedback": feedback}

def plan_node(state: ExerciseState):
    config = state['input_config']
    # InputConfig 已由 input_normalize_node 保证
    
    plan = {}
    # 仅规划数量 > 0 的题型
    for t, count in config.type_counts.items():
        if count > 0:
            plan[t] = count
        
    return {"plan": plan}

async def generator_node(state: ExerciseState):
    plan = state['plan']
    config = state['input_config']
    feedback = state.get('feedback')
    
    # 策略注册表，用于扩展
    strategies = {
        'single_choice': SingleChoiceStrategy(),
        'true_false': TrueFalseStrategy(),
        'fill_blank': FillBlankStrategy(),
    }
    
    tasks = []
    
    for type_name, count in plan.items():
        if count > 0 and type_name in strategies:
            print(f"正在生成 {count} 道 {type_name} 题目...")
            # 如果有反馈，传递给策略（需要策略更新支持）
            tasks.append(strategies[type_name].generate(
                config.topic, 
                count, 
                config.difficulty, 
                llm,
                feedback=feedback
            ))
        elif type_name not in strategies:
            print(f"警告: 未找到类型 '{type_name}' 的策略")
            
    if not tasks:
        print("未创建生成任务。")
        return {"generated_items": []}

    # 并发执行所有生成任务
    results = await asyncio.gather(*tasks)
    
    all_items = []
    for res in results:
        if res: # 过滤掉 None 或空结果
            all_items.extend(res)
        
    return {"generated_items": all_items}

async def validator_node(state: ExerciseState):
    items = state.get('generated_items', [])
    config = state['input_config']
    retry_count = state.get('retry_count', 0)
    
    # 如果没有生成题目，立即失败
    if not items:
        print("校验失败: 未生成题目。")
        return {"feedback": "未生成任何题目。", "retry_count": retry_count + 1}

    print(f"正在逐题校验 {len(items)} 道题目...")
    
    # 并发校验
    tasks = [validate_single_item(item, config.topic) for item in items]
    results = await asyncio.gather(*tasks)
    
    new_valid = []
    failed_counts = {}
    feedback_msgs = []

    for item, (is_valid, reason) in zip(items, results):
        if is_valid:
            new_valid.append(item)
        else:
            # 按类型统计失败
            failed_counts[item.type] = failed_counts.get(item.type, 0) + 1
            feedback_msgs.append(f"{item.type} validation failed: {reason}")
    
    print(f"校验完成: {len(new_valid)} 通过, {len(items) - len(new_valid)} 失败。")
    
    # 构建重试计划
    new_plan = failed_counts
    
    # 反馈
    feedback = "; ".join(feedback_msgs) if feedback_msgs else None
    
    # 返回有效题目（将通过 operator.add 追加到 state.valid_items）
    # 返回新计划（将覆盖 state.plan）
    return {
        "valid_items": new_valid, 
        "generated_items": [], # 清除本批次生成的题目（可选，但为了清晰起见）
        "plan": new_plan, 
        "feedback": feedback,
        "retry_count": retry_count + (1 if feedback else 0)
    }

def aggregator_node(state: ExerciseState):
    # 使用 state 中累积的 valid_items
    items = state.get('valid_items', [])
        
    config = state['input_config']
    
    # 顺序添加 ID
    for i, item in enumerate(items):
        item.id = f"Q{i+1}"
    
    output = ExerciseOutput(
        items=items,
        summary={
            "topic": config.topic,
            "difficulty": config.difficulty,
            "type_counts": config.type_counts,
            "types": list(config.type_counts.keys()),
            "total_generated": len(items)
        }
    )
    return {"final_output": output}

def should_retry(state: ExerciseState):
    plan = state.get('plan', {})
    retry_count = state.get('retry_count', 0)
    
    # 检查计划中是否有待处理项
    has_pending = any(count > 0 for count in plan.values())
    
    # 如果存在待生成题目且重试次数未过多
    if has_pending and retry_count <= 1:
        print(f"重试生成 (尝试次数 {retry_count})... 计划: {plan}")
        return "generator"
    return "aggregator"

workflow = StateGraph(ExerciseState)
workflow.add_node("input_normalize", input_normalize_node)
workflow.add_node("planner", plan_node)
workflow.add_node("generator", generator_node)
workflow.add_node("validator", validator_node)
workflow.add_node("aggregator", aggregator_node)
workflow.add_node("persistence", persistence_node)

workflow.add_edge(START, "input_normalize")
workflow.add_edge("input_normalize", "planner")
workflow.add_edge("planner", "generator")
workflow.add_edge("generator", "validator")

workflow.add_conditional_edges(
    "validator",
    should_retry,
    {
        "generator": "generator",
        "aggregator": "aggregator"
    }
)

workflow.add_edge("aggregator", "persistence")
workflow.add_edge("persistence", END)

graph = workflow.compile()
