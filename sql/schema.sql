CREATE SCHEMA IF NOT EXISTS churn;

CREATE TABLE IF NOT EXISTS churn.customer (
    customer_id text PRIMARY KEY CHECK (customer_id ~ '^[0-9]{4}-[A-Z]{5}$'),
    gender text NOT NULL,
    senior_citizen smallint NOT NULL CHECK (senior_citizen IN (0, 1)),
    partner boolean NOT NULL,
    dependents boolean NOT NULL,
    tenure integer NOT NULL CHECK (tenure >= 0),
    phone_service boolean NOT NULL,
    multiple_lines text NOT NULL,
    internet_service text NOT NULL CHECK (internet_service IN ('DSL', 'Fiber optic', 'No')),
    online_security text NOT NULL,
    online_backup text NOT NULL,
    device_protection text NOT NULL,
    tech_support text NOT NULL,
    streaming_tv text NOT NULL,
    streaming_movies text NOT NULL,
    contract text NOT NULL CHECK (contract IN ('Month-to-month', 'One year', 'Two year')),
    paperless_billing boolean NOT NULL,
    payment_method text NOT NULL,
    monthly_charges numeric(12,2) NOT NULL CHECK (monthly_charges >= 0),
    total_charges numeric(12,2) CHECK (total_charges >= 0),
    churned boolean NOT NULL,
    CHECK (total_charges IS NOT NULL OR tenure = 0)
);

-- Keep the experimental partition separate from the business attributes.
CREATE TABLE IF NOT EXISTS churn.partition_key (
    customer_id text PRIMARY KEY REFERENCES churn.customer(customer_id),
    cohort text NOT NULL CHECK (cohort IN ('development', 'reserved'))
);

CREATE OR REPLACE VIEW churn.development AS
SELECT c.*
FROM churn.customer AS c
JOIN churn.partition_key AS p USING (customer_id)
WHERE p.cohort = 'development';

