-- Seed rows for the test-data database (see schema.sql).

INSERT INTO users (key, username, password, display_name, tier) VALUES
    ('standard', 'standard_user',   'Secret@123',  'Standard User',    'standard'),
    ('premium',  'premium_user',    'Premium@456', 'Premium Customer', 'premium'),
    ('locked',   'locked_out_user', 'Secret@123',  'Locked User',      'standard');

INSERT INTO checkout_customers (key, first_name, last_name, email, address, city, postal_code, country, payment_method, card_number) VALUES
    ('card_customer', 'Bilal', 'Ahmed',  'bilal.ahmed@example.com', '45 Jinnah Avenue', 'Islamabad', '44000', 'Pakistan',      'card', '4111111111111111'),
    ('cod_customer',  'Emma',  'Wilson', 'emma.wilson@example.com', '10 Queen Street',  'Toronto',   '50001', 'Canada',        'cod',  ''),
    ('us_customer',   'Mike',  'Brown',  'mike.brown@example.com',  '742 Evergreen Tr', 'Austin',    '73301', 'United States', 'card', '5500000000000004');

INSERT INTO products_catalog (key, name, category, price) VALUES
    ('EL-1001', 'Wireless Noise-Cancelling Headphones', 'Electronics', '129.99'),
    ('EL-1002', 'Smart Fitness Watch',                  'Electronics', '89.50'),
    ('EL-1003', 'Portable Bluetooth Speaker',           'Electronics', '45.00'),
    ('EL-1004', 'USB-C Fast Charger',                   'Electronics', '19.99'),
    ('BK-2001', 'Clean Code',                           'Books',       '34.99'),
    ('BK-2002', 'The Art of Software Testing',          'Books',       '42.75'),
    ('BK-2003', 'Python Testing with pytest',           'Books',       '39.95'),
    ('HM-3001', 'Ceramic Coffee Mug',                   'Home',        '12.50'),
    ('HM-3002', 'LED Desk Lamp',                        'Home',        '27.99'),
    ('HM-3003', 'Ergonomic Office Chair',               'Home',        '189.00'),
    ('SP-4001', 'Yoga Mat',                             'Sports',      '24.99'),
    ('SP-4002', 'Stainless Steel Water Bottle',         'Sports',      '16.49');
