from exercises.graph import graph
from exercises.models import InputConfig

class ExerciseService:
    async def generate_exercises(self, config: dict):
        """
        用Langgraph工作流生成习题
        """
        print(f"DEBUG: Invoking graph with config: {config}")
        try:
            result = await graph.ainvoke({"input_config": config})
            
            if "final_output" in result:
                return result["final_output"].model_dump()
            else:
                return None
        except Exception as e:
            print(f"Error invoking graph: {e}")
            raise e
