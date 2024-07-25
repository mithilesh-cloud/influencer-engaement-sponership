from flask import Flask,render_template,request

app = Flask(__name__)

@app.route('/')
def index():
  return render_template("index.html")

@app.route('/register_inf')
def register_inf():
  return render_template("register_inf.html")

@app.route('/register_spo')
def register_spo():
  return render_template("register_spo.html")

app.run()