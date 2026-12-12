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

CREATE TABLE dbo.dim_account (
    account_key  INT         NOT NULL PRIMARY KEY,
    account_name VARCHAR(50) NOT NULL,
    account_type VARCHAR(10) NOT NULL   -- 'revenue', 'cogs', 'opex'
);
INSERT INTO dbo.dim_account VALUES
(1,'Revenue','revenue'), (2,'COGS','cogs'),
(3,'Marketing','opex'), (4,'Staff Costs','opex'),
(5,'Logistics','opex'), (6,'Admin & IT','opex');

CREATE TABLE dbo.fact_pl (
    date_key    INT           NOT NULL,   -- e.g. 20170501
    account_key INT           NOT NULL,
    actual      DECIMAL(18,2) NOT NULL,
    budget      DECIMAL(18,2) NULL,
    forecast    DECIMAL(18,2) NULL,       -- filled on Day 7
    PRIMARY KEY (date_key, account_key)
);