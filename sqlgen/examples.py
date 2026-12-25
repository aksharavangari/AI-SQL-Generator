"""Example prompts and sample database schemas shown in the UI."""

EXAMPLES = {
    "SQL": [
        ("Top customers by spend", "Find the top 5 customers by total purchase amount."),
        ("Orders per month", "Count the number of orders placed each month in 2024."),
        ("Above-average earners", "List all employees who earn more than their department average."),
    ],
    "Microsoft SQL Server (T-SQL)": [
        ("Top 5 spenders (T-SQL)", "Using Orders(customer_id, total_amount), show the five "
         "customers who spent the most. Include each customer's total spending."),
        ("10 most recent orders", "Return the 10 most recent orders with the customer name, "
         "using a window function."),
        ("Archive old orders", "Write a stored procedure that archives orders older than "
         "365 days."),
    ],
    "MySQL": [
        ("Top buyers (MySQL)", "Show each customer's id, name and total spend using "
         "MySQL window functions."),
        ("Monthly revenue", "Return monthly revenue totals with a rolling 3-month "
         "average using a CTE."),
        ("Index advice", "Write a query that finds orders placed in the last 7 days "
         "by status."),
    ],
    "PostgreSQL": [
        ("Median order value (PG)", "Compute the median order value using PostgreSQL "
         "aggregate functions."),
        ("Top earners per dept (PG)", "List the highest earner in each department "
         "with RANK()."),
        ("JSON extraction (PG)", "Extract the email field from a JSONB column named "
         "metadata for active users."),
    ],
    "SQLite": [
        ("Recent entries (SQLite)", "List the 20 most recent rows from the entries "
         "table ordered by created_at."),
        ("Counts per status (SQLite)", "Count entries grouped by status using SQLite "
         "date functions for this month."),
        ("Upsert example (SQLite)", "Write an INSERT ... ON CONFLICT upsert for the "
         "settings table."),
    ],
    "Python": [
        ("Revenue per region", "Read sales.csv and print the total revenue per region."),
        ("Sort list of dicts", "Sort a list of dictionaries by the 'amount' key in descending order."),
        ("Count active records", "Fetch a JSON API endpoint and count records with status 'active'."),
    ],
}

HIGHLIGHT_LANGUAGE = {
    "SQL": "sql",
    "Microsoft SQL Server (T-SQL)": "sql",  # Prism has no tsql lexer; sql is closest
    "MySQL": "sql",
    "PostgreSQL": "sql",
    "SQLite": "sql",
    "Python": "python",
}

DIALECTS = list(EXAMPLES.keys())

SAMPLE_SCHEMAS = {
    "E-commerce": """CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    total_amount DECIMAL(10, 2) NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    placed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_name TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL
);""",
    "HR": """CREATE TABLE departments (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    budget DECIMAL(12, 2)
);

CREATE TABLE employees (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    department_id INTEGER REFERENCES departments(id),
    salary DECIMAL(10, 2) NOT NULL,
    hired_at DATE NOT NULL
);

CREATE TABLE time_off (
    id INTEGER PRIMARY KEY,
    employee_id INTEGER NOT NULL REFERENCES employees(id),
    days INTEGER NOT NULL,
    reason TEXT
);""",
    "Analytics": """CREATE TABLE events (
    id BIGINT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    event_type TEXT NOT NULL,
    properties JSON,
    occurred_at TIMESTAMP NOT NULL
);

CREATE TABLE daily_rollups (
    day DATE PRIMARY KEY,
    event_type TEXT NOT NULL,
    total_count BIGINT NOT NULL
);""",
}
