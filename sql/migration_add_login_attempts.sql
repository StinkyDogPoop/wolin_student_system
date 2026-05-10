-- 迁移：用户表添加登录失败限制字段
-- 日期：2026-05-09
-- 用途：支持登录失败次数限制和账户临时锁定

ALTER TABLE user_info ADD COLUMN failed_login_attempts INT DEFAULT 0 COMMENT '连续登录失败次数';
ALTER TABLE user_info ADD COLUMN locked_until DATETIME NULL COMMENT '账户锁定截止时间';
ALTER TABLE user_info ADD COLUMN last_failed_login DATETIME NULL COMMENT '最近一次登录失败时间';
