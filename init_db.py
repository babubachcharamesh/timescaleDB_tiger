import psycopg2
from datetime import datetime, timedelta
import random

# Connection details
conn_string = "postgres://tsdbadmin:klmmk72zc4d3y6sh@usawv2lqyq.qm51a76l3s.tsdb.cloud.timescale.com:38228/tsdb"
try:
    conn = psycopg2.connect(conn_string)
    cur = conn.cursor()
    
    # Create table if not exists (without primary key initially)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id SERIAL NOT NULL,
            time TIMESTAMPTZ NOT NULL,
            temperature FLOAT,
            humidity FLOAT
        );
    """)
    
    # If id column doesn't exist, add it
    cur.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                           WHERE table_name = 'sensor_readings' AND column_name = 'id') THEN
                ALTER TABLE sensor_readings ADD COLUMN id SERIAL NOT NULL;
            END IF;
        END $$;
    """)
    
    # Convert to hypertable if not already (partition by time)
    cur.execute("SELECT create_hypertable('sensor_readings', 'time', if_not_exists => TRUE);")
    
    # Drop any existing primary key or unique index on id alone (to fix prior errors)
    cur.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_constraint 
                       WHERE conname = 'sensor_readings_pkey' AND conrelid = 'sensor_readings'::regclass) THEN
                ALTER TABLE sensor_readings DROP CONSTRAINT sensor_readings_pkey;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes 
                       WHERE indexname = 'sensor_readings_id_key' AND tablename = 'sensor_readings') THEN
                DROP INDEX sensor_readings_id_key;
            END IF;
        END $$;
    """)
    
    # Add composite primary key (time, id) if not exists
    cur.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint 
                           WHERE conname = 'sensor_readings_pkey' AND conrelid = 'sensor_readings'::regclass) THEN
                ALTER TABLE sensor_readings ADD PRIMARY KEY (time, id);
            END IF;
        END $$;
    """)
    
    # Optional: Insert sample data if table is empty
    cur.execute("SELECT COUNT(*) FROM sensor_readings;")
    if cur.fetchone()[0] == 0:
        now = datetime.utcnow()
        for i in range(10):
            timestamp = now - timedelta(hours=i)
            temp = round(random.uniform(20.0, 30.0), 2)
            hum = round(random.uniform(40.0, 60.0), 2)
            cur.execute(
                "INSERT INTO sensor_readings (time, temperature, humidity) VALUES (%s, %s, %s);",
                (timestamp, temp, hum)
            )
    
    conn.commit()
    print("Table updated with composite PRIMARY KEY (time, id) and sample data inserted if needed.")
    
except Exception as e:
    print(f"Error: {e}")
finally:
    if conn:
        cur.close()
        conn.close()