from sqlalchemy import Column, Integer, String, JSON, DateTime, Enum, Text, BigInteger
from sqlalchemy.sql import func
from .db import Base, SessionLocal
import json
from exercises.models import InputConfig, ExerciseOutput

class ExerciseHistory(Base):
    __tablename__ = "exercise_generation_history"

    id = Column(BigInteger, primary_key=True, index=True)
    username = Column(String(64), nullable=False)
    topic = Column(String(255), nullable=False)
    config_snapshot = Column(JSON, nullable=False)
    generated_content = Column(JSON, nullable=True)
    status = Column(Enum('success', 'failed', 'partial'), default='success')
    error_message = Column(Text, nullable=True)
    meta_info = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

def persistence_node(state):
    print("DEBUG: 进入持久化节点 (persistence_node)")
    try:
        config = state.get("input_config")
        # 确保 config 是字典
        if hasattr(config, "model_dump"):
            config_dict = config.model_dump()
        else:
            config_dict = config if config else {}
            
        topic = config_dict.get("topic", "Unknown")
        username = config_dict.get("username", "guest")
        
        final_output = state.get("final_output")
        
        status = "success"
        content_json = None
        
        if final_output:
            if hasattr(final_output, "model_dump"):
                content_json = final_output.model_dump()
            else:
                content_json = final_output
        else:
            status = "failed"
        
        # 元信息
        meta = {"version": "1.0", "source": "langgraph"}
        
        db = SessionLocal()
        try:
            history = ExerciseHistory(
                username=username,
                topic=topic,
                config_snapshot=config_dict,
                generated_content=content_json,
                status=status,
                meta_info=meta
            )
            db.add(history)
            db.commit()
            print(f"DEBUG: 已保存历史记录，ID: {history.id}")
        except Exception as e:
            print(f"保存历史记录时出错: {e}")
            db.rollback()
        finally:
            db.close()
            
    except Exception as e:
        print(f"持久化节点发生严重错误: {e}")
        
    return {}
