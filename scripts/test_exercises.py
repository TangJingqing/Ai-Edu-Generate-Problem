import asyncio
import sys
import os

# 取消设置代理变量以避免“连接被拒绝”错误
for key in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "all_proxy", "NO_PROXY", "no_proxy"]:
    if key in os.environ:
        del os.environ[key]

# 将 src 添加到路径
sys.path.append(os.path.join(os.path.dirname(__file__), "../src"))

from exercises.graph import graph
from exercises.models import InputConfig

async def main():
    config = InputConfig(
        topic="Linear Algebra: Eigenvalues",
        types=["single_choice", "true_false", "fill_blank"],
        difficulty="medium",
        type_counts={"single_choice": 2, "true_false": 2, "fill_blank": 2}
    )
    
    inputs = {"input_config": config}
    
    print("Starting generation...")
    async for event in graph.astream(inputs):
        for key, value in event.items():
            print(f"Finished Node: {key}")
            if key == "generator":
                print(f"Generated {len(value.get('generated_items', []))} items.")
            
    print("\nGeneration Complete.")
    
    # 运行 invoke 以正确获取最终状态
    final_state = await graph.ainvoke(inputs)
    print("\nFinal Output JSON:")
    print(final_state['final_output'].model_dump_json(indent=2))

if __name__ == "__main__":
    asyncio.run(main())
