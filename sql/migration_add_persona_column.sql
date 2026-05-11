-- Migration: 为 lin_daiyu_sessions 表增加 persona 列
-- 日期: 2026-05-10
-- 说明: 支持学生助手Agent多角色切换，记录每个会话使用的角色

ALTER TABLE lin_daiyu_sessions
ADD COLUMN persona VARCHAR(32) DEFAULT 'lin_daiyu' COMMENT '角色标识';

-- 更新现有数据：所有存量会话默认属于林黛玉角色
UPDATE lin_daiyu_sessions SET persona = 'lin_daiyu' WHERE persona IS NULL;
