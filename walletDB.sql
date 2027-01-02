CREATE DATABASE IF NOT EXISTS walletDB;
USE walletDB;

CREATE TABLE accounts (
    account_id        VARCHAR(10) PRIMARY KEY,
    username          VARCHAR(50) UNIQUE NOT NULL,
    full_name         VARCHAR(100) NOT NULL,
    pin               VARCHAR(255) NOT NULL,
    `role`            VARCHAR(10) NOT NULL DEFAULT 'user',
    balance           DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    transaction_limit DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    account_status    VARCHAR(20) NOT NULL DEFAULT 'Active',
    failed_attempts   INT NOT NULL DEFAULT 0,
    locked            TINYINT NOT NULL DEFAULT 0,      -- 0 = False, 1 = True
    locked_until      DATETIME NULL,
    watchlisted       TINYINT NOT NULL DEFAULT 0,      -- 0 = False, 1 = True
    CHECK (`role` IN ('user', 'admin')),
    CHECK (balance >= 0),
    CHECK (transaction_limit >= 0),
    CHECK (failed_attempts >= 0),
    CHECK (locked IN (0, 1)),
    CHECK (watchlisted IN (0, 1))
);

CREATE TABLE ip_records (
    ip_record_id INT AUTO_INCREMENT PRIMARY KEY,
    account_id   VARCHAR(10) NOT NULL,
    ip_address   VARCHAR(45) NOT NULL,
    ip_type      VARCHAR(20) NOT NULL DEFAULT 'usual',
    created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (account_id, ip_address),
    FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE CASCADE
);

CREATE TABLE blocked_ips (
    ip_address VARCHAR(45) PRIMARY KEY,
    reason     VARCHAR(255) NULL,
    blocked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE transactions (
    transaction_id    VARCHAR(20) PRIMARY KEY,
    sender_account    VARCHAR(10) NULL,
    recipient_account VARCHAR(10) NULL,
    sender_input      VARCHAR(50) NOT NULL,            -- raw ID entered, even if invalid
    recipient_input   VARCHAR(50) NOT NULL,            -- raw ID entered, even if invalid
    amount            DECIMAL(12,2) NOT NULL,          -- no > 0 check: rejected <= 0 txns are logged
    direction         VARCHAR(20) NULL DEFAULT 'transfer',
    created_at        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    login_ip          VARCHAR(45) NULL,
    transfer_ip       VARCHAR(45) NULL,
    unusual_activity  TINYINT NOT NULL DEFAULT 0,      -- 0 = False, 1 = True
    risk_score        INT NOT NULL DEFAULT 0,
    screening_result  VARCHAR(20) NULL,
    status            VARCHAR(30) NOT NULL DEFAULT 'Pending',
    decision_reasons  TEXT NULL,
    review_result     VARCHAR(20) NOT NULL DEFAULT 'None',
    archived          TINYINT NOT NULL DEFAULT 0,      -- 0 = False, 1 = True
    CHECK (risk_score BETWEEN 0 AND 100),
    CHECK (unusual_activity IN (0, 1)),
    CHECK (archived IN (0, 1)),
    CHECK (status IN (
        'Pending', 'Approved', 'Rejected', 'Flagged',
        'Cancelled', 'Completed', 'Authentication Failed'
    )),
    CHECK (review_result IN ('None', 'Pending Review', 'Fraud', 'Clear')),
    CHECK (screening_result IS NULL OR screening_result IN ('Approved', 'Flagged', 'High Risk')),
    FOREIGN KEY (sender_account) REFERENCES accounts(account_id) ON DELETE SET NULL,
    FOREIGN KEY (recipient_account) REFERENCES accounts(account_id) ON DELETE SET NULL
);

CREATE TABLE login_events (
    event_id   INT AUTO_INCREMENT PRIMARY KEY,
    account_id VARCHAR(10) NULL,                       -- NULL when username does not exist
    username   VARCHAR(50) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ip_address VARCHAR(45) NOT NULL,
    outcome    VARCHAR(50) NOT NULL,
    FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE SET NULL
);

CREATE TABLE reviews (
    review_id      INT AUTO_INCREMENT PRIMARY KEY,
    transaction_id VARCHAR(20) NOT NULL,
    admin_id       VARCHAR(10) NOT NULL,
    decision       VARCHAR(20) NOT NULL,
    reviewed_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (decision IN ('Fraud', 'Clear')),
    FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id),
    FOREIGN KEY (admin_id) REFERENCES accounts(account_id)
);

-- Optional seed data matching the dummy data in the Python files.
-- Inline comments mark placeholder values that are not defined in those files.
INSERT INTO accounts (
    account_id, username, full_name, pin, `role`,
    balance, transaction_limit, account_status, failed_attempts, locked, watchlisted
) VALUES
    ('A1001', 'amir',      'Muhamd Amir',        '1234', 'user',  5000.00, 6000.00, 'Active', 0, 0, 0),
    ('A1002', 'adila',     'Nur Adila Auni',     '0000', 'user',  2000.00, 6000.00, 'Active', 0, 0, 0), -- placeholder pin & role
    ('A9999', 'scammer01', 'Suspicious Account', '0000', 'user',   100.00, 5000.00, 'Active', 0, 0, 1), -- placeholder pin & role
    ('ADM01', 'admin01',   'Administrator',      '9999', 'admin',    0.00,    0.00, 'Active', 0, 0, 0); -- placeholder account_id, full_name, balance & limit

INSERT INTO ip_records (account_id, ip_address, ip_type) VALUES
    ('A1001', '192.168.1.10', 'usual'),
    ('ADM01', '192.168.1.50', 'usual');

INSERT INTO blocked_ips (ip_address, reason) VALUES
    ('10.0.0.99',    'System blocked IP'),
    ('192.168.1.99', 'System blocked IP');