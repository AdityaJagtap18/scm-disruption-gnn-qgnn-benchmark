-- Local-dev-only seed users, one per persona role, password "devpassword123"
-- for all four. pgcrypto's gen_salt('bf') produces a standard bcrypt hash
-- ($2a$ prefix) that Spring Security's BCryptPasswordEncoder can verify
-- directly — no external hashing step needed.
-- DO NOT run this migration against a non-local/shared environment.

INSERT INTO users (email, password_hash, display_name, role) VALUES
    ('data.engineer@dev.local', crypt('devpassword123', gen_salt('bf')), 'Dev Data Engineer', 'DATA_ENGINEER'),
    ('data.scientist@dev.local', crypt('devpassword123', gen_salt('bf')), 'Dev Data Scientist', 'DATA_SCIENTIST'),
    ('quantum.engineer@dev.local', crypt('devpassword123', gen_salt('bf')), 'Dev Quantum Engineer', 'QUANTUM_ENGINEER'),
    ('sme@dev.local', crypt('devpassword123', gen_salt('bf')), 'Dev Supply Chain SME', 'SUPPLY_CHAIN_SME');
