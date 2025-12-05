use flask_application;

DROP TABLE IF EXISTS user;

CREATE TABLE user (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
	web_role VARCHAR(255) NOT NULL,
    job_department VARCHAR(255) NOT NULL,
    document_permission VARCHAR(255) NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_user_email ON user(email);

DROP TABLE IF EXISTS conversation_history;

CREATE TABLE conversation_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    session_id VARCHAR(255) NOT NULL,
    message_type ENUM('user', 'ai') NOT NULL,
    message TEXT NOT NULL,
    message_source TEXT NOT NULL,
	timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);


CREATE INDEX idx_conversation_author ON conversation_history(user_id);