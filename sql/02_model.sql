CREATE TABLE dbo.dim_category (
    category_key  INT          NOT NULL PRIMARY KEY,
    category_name VARCHAR(50)  NOT NULL
);

CREATE TABLE dbo.map_subcategory (
    sub_category  VARCHAR(50)  NOT NULL PRIMARY KEY,
    category_key  INT          NOT NULL
        REFERENCES dbo.dim_category (category_key)
);

INSERT INTO dbo.dim_category (category_key, category_name) VALUES
(1, 'Everyday Consumables'),
(2, 'Office Essentials'),
(3, 'Furnishings'),
(4, 'Tech Accessories & Phones'),
(5, 'Furniture & Big-Ticket');

INSERT INTO dbo.map_subcategory (sub_category, category_key) VALUES
('Paper', 1), ('Art', 1), ('Labels', 1), ('Envelopes', 1), ('Fasteners', 1),
('Binders', 2), ('Supplies', 2), ('Storage', 2), ('Appliances', 2),
('Furnishings', 3),
('Accessories', 4), ('Phones', 4),
('Bookcases', 5), ('Chairs', 5), ('Tables', 5), ('Machines', 5), ('Copiers', 5);