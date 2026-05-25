INSERT INTO users (username, email, password_hash, role)
VALUES
    ('admin', 'admin@restaurant.local', crypt('Admin@123', gen_salt('bf')), 'admin'),
    ('staff', 'staff@restaurant.local', crypt('Staff@123', gen_salt('bf')), 'staff'),
    ('kitchen', 'kitchen@restaurant.local', crypt('Kitchen@123', gen_salt('bf')), 'kitchen_staff')
ON CONFLICT (username) DO NOTHING;

INSERT INTO categories (name, description)
VALUES
    ('Burgers', 'Signature grilled burgers'),
    ('Pizza', 'Stone baked pizzas'),
    ('Rice Bowls', 'Warm rice meals'),
    ('Drinks', 'Cold and hot beverages'),
    ('Desserts', 'Sweet finishers')
ON CONFLICT (name) DO NOTHING;

INSERT INTO menu_items
    (category_id, name, description, price, is_available, preparation_time_minutes)
VALUES
    ((SELECT category_id FROM categories WHERE name = 'Burgers'), 'Classic Beef Burger', 'Beef patty, cheddar, lettuce, tomato, house sauce', 9.50, TRUE, 12),
    ((SELECT category_id FROM categories WHERE name = 'Burgers'), 'Spicy Chicken Burger', 'Crispy chicken, jalapeno slaw, spicy mayo', 8.75, TRUE, 14),
    ((SELECT category_id FROM categories WHERE name = 'Pizza'), 'Margherita Pizza', 'Tomato, mozzarella, basil', 11.00, TRUE, 16),
    ((SELECT category_id FROM categories WHERE name = 'Pizza'), 'BBQ Chicken Pizza', 'BBQ sauce, chicken, onions, mozzarella', 13.25, TRUE, 18),
    ((SELECT category_id FROM categories WHERE name = 'Rice Bowls'), 'Teriyaki Chicken Bowl', 'Chicken, rice, vegetables, teriyaki glaze', 10.50, TRUE, 10),
    ((SELECT category_id FROM categories WHERE name = 'Rice Bowls'), 'Vegetable Curry Bowl', 'Seasonal vegetables, curry sauce, rice', 8.95, TRUE, 9),
    ((SELECT category_id FROM categories WHERE name = 'Drinks'), 'Iced Lemon Tea', 'House brewed lemon tea', 3.00, TRUE, 2),
    ((SELECT category_id FROM categories WHERE name = 'Desserts'), 'Chocolate Brownie', 'Warm brownie with chocolate sauce', 4.50, TRUE, 5)
ON CONFLICT (name) DO NOTHING;

INSERT INTO inventory (menu_item_id, item_name, quantity, unit, low_stock_threshold)
SELECT item_id, name, 30, 'pcs', 8
FROM menu_items
ON CONFLICT (menu_item_id) DO NOTHING;

UPDATE inventory
SET quantity = 4
WHERE item_name IN ('Iced Lemon Tea', 'Chocolate Brownie');

DO $$
DECLARE
    staff_id INTEGER;
    burger_id INTEGER;
    tea_id INTEGER;
    created_order_id INTEGER;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM orders) THEN
        SELECT user_id INTO staff_id FROM users WHERE username = 'staff';
        SELECT item_id INTO burger_id FROM menu_items WHERE name = 'Classic Beef Burger';
        SELECT item_id INTO tea_id FROM menu_items WHERE name = 'Iced Lemon Tea';

        INSERT INTO orders
            (customer_name, customer_phone, order_type, status, subtotal, tax_rate,
             tax_amount, discount, total_amount, created_by)
        VALUES
            ('Avery Stone', '+1 555 0101', 'dine_in', 'completed', 12.50, 0.08,
             1.00, 0.00, 13.50, staff_id)
        RETURNING order_id INTO created_order_id;

        INSERT INTO order_items
            (order_id, menu_item_id, item_name, quantity, unit_price, line_total)
        VALUES
            (created_order_id, burger_id, 'Classic Beef Burger', 1, 9.50, 9.50),
            (created_order_id, tea_id, 'Iced Lemon Tea', 1, 3.00, 3.00);

        INSERT INTO receipts
            (order_id, receipt_number, pdf_path, total_paid, generated_by)
        VALUES
            (created_order_id, 'RCPT-SEED-001', 'reports/seed_receipt.pdf', 13.50, staff_id);

        INSERT INTO activity_logs (user_id, action, details)
        VALUES
            (staff_id, 'SEED_ORDER', 'Created sample completed order');
    END IF;
END $$;

INSERT INTO notifications (title, message)
VALUES
    ('Low stock warning', 'Iced Lemon Tea and Chocolate Brownie are below threshold.'),
    ('Welcome', 'Restaurant Admin Terminal is ready for operations.')
ON CONFLICT DO NOTHING;

