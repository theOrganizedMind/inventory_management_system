CREATE TABLE sales (
    sales_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_name VARCHAR(255) NOT NULL,
    sales_date DATE NOT NULL DEFAULT CURRENT_DATE,
    quantity INT NOT NULL CHECK (quantity > 0),
    category VARCHAR(100) NOT NULL
);

/*INSERT INTO sales (
	product_name,
	quantity,
	category
)
VALUES 
	('Gloves', 12, 'PPE'),
	('Safety Glasses', 20, 'PPE');*/
