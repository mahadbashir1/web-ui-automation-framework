-- Test-data schema. Portable SQL that runs on both SQLite and PostgreSQL.
-- Every table has a unique "key" column used by the data providers.

DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS checkout_customers;
DROP TABLE IF EXISTS products_catalog;

CREATE TABLE users (
    key          VARCHAR(50)  PRIMARY KEY,
    username     VARCHAR(100) NOT NULL,
    password     VARCHAR(100) NOT NULL,
    display_name VARCHAR(100) NOT NULL,
    tier         VARCHAR(20)  NOT NULL
);

CREATE TABLE checkout_customers (
    key            VARCHAR(50)  PRIMARY KEY,
    first_name     VARCHAR(100) NOT NULL,
    last_name      VARCHAR(100) NOT NULL,
    email          VARCHAR(150) NOT NULL,
    address        VARCHAR(200) NOT NULL,
    city           VARCHAR(100) NOT NULL,
    postal_code    VARCHAR(10)  NOT NULL,
    country        VARCHAR(100) NOT NULL,
    payment_method VARCHAR(10)  NOT NULL,
    card_number    VARCHAR(25)  NOT NULL
);

-- Expected catalogue used to verify that the UI shows the right product data
CREATE TABLE products_catalog (
    key      VARCHAR(20)   PRIMARY KEY,
    name     VARCHAR(150)  NOT NULL,
    category VARCHAR(50)   NOT NULL,
    price    VARCHAR(20)   NOT NULL
);
