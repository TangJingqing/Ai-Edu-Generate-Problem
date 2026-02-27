CREATE DATABASE IF NOT EXISTS ai_edu;
USE ai_edu;
CREATE TABLE IF NOT EXISTS `exercise_generation_history` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
  `username` VARCHAR(64) NOT NULL COMMENT '用户名(关联用户系统)',
  `topic` VARCHAR(255) NOT NULL COMMENT '生题主题',
  `config_snapshot` JSON NOT NULL COMMENT '生题配置快照(题型/难度/数量)',
  `generated_content` JSON COMMENT '生成的题目内容(完整JSON)，失败时可为空',
  `status` ENUM('success', 'failed', 'partial') NOT NULL DEFAULT 'success' COMMENT '生成状态',
  `error_message` TEXT COMMENT '失败时的错误信息',
  `meta_info` JSON COMMENT '元数据(耗时ms/Token消耗/模型版本)',
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '生题时间',
  INDEX `idx_username` (`username`),
  INDEX `idx_created_at` (`created_at`),
  INDEX `idx_topic` (`topic`(20))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='习题生成历史记录表';
