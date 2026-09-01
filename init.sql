-- Research & Study System - Database Init Script (Python version)
-- Run: mysql -u root -p < init.sql

CREATE DATABASE IF NOT EXISTS research_system_py DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE research_system_py;

-- User
CREATE TABLE IF NOT EXISTS `user` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `login_method` INT NOT NULL COMMENT '登录方式: 1-微信 2-短信 3-密码',
    `openid` VARCHAR(64) UNIQUE COMMENT '微信openid',
    `alipay_id` VARCHAR(64) COMMENT '支付宝id',
    `mobile` VARCHAR(128) COMMENT '手机号(AES加密)',
    `username` VARCHAR(30) UNIQUE COMMENT '用户名',
    `password` VARCHAR(128) COMMENT '密码(bcrypt)',
    `role` INT NOT NULL DEFAULT 1 COMMENT '角色: 1-用户 2-管理员 3-超级管理员',
    `status` INT NOT NULL DEFAULT 0 COMMENT '状态: -1-禁用 0-正常 1-待审核',
    `nick_name` VARCHAR(30) COMMENT '昵称',
    `avatar_url` VARCHAR(2083) COMMENT '头像URL',
    `personal_school` INT DEFAULT 0 COMMENT '报名方式: 0-个人 1-学校',
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `last_login_time` DATETIME
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Course
CREATE TABLE IF NOT EXISTS `course` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(40) NOT NULL COMMENT '课程名称',
    `creator` INT NOT NULL COMMENT '创建者id',
    `topic` VARCHAR(30) NOT NULL COMMENT '课程主题',
    `student` VARCHAR(30) NOT NULL COMMENT '面向人群',
    `duration_day` INT NOT NULL COMMENT '持续天数',
    `duration_night` INT NOT NULL COMMENT '持续夜晚数',
    `position` VARCHAR(20) NOT NULL COMMENT '课程地点',
    `weight` INT NOT NULL DEFAULT 0 COMMENT '权重',
    `introduction` VARCHAR(2000) NOT NULL COMMENT '课程介绍',
    `feature` VARCHAR(2000) NOT NULL COMMENT '课程特色',
    `service` VARCHAR(2000) COMMENT '课程服务/封面图片',
    `schedule` VARCHAR(2000) COMMENT '课程安排/搜索关键词',
    `home_foreign` INT NOT NULL DEFAULT 0 COMMENT '0-国内 1-国外',
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Course Rule
CREATE TABLE IF NOT EXISTS `course_rule` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `course_id` INT NOT NULL COMMENT '课程id',
    `departure_location` VARCHAR(50) NOT NULL COMMENT '出发地',
    `departure_time` DATETIME NOT NULL COMMENT '出发时间',
    `price` DECIMAL(10,2) NOT NULL COMMENT '价格(元)',
    `original_price` DECIMAL(10,2) NOT NULL COMMENT '原价(元)',
    `registration_deadline` DATETIME NULL COMMENT '报名截止时间',
    `start_time` DATETIME NULL COMMENT '课程开始时间',
    `end_time` DATETIME NULL COMMENT '课程结束时间',
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`course_id`) REFERENCES `course`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Course Picture
CREATE TABLE IF NOT EXISTS `course_picture` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `course_id` INT NOT NULL,
    `url` VARCHAR(2083) NOT NULL COMMENT '图片URL',
    FOREIGN KEY (`course_id`) REFERENCES `course`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Course Rule Picture
CREATE TABLE IF NOT EXISTS `course_rule_picture` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `course_rule_id` INT NOT NULL,
    `url` VARCHAR(2083) NOT NULL COMMENT '图片URL',
    FOREIGN KEY (`course_rule_id`) REFERENCES `course_rule`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Course User
