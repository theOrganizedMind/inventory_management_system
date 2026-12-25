CREATE TABLE inventory (
    item_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_name VARCHAR(255) NOT NULL,
    quantity INT NOT NULL CHECK (quantity >= 0),
    price NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    website TEXT,
    category VARCHAR(255) NOT NULL
);

ALTER TABLE inventory ADD COLUMN IF NOT EXISTS reorder_amount
    INT NOT NULL DEFAULT 10 CHECK (reorder_amount >= 0);

/*INSERT INTO inventory (
	product_name,
	quantity,
	price,
	website,
	category
)
VALUES 
	('Gloves', 6, 4.99, 'https://www.examplesupplyco.com/', 'PPE'),
	('Safety Glasses', 32, 7.99, 'https://www.examplesupplyco.com/', 'PPE');*/
