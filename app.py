from flask import Flask, render_template, request, redirect, url_for
from supabase import create_client, Client

app = Flask(__name__)

# Supabase URL and Key (replace with your credentials)
url = "YOUR_SUPABASE_URL"
key = "YOUR_SUPABASE_ANON_KEY"
supabase: Client = create_client(url, key)

@app.route('/')
def index():
    equipment_data = supabase.table('equipment').select('*').execute()
    return render_template('index.html', equipment=equipment_data.data)

@app.route('/add_equipment', methods=['POST'])
def add_equipment():
    name = request.form['name']
    equipment_type = request.form['type']
    cost = request.form['cost']
    profit = request.form['profit']

    # Insert into Supabase table
    supabase.table('equipment').insert({
        'name': name,
        'type': equipment_type,
        'cost': cost,
        'profit': profit
    }).execute()

    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