CREATE TABLE IF NOT EXISTS `course_user` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `course_id` INT NOT NULL,
    `user_id` INT NOT NULL,
    `status` INT NOT NULL DEFAULT 0 COMMENT '参加状态: 0-已报名 1-已完成 2-取消',
    FOREIGN KEY (`course_id`) REFERENCES `course`(`id`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Students
CREATE TABLE IF NOT EXISTS `students` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(30) NOT NULL COMMENT '姓名',
    `gender` INT COMMENT '性别',
    `height` INT COMMENT '身高cm',
    `cloth` VARCHAR(30) COMMENT '衣服尺码',
    `birthday` DATETIME COMMENT '生日',
    `grade` VARCHAR(30) COMMENT '年级',
    `classes` VARCHAR(30) COMMENT '班级',
    `minzu` VARCHAR(30) COMMENT '民族',
    `mobile` VARCHAR(128) COMMENT '手机号(AES加密)',
    `id_type` INT COMMENT '证件类型',
    `id_card` VARCHAR(256) COMMENT '身份证号(AES加密)',
    `health_status` INT COMMENT '健康状况',
    `education` VARCHAR(30) COMMENT '学校/教育',
    `discount` INT COMMENT '折扣',
    `allergy` VARCHAR(500) COMMENT '过敏史'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Guardian
CREATE TABLE IF NOT EXISTS `guardian` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `mobile` VARCHAR(128) COMMENT '手机号(AES加密)',
    `name` VARCHAR(30) COMMENT '姓名',
    `role` INT COMMENT '角色: 1-父亲 2-母亲 3-其他',
    `id_type` INT COMMENT '证件类型',
    `id_card` VARCHAR(256) COMMENT '身份证号(AES加密)'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Orders
CREATE TABLE IF NOT EXISTS `orders` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `code` VARCHAR(64) NOT NULL UNIQUE COMMENT '订单流水号',
    `course_id` INT NOT NULL,
    `course_rule_id` INT NOT NULL,
    `user_id` INT NOT NULL,
    `departure_time` DATETIME NOT NULL COMMENT '用户出发时间',
    `original_price` DECIMAL(10,2) NOT NULL COMMENT '原价(元)',
    `discount_price` DECIMAL(10,2) NOT NULL COMMENT '折扣价(元)',
    `num` INT NOT NULL COMMENT '购买数量',
    `status` INT NOT NULL COMMENT '订单状态: 0-已取消 1-初始 2-未支付 3-成功 4-退款 5-其他',
    `pay_method` INT COMMENT '支付方式: 1-微信 2-支付宝',
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `pay_time` DATETIME,
    `comment` TEXT COMMENT '退款理由',
    `refund_time` DATETIME,
    `on_off` INT NOT NULL DEFAULT 0 COMMENT '0-线上 1-线下',
    `course_picture` VARCHAR(2083) COMMENT '课程照片',
    `personal_school` INT NOT NULL DEFAULT 0 COMMENT '0-个人 1-学校',
    `updated` INT NOT NULL DEFAULT 0 COMMENT '0-未更新 1-已更新',
    FOREIGN KEY (`course_id`) REFERENCES `course`(`id`),
    FOREIGN KEY (`course_rule_id`) REFERENCES `course_rule`(`id`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Order Student
CREATE TABLE IF NOT EXISTS `order_student` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `order_id` INT NOT NULL,
    `student_id` INT NOT NULL,
    FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`),
    FOREIGN KEY (`student_id`) REFERENCES `students`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Order Guardian
CREATE TABLE IF NOT EXISTS `order_guardian` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `order_id` INT NOT NULL,
    `guardian_id` INT NOT NULL,
    FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`),
    FOREIGN KEY (`guardian_id`) REFERENCES `guardian`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Post
CREATE TABLE IF NOT EXISTS `post` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `content` TEXT NOT NULL COMMENT '帖子内容',
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `like_count` INT DEFAULT 0 COMMENT '点赞数',
    `comment_count` INT DEFAULT 0 COMMENT '评论数',
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Post Picture
CREATE TABLE IF NOT EXISTS `post_picture` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `post_id` INT NOT NULL,
    `url` VARCHAR(2083) NOT NULL,
    FOREIGN KEY (`post_id`) REFERENCES `post`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Post Liker
CREATE TABLE IF NOT EXISTS `post_liker` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `post_id` INT NOT NULL,
    `user_id` INT NOT NULL,
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`post_id`) REFERENCES `post`(`id`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Comment
CREATE TABLE IF NOT EXISTS `comment` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `post_id` INT NOT NULL COMMENT '帖子id',
    `user_id` INT NOT NULL COMMENT '评论者id',
    `content` TEXT NOT NULL COMMENT '评论内容',
    `parent_id` INT DEFAULT 0 COMMENT '父评论id',
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`post_id`) REFERENCES `post`(`id`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- School
CREATE TABLE IF NOT EXISTS `school` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(100) NOT NULL COMMENT '学校名称',
    `address` VARCHAR(200) COMMENT '学校地址',
    `contact` VARCHAR(30) COMMENT '联系人',
    `mobile` VARCHAR(128) COMMENT '联系电话(AES加密)',
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Information
CREATE TABLE IF NOT EXISTS `information` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `title` VARCHAR(100) NOT NULL COMMENT '资讯标题',
    `content` TEXT NOT NULL COMMENT '资讯内容',
    `cover_url` VARCHAR(2083) COMMENT '封面图',
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `publish_time` DATETIME COMMENT '发布时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- SMS Verify Code
CREATE TABLE IF NOT EXISTS `sms_verify_code` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `mobile` VARCHAR(128) NOT NULL COMMENT '手机号(加密)',
    `code` VARCHAR(6) NOT NULL COMMENT '验证码',
    `expired_time` DATETIME NOT NULL COMMENT '过期时间',
    `used` INT DEFAULT 0 COMMENT '0-未使用 1-已使用',
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
