-- Только для пустой демонстрационной БД. Минимальный срез полей проекта.
CREATE TABLE dictionary_words(id uuid PRIMARY KEY, text varchar);
CREATE TABLE rhyme_matches(id uuid PRIMARY KEY, word_form_1_id uuid REFERENCES dictionary_words,
    word_form_2_id uuid REFERENCES dictionary_words, accuracy_score float);
CREATE TABLE moderation_config(id uuid PRIMARY KEY, task_type varchar, priority int);
CREATE TABLE moderation_tasks(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    config_id uuid REFERENCES moderation_config, status smallint);
INSERT INTO dictionary_words VALUES (md5('a')::uuid,'морозы'), (md5('b')::uuid,'слёзы');
INSERT INTO rhyme_matches VALUES
    ('d0000000-0000-0000-0000-000000000001',md5('a')::uuid,md5('b')::uuid,0.95);
INSERT INTO moderation_config VALUES
    (md5('a')::uuid,'dictionary_submission',2),
    (md5('b')::uuid,'poem_submission',1),
    (md5('c')::uuid,'rhyme_disagreement',3);
INSERT INTO moderation_tasks(config_id,status) VALUES
    (md5('a')::uuid,1), (md5('a')::uuid,2), (md5('c')::uuid,1), (md5('c')::uuid,1);
CREATE TABLE roles(id uuid PRIMARY KEY, name varchar);
CREATE TABLE users(id uuid PRIMARY KEY, role_id uuid REFERENCES roles, banned_to timestamptz);
INSERT INTO roles VALUES (md5('role')::uuid,'moderator');
INSERT INTO users VALUES ('10000000-0000-0000-0000-000000000001',md5('role')::uuid,NULL);
