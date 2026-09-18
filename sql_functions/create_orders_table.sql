CREATE TABLE orders (
    order_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vendor_id INT REFERENCES vendor(vendor_id),
    product_name VARCHAR(255) NOT NULL,
    order_date DATE NOT NULL DEFAULT CURRENT_DATE,
    quantity INT NOT NULL CHECK (quantity >= 0),
    price NUMERIC(10,2) NOT NULL CHECK (price >= 0)
);

/*INSERT INTO orders (
	vendor_id,
    product_name,
	quantity,
	price
)
VALUES 
	(1, 'Safety Glasses', 28, 139.72);*/
