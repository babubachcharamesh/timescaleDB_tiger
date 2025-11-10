# app.py
from flask import Flask, render_template, request, redirect, url_for, flash
import psycopg2
from datetime import datetime
import matplotlib.pyplot as plt
import numpy as np
import io
import base64


import os
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY')
DB_CONN_STRING = os.getenv('DB_CONN_STRING')


def get_db_connection():
    return psycopg2.connect(DB_CONN_STRING)

@app.route('/')
def index():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, time, temperature, humidity FROM sensor_readings ORDER BY time DESC LIMIT 100;")
    readings = cur.fetchall()
    cur.close()
    conn.close()
    
    # Generate bar chart if there are readings
    chart = None
    if readings:
        # Extract data
        times = [r[1] for r in readings]  # timestamps
        temps = [r[2] for r in readings]
        hums = [r[3] for r in readings]
        
        # Prepare positions for grouped bars
        num_points = len(times)
        x = np.arange(num_points)  # 0,1,2,...
        width = 0.35  # Bar width
        
        fig, ax = plt.subplots(figsize=(10, 6))
        temp_bars = ax.bar(x - width/2, temps, width, label='Temperature (°C)', color='orange')
        hum_bars = ax.bar(x + width/2, hums, width, label='Humidity (%)', color='blue')
        
        # Add value labels on top of each bar
        ax.bar_label(temp_bars, padding=3, fmt='%.2f')  # Format to 2 decimal places
        ax.bar_label(hum_bars, padding=3, fmt='%.2f')
        
        # Labels and formatting
        ax.set_xlabel('Reading Index (Most Recent First)')
        ax.set_ylabel('Values')
        ax.set_title('Sensor Readings Bar Chart')
        ax.set_xticks(x)
        ax.set_xticklabels([t.strftime('%Y-%m-%d %H:%M') for t in times], rotation=45, ha='right')
        ax.legend()
        
        # Adjust y-limit to make room for labels
        ax.set_ylim(0, max(max(temps), max(hums)) * 1.1)  # 10% extra space
        
        # Save to base64
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight')
        buf.seek(0)
        chart = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)  # Clean up
    
    return render_template('index.html', readings=readings, chart=chart)

@app.route('/add', methods=['POST'])
def add_reading():
    temp = request.form['temperature']
    hum = request.form['humidity']
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sensor_readings (time, temperature, humidity) VALUES (%s, %s, %s);",
        (datetime.utcnow(), temp, hum)
    )
    conn.commit()
    cur.close()
    conn.close()
    flash('Reading added successfully!', 'success')
    return redirect(url_for('index'))

@app.route('/edit/<int:reading_id>', methods=['GET', 'POST'])
def edit_reading(reading_id):
    conn = get_db_connection()
    cur = conn.cursor()
    if request.method == 'POST':
        temp = request.form['temperature']
        hum = request.form['humidity']
        cur.execute(
            "UPDATE sensor_readings SET temperature = %s, humidity = %s WHERE id = %s;",
            (temp, hum, reading_id)
        )
        conn.commit()
        flash('Reading updated successfully!', 'success')
    cur.close()
    conn.close()
    return redirect(url_for('index'))

@app.route('/delete/<int:reading_id>', methods=['POST'])
def delete_reading(reading_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM sensor_readings WHERE id = %s;", (reading_id,))
    conn.commit()
    cur.close()
    conn.close()
    flash('Reading deleted successfully!', 'danger')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
