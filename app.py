from flask import Flask, redirect,render_template,request
from requests import post
import sqlite3

app = Flask(__name__)

data = sqlite3.connect("database.db", check_same_thread=False)
data.execute("create table if not exists users(username TEXT NOT NULL UNIQUE, password TEXT NOT NULL, role TEXT NOT NULL);")
cursor = data.cursor()

@app.route('/',methods=["GET","POST"])
def index():
  if request.method == "POST":
    try:
      username= request.form["username"]
      password= request.form["password"]
      cursor.execute("insert into users(username,password,role) values(?,?,?)",(username,password,'lol'))
      data.commit()
    except sqlite3.IntegrityError:
      return render_template("index.html",flag=True)
  return render_template("index.html",flag=False)

@app.route('/register_inf',methods=["GET","POST"])
def register_inf():
  return render_template("register_inf.html")

@app.route('/register_spo',methods=["GET","POST"])
def register_spo():
  return render_template("register_spo.html")

@app.route('/dashboard',methods=["GET","POST"])
def dashboard():
  if request.method == "POST":
    username= request.form["username"]
    cursor.execute('SELECT password FROM users where username = ?',(username,))
    rows = cursor.fetchall()
    for row in rows:   # dont know why isnt it working without loop
      if row[0] == request.form["password"]:
        return "hello"   
  return "<h1>No such user Exist.</h1>"

app.run()

data.close()
