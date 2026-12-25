DROP TABLE IF EXISTS entries;

DROP TABLE IF EXISTS categories;

DROP TABLE IF EXISTS users;


CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    hashed_password TEXT NOT NULL
);


CREATE TABLE categories (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL
);


CREATE TABLE entries (
    user_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE, -- deletes whole entries when a user is deleted
    id SERIAL PRIMARY KEY,
    symbol TEXT NOT NULL,
    thesis TEXT NOT NULL,
    risks TEXT,
    category_id INT REFERENCES categories(id) ON DELETE SET NULL, -- keep entries if their category is deleted
    buy_below NUMERIC(10,2),
    status TEXT NOT NULL
);